"""Atualização diária pelas planilhas (spec v3.35 §10.10): só ACRESCENTA o que falta no sistema.

Usa o mesmo plano da carga (`plano.montar`, com as correções respondidas) e o compara com o banco. Nunca apaga nem
altera o que existe: o que já está no sistema fica como está, e o que diverge vai para a lista "conferir".

`comparar` só lê; `gravar` lança o que `comparar` achou. Rodar duas vezes não duplica nada.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (CadastroSa, Conteiner, Cop, CopItem, CorteItu, Destinacao, ItemMP, LiberacaoCorte, Liga, Lote,
                        Movimento, NfTransferencia, Nota, SolicitacaoCorte)
from app.services import auditoria, movimentos

from .gravar import EMITENTE_CARGA, CargaRecusada, _ts, numero_nf
from .plano import ItemP, LoteP, MovP, Plano, SaP, SolP, chave_familia, chave_mat

TOL = 1.0              # kg: diferença de arredondamento entre a planilha e o sistema
LIMITE_NOVOS = 60      # baixas + solicitações + SAs numa rodada; acima disso, provavelmente é a planilha errada
ABERTAS = ("RASCUNHO", "ENVIADA", "MATERIAL_INSUFICIENTE", "CORTADA_PARCIAL")
# avisos que se resolvem sozinhos quando o RJ ou Itu termina o lançamento no sistema
EM_ANDAMENTO = ("CORTE_ABERTO_NO_SISTEMA", "SA_A_FAZER_NO_SISTEMA")
# o que a baixa de um corte lança no lote do RJ, no sistema e na carga
TIPOS_BAIXA = ("SAIDA_CORTE_RJ", "ENVIO_ITU", "CONSUMO_OP", "PERDA_CORTE")


@dataclass
class Baixa:
    lote_id: int
    lote: str
    conteiner: str | None
    material: str
    mov: MovP
    liberacao_id: int | None = None
    solicitacao_id: int | None = None
    op_corrigida: int | None = None      # OP do corte que estava sem baixa, quando a da planilha foi digitada errada

    @property
    def op(self) -> int | None:
        return self.op_corrigida or self.mov.op


@dataclass
class Diferenca:
    lotes: list[LoteP] = field(default_factory=list)              # de contêiner liberado
    aguardando: dict[str, list[LoteP]] = field(default_factory=dict)     # contêiner novo, ainda não liberado
    baixas: list[Baixa] = field(default_factory=list)
    solicitacoes: list[SolP] = field(default_factory=list)
    sas: list[SaP] = field(default_factory=list)
    itens: list[ItemP] = field(default_factory=list)              # códigos novos do Estoque Geral
    conferir: list[dict[str, Any]] = field(default_factory=list)
    lote_db: dict[int, int] = field(default_factory=dict)         # id(LoteP) → lote.id já existente

    def aviso(self, tipo: str, texto: str, **dados: Any) -> None:
        self.conferir.append({"tipo": tipo, "texto": texto, **dados})

    @property
    def novos(self) -> int:
        return len(self.baixas) + len(self.solicitacoes) + len(self.sas)

    @property
    def vazia(self) -> bool:
        return not (self.novos or self.lotes or self.itens)


def _descricao(pl: Plano, lp: LoteP) -> str:
    return pl.itens[lp.item].descricao


def _chave_item_rj(item: ItemMP, liga: str) -> tuple:
    """A mesma chave de `plano._item_rj`, a partir do item já gravado."""
    k = chave_mat(item.descricao, item.comprimento_fixado)
    return ("RJ", liga, k.formato, k.espessura, k.largura, k.diametro, k.comprimento, k.multiplo)


def _lotes(db: Session, pl: Plano, d: Diferenca, liberados: set[str]) -> None:
    """Casa cada linha da ESTOQUE 2026 com o lote do sistema, por contêiner + liga × bitola."""
    no_db: dict[tuple, list[Lote]] = defaultdict(list)
    cts = set()
    for lote, item, ct in db.execute(
            select(Lote, ItemMP, Conteiner.codigo).join(ItemMP, Lote.item_mp_id == ItemMP.id)
            .join(Conteiner, Lote.conteiner_id == Conteiner.id)
            .where(Lote.planta_fiscal == "RJ", Lote.lote_pai_id.is_(None), Lote.tipo == "ORIGINAL",
                   Lote.local_fisico == "RJ").order_by(Lote.id)):
        no_db[(ct, chave_familia(item.descricao))].append(lote)
        cts.add(ct)
    no_plano: dict[tuple, list[LoteP]] = defaultdict(list)
    for lp in pl.lotes:
        if lp.estoque.startswith("RJ_NO_RIO") and lp.conteiner:
            no_plano[(lp.conteiner, chave_familia(_descricao(pl, lp)))].append(lp)
    for (ct, _fam), lps in no_plano.items():
        achados = no_db.get((ct, _fam), [])
        if len(achados) == len(lps):
            for lp, lote in zip(lps, achados, strict=True):
                d.lote_db[id(lp)] = lote.id
            continue
        ativos = [lp for lp in lps if lp.estoque == "RJ_NO_RIO"]
        if not ativos:
            continue                                  # contêiner já esgotado, só no HISTORICO: não muda saldo
        if achados:
            d.aviso("LINHAS_DO_MATERIAL", f"{ct} {_descricao(pl, lps[0])}: {len(lps)} linha(s) na ESTOQUE 2026 e "
                    f"{len(achados)} lote(s) no sistema.", conteiner=ct)
        elif ct in liberados:
            d.lotes += ativos
        elif ct in cts:
            d.aviso("MATERIAL_NOVO_NO_CONTEINER", f"{ct} {_descricao(pl, ativos[0])}: "
                    f"{sum(lp.saldo for lp in ativos):.1f} kg na ESTOQUE 2026; o contêiner já existe no sistema, mas "
                    "sem esse material.", conteiner=ct, kg=round(sum(lp.saldo for lp in ativos), 3))
        else:
            d.aguardando.setdefault(ct, []).extend(ativos)


def _baixas(db: Session, pl: Plano, d: Diferenca) -> None:
    """Baixa da ESTOQUE 2026 que não existe no sistema (mesmo lote + mesma OP)."""
    saiu: dict[tuple[int, int | None], float] = defaultdict(float)      # (lote, OP) → kg líquido que saiu
    por_op: dict[int, set[int]] = defaultdict(set)
    corrigidas: dict[tuple[int, int], int] = {}        # (lote, OP da planilha) → OP certa, já lançada por aqui
    estorno_de = dict(db.execute(select(Movimento.id, Movimento.op).where(Movimento.op.is_not(None))).all())
    for lote_id, tipo, kg, op, est, ref in db.execute(select(
            Movimento.lote_id, Movimento.tipo, Movimento.kg, Movimento.op, Movimento.estorno_de_id,
            Movimento.origem_ref)):
        if ref and ref.get("op_planilha"):
            corrigidas[(lote_id, ref["op_planilha"])] = op
        op = op or estorno_de.get(est)
        if tipo not in TIPOS_BAIXA and not (tipo == "ESTORNO" and op):
            continue
        saiu[(lote_id, op)] -= float(kg)
        if op:
            por_op[op].add(lote_id)
    abertas = set(db.scalars(select(SolicitacaoCorte.op).where(SolicitacaoCorte.situacao.in_(ABERTAS))))
    lotes = {l.id: l for l in db.scalars(select(Lote).where(Lote.id.in_(set(d.lote_db.values()))))}
    com_baixa = set(db.scalars(select(Movimento.liberacao_id).where(Movimento.liberacao_id.is_not(None),
                                                                    Movimento.tipo.in_(TIPOS_BAIXA))))
    cortes: dict[int, list[LiberacaoCorte]] = defaultdict(list)       # OP → cortes sem a baixa do saldo
    for op, lib in db.execute(select(SolicitacaoCorte.op, LiberacaoCorte)
                              .join(LiberacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
                              .where(LiberacaoCorte.estornada.is_(False)).order_by(LiberacaoCorte.id)):
        if lib.id not in com_baixa:
            cortes[op].append(lib)
    for lp in pl.lotes:
        lid = d.lote_db.get(id(lp))
        if lid is None or lp.estoque != "RJ_NO_RIO":
            continue
        lote, mat = lotes[lid], _descricao(pl, lp)
        rotulo = f"{lp.conteiner} {mat} ({lote.codigo})"
        por_op_plano: dict[int | None, list[MovP]] = defaultdict(list)
        for m in lp.movimentos:
            if m.tipo == "SAIDA_CORTE_RJ":
                por_op_plano[m.op].append(m)
        livre, avisos = float(lote.saldo_kg), len(d.conferir)
        # baixas do lote que só o sistema tem: a mesma baixa pode estar lá com outra OP (digitada errada)
        certas = {o for (l, _), o in corrigidas.items() if l == lid}
        so_sistema = {op: kg for (l, op), kg in saiu.items()
                      if l == lid and op not in por_op_plano and op not in certas and kg > TOL}
        for op, movs in por_op_plano.items():
            kg = round(-sum(m.kg for m in movs), 3)
            no_sistema = round(saiu.get((lid, op), 0.0), 3)
            certa = corrigidas.get((lid, op))
            if abs(kg - no_sistema) <= TOL or (certa and abs(kg - saiu.get((lid, certa), 0.0)) <= TOL):
                continue
            dados = {"op": op, "lote": lote.codigo, "conteiner": lp.conteiner, "kg_planilha": kg,
                     "kg_sistema": no_sistema}
            if op is None:
                d.aviso("CONSUMO_SEM_OP", f"{rotulo}: {kg:.1f} kg sem OP na planilha e {no_sistema:.1f} kg no "
                        "sistema.", **dados)
            elif no_sistema > TOL:
                d.aviso("PESO_DIFERENTE", f"OP {op}, {rotulo}: {kg:.1f} kg na planilha e {no_sistema:.1f} kg no "
                        "sistema.", **dados)
            elif len(movs) == 1 and kg <= livre and not any(x.lote_id == lid for x in cortes[op]) and len(
                    gemeo := [(o, x) for o, xs in cortes.items() for x in xs if o not in por_op_plano
                              and x.lote_id == lid and abs(float(x.peso_real_kg) - kg) <= TOL]) == 1:
                # corte já registrado no mesmo lote, com o mesmo peso e sem a baixa: é ele, com a OP errada na planilha
                (certa, corte), livre = gemeo[0], livre - kg
                d.baixas.append(Baixa(lid, lote.codigo, lp.conteiner, mat, movs[0], corte.id, corte.solicitacao_id,
                                      op_corrigida=certa))
            elif (outra := next((o for o, k in so_sistema.items() if abs(k - kg) <= TOL), "")) != "":
                d.aviso("OP_DIFERENTE", f"{rotulo}: a baixa de {kg:.1f} kg está na OP {op} na planilha e "
                        f"{f'na OP {outra}' if outra else 'sem OP'} no sistema.", **dados)
            elif por_op.get(op, set()) - {lid}:
                d.aviso("BAIXA_EM_OUTRO_LOTE", f"OP {op}: a planilha baixa {kg:.1f} kg de {rotulo}; no sistema a "
                        "baixa dessa OP está em outro lote.", **dados)
            elif op in abertas:
                d.aviso("CORTE_ABERTO_NO_SISTEMA", f"OP {op}, {rotulo}: {kg:.1f} kg baixados na planilha, mas o corte "
                        "ainda não foi registrado no sistema.", **dados)
            elif kg > livre + 0.0005:
                d.aviso("SALDO_NAO_COMPORTA", f"OP {op}, {rotulo}: a planilha baixa {kg:.1f} kg e o lote tem "
                        f"{livre:.1f} kg no sistema.", **dados)
            else:
                livre -= kg
                libs = [x for x in cortes[op] if x.lote_id == lid] or cortes[op]
                lib = (libs[0].id, libs[0].solicitacao_id) if len(libs) == 1 else None
                d.baixas += [Baixa(lid, lote.codigo, lp.conteiner, mat, m, *(lib or (None, None))) for m in movs]
        # o que sobra de diferença sem explicação: peso inicial mudado na planilha, ajuste feito no sistema…
        so_no_sistema = sum(kg for (l, op), kg in saiu.items()
                            if l == lid and op not in por_op_plano and op not in certas)
        dif = round(livre - (lp.saldo - so_no_sistema), 3)
        if len(d.conferir) == avisos and abs(dif) > TOL:
            d.aviso("SALDO_DIFERENTE", f"{rotulo}: {livre:.1f} kg no sistema e {lp.saldo - so_no_sistema:.1f} kg pela "
                    "planilha.", lote=lote.codigo, conteiner=lp.conteiner, kg=dif)


def _solicitacoes(db: Session, pl: Plano, d: Diferenca) -> None:
    """Linha do Controle de Corte cuja OP não tem nenhuma solicitação no sistema."""
    no_db: dict[int, list[str]] = defaultdict(list)
    for op, sit in db.execute(select(SolicitacaoCorte.op, SolicitacaoCorte.situacao)):
        no_db[op].append(sit)
    itu = set(db.scalars(select(CorteItu.op)))
    cops = {n: ref for n, ref in db.execute(select(Cop.numero, Cop.origem_ref))}
    lotes_novos = {id(lp) for lp in d.lotes}
    for s in pl.solicitacoes:
        ct, mat = s.lote.conteiner, _descricao(pl, s.lote)
        dados = {"op": s.op, "conteiner": ct}
        if s.op in no_db:
            cortada = s.situacao in ("CORTADA", "EM_TRANSITO", "CONCLUIDA")
            if cortada and all(x in ("RASCUNHO", "ENVIADA") for x in no_db[s.op]):
                d.aviso("CORTE_ABERTO_NO_SISTEMA", f"OP {s.op} ({ct} {mat}): cortada na planilha e ainda aberta no "
                        "sistema.", **dados)
            continue
        if ct in d.aguardando:
            continue                                  # entra junto com o contêiner
        if any(id(lp) not in lotes_novos and id(lp) not in d.lote_db
               for lp in [s.lote, *(lib.lote for lib in s.liberacoes)]):
            d.aviso("SOLICITACAO_SEM_LOTE", f"OP {s.op} ({ct} {mat}): sem lote correspondente no sistema.", **dados)
        elif s.op in itu:
            d.aviso("OP_CORTADA_EM_ITU", f"OP {s.op} ({ct} {mat}): no Controle de Corte do RJ, mas no sistema foi "
                    "cortada em Itu.", **dados)
        elif any(lib.cop in cops and not cops[lib.cop] for lib in s.liberacoes):
            d.aviso("COP_DO_SISTEMA", f"OP {s.op} ({ct} {mat}): está no COP {s.liberacoes[0].cop}, que foi feito no "
                    "sistema sem essa OP.", **dados)
        else:
            d.solicitacoes.append(s)
            baixado = {id(m.liberacao) for lp in pl.lotes for m in lp.movimentos if m.liberacao is not None}
            if any(id(lib) not in baixado for lib in s.liberacoes):
                d.aviso("CORTE_SEM_BAIXA", f"OP {s.op} ({ct} {mat}): cortada no Controle de Corte, mas sem a baixa na "
                        "ESTOQUE 2026. O saldo do lote não muda.", **dados)


def _sas(db: Session, pl: Plano, d: Diferenca) -> None:
    """Linha da planilha de SA, já com código, cuja OP não tem nenhum SA no sistema. Só entra quando o corte também veio
    da planilha: o corte feito no sistema gera o próprio SA, e SA sem corte deixaria o saldo sem a baixa."""
    por_op: dict[int, int] = defaultdict(int)
    for op in db.scalars(select(CadastroSa.op).where(CadastroSa.op.is_not(None))):
        por_op[op] += 1
    codigos_sem_op = set(db.scalars(select(CadastroSa.sa_codigo).where(CadastroSa.op.is_(None))))
    da_planilha = {s.op for s in d.solicitacoes if s.liberacoes}
    do_sistema = set(db.scalars(select(CorteItu.op))) | {s.op for s in d.solicitacoes if not s.liberacoes}
    for op, ref, lib, estornada in db.execute(
            select(SolicitacaoCorte.op, LiberacaoCorte.origem_ref, LiberacaoCorte.id, LiberacaoCorte.estornada)
            .outerjoin(LiberacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
            .where(SolicitacaoCorte.situacao != "CANCELADA")):
        (da_planilha if lib and ref and not estornada else do_sistema).add(op)
    na_planilha: dict[int, list[SaP]] = defaultdict(list)
    for sp in pl.sas:
        if sp.linha.op:
            na_planilha[sp.linha.op].append(sp)
        elif sp.linha.sa_codigo and sp.linha.sa_codigo not in codigos_sem_op:
            d.aviso("SA_SEM_OP", f"SA {sp.linha.sa_codigo} sem OP na planilha.", sa=sp.linha.sa_codigo)
    for op, linhas in na_planilha.items():
        com_codigo = [sp for sp in linhas if sp.linha.sa_codigo]
        if por_op[op]:
            if len(linhas) > por_op[op]:
                d.aviso("SA_A_MAIS_NA_PLANILHA", f"OP {op}: {len(linhas)} SAs na planilha e {por_op[op]} no sistema.",
                        op=op)
            continue
        if any(sp.linha.origem_ct in d.aguardando for sp in linhas):
            continue                                  # entra junto com o contêiner
        if not com_codigo:
            continue                                  # ainda sem código na planilha
        if op in do_sistema:
            d.aviso("SA_A_FAZER_NO_SISTEMA", f"OP {op}: a planilha já tem o SA {com_codigo[0].linha.sa_codigo}; no "
                    "sistema ele sai quando o corte e o COP forem fechados.", op=op)
        elif op not in da_planilha:
            x = com_codigo[0].linha
            d.aviso("SA_SEM_CORTE", f"OP {op}: SA {x.sa_codigo} na planilha ({x.origem_ct or 'sem contêiner'} "
                    f"{x.material or ''} {x.dimensao or ''}, {sum(s.linha.peso or 0 for s in linhas):.1f} kg), sem "
                    "nenhum corte no sistema: o saldo não foi baixado.", op=op, conteiner=x.origem_ct,
                    kg=round(sum(s.linha.peso or 0 for s in linhas), 3))
        else:
            d.sas += com_codigo


def comparar(db: Session, pl: Plano, liberados: set[str] | None = None) -> Diferenca:
    """O que falta no sistema. Não grava nada."""
    d = Diferenca()
    _lotes(db, pl, d, {c.strip().upper() for c in liberados or ()})
    _baixas(db, pl, d)
    _solicitacoes(db, pl, d)
    _sas(db, pl, d)
    codigos = set(db.scalars(select(ItemMP.codigo_mega).where(ItemMP.codigo_mega.is_not(None))))
    ligas = set(db.scalars(select(Liga.codigo)))
    for it in pl.itens.values():
        # só os do Estoque Geral: os outros códigos do Mega entram pela T15
        if it.codigo_mega and it.codigo_mega not in codigos and (it.origem or {}).get("aba") == "Estoque Geral":
            if it.liga in ligas and it.formato != "DESCONHECIDO":
                d.itens.append(it)
            else:
                d.aviso("ITEM_NOVO", f"Código {it.codigo_mega} {it.descricao}: liga ou bitola não reconhecida, "
                        "cadastrar na T22.", codigo=it.codigo_mega)
    for p in pl.pendencias:
        if p.tipo in ("CORRECAO_NAO_APLICADA", "SALDO_NEGATIVO"):
            d.aviso(p.tipo, p.descricao)
    return d


def _ref(origem: dict[str, Any] | None) -> dict[str, Any]:
    return {**(origem or {}), "atualizacao": date.today().isoformat()}


def gravar(db: Session, pl: Plano, d: Diferenca, *, usuario_id: int | None,
           limite: int = LIMITE_NOVOS) -> dict[str, Any]:
    """Lança só o que `comparar` achou. Quem chama faz o commit (tudo ou nada)."""
    if d.novos > limite:
        raise CargaRecusada(f"{d.novos} lançamentos novos numa rodada só (limite {limite}): conferir se as planilhas "
                            "são as certas.")
    ligas = {l.codigo: l for l in db.scalars(select(Liga))}

    def liga(cod: str) -> Liga:
        if cod not in ligas:
            ligas[cod] = Liga(codigo=cod[:30], nome=f"{cod} (criada na carga)"[:120], apelidos=[],
                              densidade=pl.ligas_novas.get(cod, 7.85))
            db.add(ligas[cod])
            db.flush()
        return ligas[cod]

    def novo_item(it: ItemP) -> ItemMP:
        item = ItemMP(codigo_mega=it.codigo_mega, descricao=it.descricao, liga_id=liga(it.liga).id,
                      formato=it.formato, espessura=it.espessura, largura=it.largura, diametro=it.diametro,
                      comprimento_fixado=(it.comprimento_fixado or None) and str(it.comprimento_fixado)[:120],
                      observacao_uso=it.observacao_uso, restricao_uso=it.restricao_uso)
        db.add(item)
        db.flush()
        return item

    for it in d.itens:
        novo_item(it)

    # lotes dos contêineres liberados: material que chegou, então ENTRADA (e não saldo inicial)
    itens_rj = {_chave_item_rj(i, l): i for i, l in db.execute(
        select(ItemMP, Liga.codigo).join(Liga, ItemMP.liga_id == Liga.id)
        .where(ItemMP.codigo_mega.is_(None), ItemMP.ativo.is_(True)).order_by(ItemMP.id.desc()))}
    cts = {c.codigo: c for c in db.scalars(select(Conteiner))}
    ids = dict(d.lote_db)
    saidas = list(d.baixas)
    for lp in d.lotes:
        if lp.item not in itens_rj:
            it = pl.itens[lp.item]
            itens_rj[lp.item] = novo_item(it)
            if it.paridade_cm:
                itens_rj[lp.item].paridade_item_id = db.scalar(select(ItemMP.id).where(
                    ItemMP.codigo_mega == it.paridade_cm))
        item = itens_rj[lp.item]
        entrada = next((m.data for m in lp.movimentos if m.tipo == "SALDO_INICIAL"), None)
        if lp.conteiner not in cts:
            cts[lp.conteiner] = Conteiner(codigo=lp.conteiner[:30], data_entrada=entrada)
            db.add(cts[lp.conteiner])
            db.flush()
        lote = movimentos.criar_lote(db, item=item, planta_fiscal=lp.planta, local_fisico=lp.local, tipo=lp.tipo,
                                     conteiner_id=cts[lp.conteiner].id, peso_inicial_kg=lp.peso_inicial,
                                     pecas=lp.pecas, custo_kg=lp.custo_kg, usuario_id=usuario_id,
                                     origem_ref=_ref(lp.origem))
        ids[id(lp)] = lote.id
        for m in lp.movimentos:
            if m.tipo == "SAIDA_CORTE_RJ":            # depois das solicitações, para ligar a baixa ao corte
                saidas.append(Baixa(lote.id, lote.codigo, lp.conteiner, item.descricao, m))
                continue
            movimentos.lancar(db, lote, "ENTRADA" if m.tipo == "SALDO_INICIAL" else m.tipo, m.kg,
                              usuario_id=usuario_id, data_referencia=m.data, origem_ref=_ref(m.origem),
                              documento=("ESTOQUE 2026 / HISTORICO" if m.tipo == "SALDO_INICIAL" else m.documento),
                              justificativa=m.justificativa)
        if lp.notas:
            db.add(Nota(entidade="LOTE", entidade_id=lote.id, texto="\n".join(lp.notas)[:2000],
                        usuario_id=usuario_id))
        for tipo, desc in lp.destinacoes:
            if desc != item.restricao_uso:            # a do item já entrou no criar_lote
                db.add(Destinacao(lote_id=lote.id, tipo=tipo, descricao=desc, criado_por_id=usuario_id))

    # solicitações, cortes e COPs
    sols: dict[int, SolicitacaoCorte] = {}
    libs: dict[int, LiberacaoCorte] = {}
    itens_cop: dict[int, CopItem] = {}
    cops = {c.numero: c for c in db.scalars(select(Cop).where(Cop.numero.in_(
        {lib.cop for s in d.solicitacoes for lib in s.liberacoes if lib.cop})))}
    for sp in d.solicitacoes:
        e, l, c = sp.acabada
        redondo = sp.formato == "REDONDO"
        s = sols[id(sp)] = SolicitacaoCorte(
            op=sp.op, item_codigo=sp.item_codigo, cliente=sp.cliente, op_confirmada_mega=True, lote_id=ids[id(sp.lote)],
            modo=sp.modo, quantidade=sp.quantidade, formato=sp.formato, acabada_espessura=None if redondo else e,
            acabada_largura=None if redondo else l, acabada_diametro=e if redondo else None, acabada_comprimento=c,
            peso_previsto_kg=sp.peso_previsto, instrucao=sp.instrucao, instrucao_processo=sp.instrucao_processo,
            observacao=sp.observacao, prazo=sp.prazo, situacao=sp.situacao, enviada_em=_ts(sp.data),
            criado_em=_ts(sp.data) or datetime.now(timezone.utc), origem_ref=_ref(sp.origem))
        db.add(s)
        db.flush()
        for lib in sp.liberacoes:
            corte = LiberacaoCorte(solicitacao_id=s.id, lote_id=ids[id(lib.lote)], pecas=lib.pecas,
                                   peso_real_kg=lib.peso_kg, data_corte=lib.data, origem_ref=_ref(lib.origem),
                                   observacao="Importado do Controle de Corte")
            db.add(corte)
            db.flush()
            libs[id(lib)] = corte
            if not (lib.cop and lib.situacao_item):
                continue
            if lib.cop not in cops:
                recebido = lib.situacao_item == "RECEBIDO"
                cops[lib.cop] = Cop(numero=lib.cop, situacao="RECEBIDO" if recebido else "ENVIADO",
                                    criado_em=_ts(lib.data), fechado_em=_ts(lib.data), enviado_em=_ts(lib.data),
                                    recebido_em=_ts(lib.data) if recebido else None,
                                    origem_ref=_ref({"arquivo": "CONTROLE DE CORTE - RIO DE JANEIRO.xlsx"}),
                                    observacao="Importado do Controle de Corte")
                db.add(cops[lib.cop])
                db.flush()
            itens_cop[id(sp)] = CopItem(cop_id=cops[lib.cop].id, liberacao_id=corte.id, situacao=lib.situacao_item,
                                        recebido_em=_ts(lib.data) if lib.situacao_item == "RECEBIDO" else None)
            db.add(itens_cop[id(sp)])
            db.flush()

    # baixas do RJ
    for b in sorted(saidas, key=lambda x: x.lote_id):
        texto = (b.mov.justificativa or "").replace("Carga:", "Atualização:")
        if b.op_corrigida:
            texto += (f" (na planilha: OP {b.mov.op}; vale a OP {b.op_corrigida}, do corte de mesmo lote e peso que "
                      "estava sem baixa)")
        lib = libs.get(id(b.mov.liberacao))
        lote = movimentos.lote_ou_404(db, b.lote_id, travar=True)
        movimentos.lancar(db, lote, "SAIDA_CORTE_RJ", b.mov.kg, usuario_id=usuario_id, op=b.op,
                          documento=b.mov.documento, data_referencia=b.mov.data, justificativa=texto[:500] or None,
                          liberacao_id=lib.id if lib else b.liberacao_id,
                          solicitacao_id=lib.solicitacao_id if lib else b.solicitacao_id,
                          origem_ref=_ref(b.mov.origem) | ({"op_planilha": b.mov.op} if b.op_corrigida else {}))

    # SAs já cadastrados na planilha
    usados: set[int] = set()
    for sp in d.sas:
        x = sp.linha
        item_cop = itens_cop.get(id(sp.solicitacao)) if sp.solicitacao is not None else None
        if item_cop is not None and item_cop.id in usados:
            item_cop = None
        if item_cop is not None:
            usados.add(item_cop.id)
        dt = x.data if x.data and x.data.year >= 2010 else date.today()
        extra = {"valor_precificador": x.valor_precificador, **x.extras}
        num = numero_nf(x.extras)
        nf = db.scalar(select(NfTransferencia).where(NfTransferencia.numero == num).order_by(
            NfTransferencia.emitente != EMITENTE_CARGA, NfTransferencia.id)) if num else None
        if num and nf is None:
            nf = NfTransferencia(numero=num, emitente=EMITENTE_CARGA)
            db.add(nf)
            db.flush()
        if nf is not None and item_cop is not None:
            item_cop.nf_id = nf.id
        db.add(CadastroSa(
            origem="CARGA", situacao="CONFIRMADO", data=dt, op=x.op, item_codigo=x.item, cliente=x.cliente,
            cop_item_id=item_cop.id if item_cop is not None else None, nf_id=nf.id if nf is not None else None,
            solicitacao_id=sols[id(sp.solicitacao)].id if id(sp.solicitacao) in sols else None,
            lote_id=ids.get(id(sp.lote)) if sp.lote is not None else None,
            pedido=(x.pedido or None) and str(x.pedido)[:40], material=(x.material or "")[:60] or None,
            dimensao=(x.dimensao or "")[:60] or None, conteiner=(x.origem_ct or "")[:30] or None, quantidade=x.qtde,
            peso_kg=x.peso, sa_codigo=x.sa_codigo, sa_descricao=(x.descricao or "")[:200] or None,
            ncm=(x.ncm or "")[:15] or None, icms=(x.icms or "")[:10] or None, ipi=(x.ipi or "")[:10] or None,
            confirmado_em=_ts(dt), dados_extra={k: v for k, v in extra.items() if v is not None} or None,
            origem_ref=_ref(x.origem)))
    db.flush()
    resumo = {"lotes": len(d.lotes), "baixas": len(d.baixas), "solicitacoes": len(d.solicitacoes), "sas": len(d.sas),
              "itens": len(d.itens), "kg_entrada": round(sum(lp.saldo for lp in d.lotes), 3),
              "kg_baixa": round(-sum(b.mov.kg for b in d.baixas), 3), "conferir": len(d.conferir),
              "ops": sorted({b.op for b in d.baixas} | {s.op for s in d.solicitacoes} |
                            {s.linha.op for s in d.sas})}
    if not d.vazia:
        auditoria.registrar(db, "ATUALIZACAO_PLANILHAS", usuario_id=usuario_id, entidade="carga", entidade_id="T25",
                            depois=resumo)
    return resumo


def relatorio(pl: Plano, d: Diferenca) -> dict[str, Any]:
    """A lista para conferência, em dados simples (JSON)."""
    def lote(lp: LoteP) -> dict[str, Any]:
        return {"conteiner": lp.conteiner, "material": _descricao(pl, lp), "kg": lp.saldo, "pecas": lp.pecas,
                "custo_kg": lp.custo_kg, "linha": (lp.origem or {}).get("linha")}
    return {
        "lotes": [lote(lp) for lp in d.lotes],
        "aguardando_conferencia": {ct: [lote(lp) for lp in lps] for ct, lps in sorted(d.aguardando.items())},
        "baixas": [{"op": b.op, "op_na_planilha": b.mov.op, "lote": b.lote, "conteiner": b.conteiner,
                    "material": b.material, "kg": -b.mov.kg, "data": b.mov.data.isoformat() if b.mov.data else None,
                    "corte_no_sistema": b.liberacao_id is not None} for b in d.baixas],
        "solicitacoes": [{"op": s.op, "cliente": s.cliente, "conteiner": s.lote.conteiner,
                          "material": _descricao(pl, s.lote), "pecas": s.quantidade, "situacao": s.situacao,
                          "kg": round(sum(lib.peso_kg for lib in s.liberacoes), 3),
                          "cop": next((lib.cop for lib in s.liberacoes if lib.cop), None)} for s in d.solicitacoes],
        "sas": [{"op": s.linha.op, "sa": s.linha.sa_codigo, "conteiner": s.linha.origem_ct,
                 "material": f"{s.linha.material or ''} {s.linha.dimensao or ''}".strip(), "pecas": s.linha.qtde,
                 "kg": s.linha.peso} for s in d.sas],
        "itens": [{"codigo": it.codigo_mega, "descricao": it.descricao} for it in d.itens],
        "conferir": [x for x in d.conferir if x["tipo"] not in EM_ANDAMENTO],
        "em_andamento": [x for x in d.conferir if x["tipo"] in EM_ANDAMENTO],
    }
