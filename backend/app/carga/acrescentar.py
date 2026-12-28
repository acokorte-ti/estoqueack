"""Atualização diária pelas planilhas (spec v3.36 §10.10): só ACRESCENTA o que falta no sistema.

Usa o mesmo plano da carga (`plano.montar`, com as correções respondidas) e o compara com o banco. Nunca apaga nem
altera o que existe: o que já está no sistema fica como está, e o que diverge vai para a lista "conferir".

`comparar` só lê; `gravar` lança o que `comparar` achou. Rodar duas vezes não duplica nada.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from itertools import combinations
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (Auditoria, CadastroSa, Conteiner, Cop, CopItem, CorteItu, Destinacao, ItemMP, LiberacaoCorte,
                        Liga, Lote, Movimento, NfTransferencia, Nota, SolicitacaoCorte)
from app.services import auditoria, movimentos

from .gravar import EMITENTE_CARGA, CargaRecusada, _ts, numero_nf
from .plano import ItemP, LoteP, MovP, Plano, SaP, SolP, chave_familia, chave_mat

TOL = 1.0              # kg: diferença de arredondamento entre a planilha e o sistema
PARECIDO = 0.10        # baixa só do sistema com até 10 % de diferença: pode ser a da planilha, com outra OP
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
    seguradas: set[int] = field(default_factory=set)              # id(MovP) da baixa que foi para conferência
    ops_seguradas: set[int] = field(default_factory=set)          # OPs dessas baixas: corte e SA esperam junto
    op_no_sistema: dict[int, int] = field(default_factory=dict)   # OP da planilha → OP do mesmo pedido no sistema

    def segurar(self, movs: list[MovP]) -> None:
        self.seguradas |= {id(m) for m in movs}
        self.ops_seguradas |= {m.op for m in movs if m.op}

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


def _casar(lps: list[LoteP], lotes: list[Lote], ops_do_lote: dict[int, set[int]]) -> tuple[
        list[tuple[LoteP, Lote]], list[LoteP]]:
    """Linhas e lotes do mesmo contêiner e liga × bitola. Casa pelo material e peso inicial (no empate, pelo lote que já
    tem as OPs da linha), depois só pelo material, depois só pelo peso; o último de cada lado casa por exclusão
    (material corrigido na T27). A ordem das linhas só decide entre linhas iguais e sem baixa."""
    pares: list[tuple[LoteP, Lote]] = []
    chave = {l.id: _chave_item_rj(l.item, l.item.liga.codigo) for l in lotes}

    def peso(lp: LoteP, l: Lote) -> bool:
        return abs(float(l.peso_inicial_kg) - lp.peso_inicial) <= TOL

    for passada in ("material e peso", "material", "peso"):
        resto = []
        # as linhas com mais OPs em comum com algum lote escolhem primeiro
        ops = {id(lp): {m.op for m in lp.movimentos if m.op} for lp in lps}
        for lp in sorted(lps, key=lambda x: -max((len(ops[id(x)] & ops_do_lote.get(l.id, set())) for l in lotes),
                                                 default=0)):
            if passada == "peso":
                cand = [l for l in lotes if peso(lp, l)]
                if len(cand) != 1 or sum(peso(x, cand[0]) for x in lps) != 1:
                    cand = []
            else:
                cand = [l for l in lotes if chave[l.id] == lp.item and (passada == "material" or peso(lp, l))]
            if not cand:
                resto.append(lp)
                continue
            lote = max(cand, key=lambda l: len(ops[id(lp)] & ops_do_lote.get(l.id, set())))
            pares.append((lp, lote))
            lotes = [l for l in lotes if l.id != lote.id]
        lps = resto
    if len(lps) == 1:
        pares.append((lps[0], lotes[0]))
        lps = []
    return pares, lps


def _lotes(db: Session, pl: Plano, d: Diferenca, liberados: set[str]) -> None:
    """Casa cada linha da ESTOQUE 2026 com o lote do sistema, por contêiner + liga × bitola."""
    no_db: dict[tuple, list[Lote]] = defaultdict(list)
    for lote, item, ct in db.execute(
            select(Lote, ItemMP, Conteiner.codigo).join(ItemMP, Lote.item_mp_id == ItemMP.id)
            .join(Conteiner, Lote.conteiner_id == Conteiner.id)
            .where(Lote.planta_fiscal == "RJ", Lote.lote_pai_id.is_(None), Lote.tipo == "ORIGINAL",
                   Lote.local_fisico == "RJ").order_by(Lote.id)):
        no_db[(ct, chave_familia(item.descricao))].append(lote)
    # contêiner já cadastrado nunca entra de novo, mesmo liberado: material corrigido viraria um segundo lote. Fica de
    # fora só o que existe por uma entrada em Itu (T15), sem nenhum lote do RJ.
    plantas: dict[str, set[str | None]] = defaultdict(set)
    for ct, planta in db.execute(select(Conteiner.codigo, Lote.planta_fiscal)
                                 .outerjoin(Lote, Lote.conteiner_id == Conteiner.id)):
        plantas[ct].add(planta)
    cts = {ct for ct, p in plantas.items() if p != {"ITU"}}
    ops_do_lote: dict[int, set[int]] = defaultdict(set)
    for lote_id, op in db.execute(select(Movimento.lote_id, Movimento.op).where(Movimento.op.is_not(None))):
        ops_do_lote[lote_id].add(op)
    no_plano: dict[tuple, list[LoteP]] = defaultdict(list)
    for lp in pl.lotes:
        if lp.estoque.startswith("RJ_NO_RIO") and lp.conteiner:
            no_plano[(lp.conteiner, chave_familia(_descricao(pl, lp)))].append(lp)
    for (ct, _fam), lps in no_plano.items():
        achados = no_db.get((ct, _fam), [])
        if len(achados) == len(lps):
            pares, sem_par = _casar(lps, achados, ops_do_lote)
            d.lote_db.update({id(lp): lote.id for lp, lote in pares})
            if any(lp.estoque == "RJ_NO_RIO" for lp in sem_par):
                d.aviso("LINHAS_DO_MATERIAL", f"{ct} {_descricao(pl, sem_par[0])}: {len(sem_par)} linhas da ESTOQUE "
                        "2026 sem lote igual no sistema; as baixas delas não entram.", conteiner=ct)
            continue
        ativos = [lp for lp in lps if lp.estoque == "RJ_NO_RIO"]
        if not ativos:
            continue                                  # contêiner já esgotado, só no HISTORICO: não muda saldo
        if achados:
            d.aviso("LINHAS_DO_MATERIAL", f"{ct} {_descricao(pl, lps[0])}: {len(lps)} linha(s) na ESTOQUE 2026 e "
                    f"{len(achados)} lote(s) no sistema; as baixas não entram.", conteiner=ct)
        elif ct in liberados and ct not in cts:
            d.lotes += ativos
        elif ct in cts:
            d.aviso("MATERIAL_NOVO_NO_CONTEINER", f"{ct} {_descricao(pl, ativos[0])}: "
                    f"{sum(lp.saldo for lp in ativos):.1f} kg na ESTOQUE 2026; o contêiner já existe no sistema, mas "
                    "sem esse material.", conteiner=ct, kg=round(sum(lp.saldo for lp in ativos), 3))
        else:
            d.aguardando.setdefault(ct, []).extend(ativos)


def _ops_trocadas(db: Session, pl: Plano, d: Diferenca) -> None:
    """OP que o sistema e a planilha têm com números diferentes: trocada no sistema (T08, T11) ou corrigida no Controle
    de Corte depois de lançada. `d.op_no_sistema`: OP da planilha → OP com que o mesmo corte está no sistema."""
    sols = list(db.scalars(select(SolicitacaoCorte).where(SolicitacaoCorte.situacao != "CANCELADA")))
    no_db, ops_plano = {s.op for s in sols}, {s.op for s in pl.solicitacoes}
    trocas: dict[int, int] = {}
    for antes, depois in db.execute(select(Auditoria.antes, Auditoria.depois).where(
            Auditoria.acao.in_(("SOLICITACAO_OP_TROCADA", "COP_ITEM_EDITADO"))).order_by(Auditoria.id)):
        velha, nova = (antes or {}).get("op"), (depois or {}).get("op")
        if velha and nova and velha != nova:
            trocas = {o: (nova if n == velha else n) for o, n in trocas.items()} | {velha: nova}
    for velha, nova in trocas.items():
        if velha != nova and nova in no_db and nova not in ops_plano:
            d.op_no_sistema[velha] = nova
    sem_linha = [x for x in sols if x.origem_ref and x.op not in ops_plano]     # da planilha, e a OP saiu dela
    for s in pl.solicitacoes:
        if s.op in no_db or s.op in d.op_no_sistema:
            continue
        x = next((x for x in sem_linha if x.lote_id == d.lote_db.get(id(s.lote)) and (
            (x.item_codigo, x.quantidade) == (s.item_codigo, s.quantidade)
            or x.origem_ref.get("linha") == (s.origem or {}).get("linha"))), None)
        if x is not None:
            d.op_no_sistema[s.op] = x.op


class _Sistema:
    """O que o sistema já tem: kg que saiu por lote e OP, cortes sem baixa, pedidos abertos."""

    def __init__(self, db: Session, pl: Plano, d: Diferenca) -> None:
        self.saiu: dict[tuple[int, int | None], float] = defaultdict(float)     # (lote, OP) → kg líquido que saiu
        self.por_op: dict[int, set[int]] = defaultdict(set)                     # OP → lotes com baixa
        self.corrigidas: dict[tuple[int, int], tuple[int, float]] = {}   # (lote, OP da planilha) → OP certa, kg lançado
        self.trocadas: dict[tuple[int, int], int] = {}                   # (lote, OP do movimento) → OP atual do corte
        self.estornadas: set[tuple[int, int | None]] = set()
        self.ajuste: dict[int, date] = {}                                # lote → data do último ajuste de saldo
        self.ops_estoque = {m.op for lp in pl.lotes for m in lp.movimentos if m.tipo == "SAIDA_CORTE_RJ" and m.op}
        self.ops_plano = {s.op for s in pl.solicitacoes}
        estorno_de = dict(db.execute(select(Movimento.id, Movimento.op).where(Movimento.op.is_not(None))).all())
        op_do_corte = dict(db.execute(
            select(LiberacaoCorte.id, SolicitacaoCorte.op)
            .join(SolicitacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)).all())
        com_baixa = set()
        for m in db.scalars(select(Movimento)):
            op = m.op or estorno_de.get(m.estorno_de_id)
            atual = op_do_corte.get(m.liberacao_id) or op
            if m.tipo == "AJUSTE_INVENTARIO" and not m.liberacao_id and not m.origem_ref:
                dia = m.data_referencia or m.criado_em.date()
                self.ajuste[m.lote_id] = max(dia, self.ajuste.get(m.lote_id, dia))
            # o ajuste ligado a um corte é o peso corrigido no COP (T11): conta como baixa
            if m.tipo not in TIPOS_BAIXA and not (m.tipo == "ESTORNO" and op) and not (
                    m.tipo == "AJUSTE_INVENTARIO" and m.liberacao_id):
                continue
            if m.tipo in TIPOS_BAIXA and m.liberacao_id:
                com_baixa.add(m.liberacao_id)
            if m.origem_ref and m.origem_ref.get("op_planilha"):
                self.corrigidas[(m.lote_id, m.origem_ref["op_planilha"])] = (atual, -float(m.kg))
            if m.tipo == "ESTORNO":
                self.estornadas |= {(m.lote_id, op), (m.lote_id, atual)}
            self.saiu[(m.lote_id, atual)] -= float(m.kg)
            if atual:
                self.por_op[atual].add(m.lote_id)
            if op and op != atual:
                self.trocadas[(m.lote_id, op)] = atual
                if atual not in self.ops_estoque:     # a planilha ainda pode estar com a OP antiga
                    self.por_op[op].add(m.lote_id)
        sols = db.execute(select(SolicitacaoCorte.op, SolicitacaoCorte.situacao, SolicitacaoCorte.lote_id)).all()
        validas = {op for op, sit, _ in sols if sit != "CANCELADA"}
        self.canceladas = {op for op, _, _ in sols} - validas
        self.lotes_abertos = {lid for _, sit, lid in sols if sit in ABERTAS}
        # a que entra aberta nesta rodada também conta: quem baixa é o registro do corte no sistema
        self.abertas = {op for op, sit, _ in sols if sit in ABERTAS} | {
            s.op for s in pl.solicitacoes
            if s.situacao in ABERTAS and not s.liberacoes and s.op not in validas | self.canceladas}
        self.conhecidas = validas | set(db.scalars(select(CorteItu.op))) | self.ops_plano
        self.com_sa = {(sp.linha.op, sp.linha.origem_ct) for sp in pl.sas if sp.linha.op}
        self.cortes: dict[int, list[LiberacaoCorte]] = defaultdict(list)        # OP → cortes sem a baixa do saldo
        for op, lib in db.execute(select(SolicitacaoCorte.op, LiberacaoCorte)
                                  .join(LiberacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
                                  .where(LiberacaoCorte.estornada.is_(False)).order_by(LiberacaoCorte.id)):
            if lib.id not in com_baixa:
                self.cortes[op].append(lib)


def _ja_no_ajuste(novas: list[Baixa], falta: float, ajuste: date | None) -> list[Baixa]:
    """`falta`: kg que o sistema já descontou do lote sem corte (ajuste T18 ou T27). As baixas até a data do ajuste que
    somam esse peso já estão nele; se nenhuma combinação fecha, as que cabem nele também esperam a conferência."""
    if falta <= TOL or ajuste is None:
        return []
    cand = [b for b in novas if b.mov.data is None or b.mov.data <= ajuste][:12]
    for n in range(1, len(cand) + 1):
        for grupo in combinations(cand, n):
            if abs(-sum(b.mov.kg for b in grupo) - falta) <= TOL:
                return list(grupo)
    return [b for b in cand if -b.mov.kg <= falta + TOL]


def _baixas(pl: Plano, d: Diferenca, sis: _Sistema, lotes: dict[int, Lote]) -> None:
    """Baixa da ESTOQUE 2026 que não existe no sistema (mesmo lote + mesma OP). Movimento não se apaga: só entra a que
    não pode estar lá de outra forma."""
    for lp in pl.lotes:
        lid = d.lote_db.get(id(lp))
        if lid is None or lp.estoque != "RJ_NO_RIO":
            continue
        lote, mat = lotes[lid], _descricao(pl, lp)
        rotulo = f"{lp.conteiner} {mat} ({lote.codigo})"
        na_planilha: dict[int | None, list[MovP]] = defaultdict(list)
        for m in lp.movimentos:
            if m.tipo == "SAIDA_CORTE_RJ":
                na_planilha[m.op].append(m)
        kg_de = {op: round(-sum(m.kg for m in movs), 3) for op, movs in na_planilha.items()}
        no_lote = {op: kg for (l, op), kg in sis.saiu.items() if l == lid}
        # baixas do lote que só o sistema tem: a mesma baixa pode estar lá com outra OP (digitada errada)
        fora = {op: kg for op, kg in no_lote.items() if op not in na_planilha}
        corrigidas = {}
        for (l, op), (certa, kg) in sis.corrigidas.items():
            # vale enquanto a planilha estiver com a OP errada; corrigida lá, a OP errada volta a ser uma OP comum
            if l == lid and op in na_planilha and not (
                    certa in kg_de and abs(kg_de[certa] - no_lote.get(certa, 0.0)) <= TOL):
                corrigidas[op] = kg
                if certa in fora:
                    fora[certa] -= kg
        so_sistema = {op: kg for op, kg in fora.items() if kg > TOL}
        livre, avisos, novas = float(lote.saldo_kg), len(d.conferir), []
        for op, movs in na_planilha.items():
            kg = kg_de[op]
            no_sistema = round(corrigidas.get(op, no_lote.get(op, 0.0)), 3)
            outras = {o for m in movs for o in m.ops} - {op}
            if abs(kg - no_sistema) <= TOL or (
                    outras and abs(kg - no_sistema - sum(fora.get(o, 0.0) for o in outras)) <= TOL):
                continue
            dados = {"op": op, "lote": lote.codigo, "conteiner": lp.conteiner, "kg_planilha": kg,
                     "kg_sistema": no_sistema}
            nova = d.op_no_sistema.get(op) or sis.trocadas.get((lid, op))
            proprios = [x for x in sis.cortes[op] if x.lote_id == lid]
            do_corte = bool(proprios) and (op not in sis.abertas or any(
                abs(kg - p) <= TOL for p in [*(float(x.peso_real_kg) for x in proprios),
                                             sum(float(x.peso_real_kg) for x in proprios)]))
            confirmada = op not in sis.canceladas and any(m.liberacao is not None for m in movs)
            gemeo = [] if op in sis.conhecidas or confirmada or len(movs) > 1 else [
                (o, x) for o, xs in sis.cortes.items() for x in xs
                if o not in na_planilha and x.lote_id == lid and abs(float(x.peso_real_kg) - kg) <= TOL]
            lancar: Baixa | list[Baixa] | None = None
            if op is None:
                d.aviso("CONSUMO_SEM_OP", f"{rotulo}: {kg:.1f} kg sem OP na planilha e {no_sistema:.1f} kg no "
                        "sistema.", **dados)
            elif no_sistema > TOL:
                d.aviso("PESO_DIFERENTE", f"OP {op}, {rotulo}: {kg:.1f} kg na planilha e {no_sistema:.1f} kg no "
                        "sistema.", **dados)
            elif outras and any(fora.get(o, 0.0) > TOL or o in sis.abertas for o in outras):
                d.aviso("VARIAS_OPS", f"{rotulo}: {kg:.1f} kg na planilha para as OPs "
                        f"{', '.join(map(str, sorted({op} | outras)))}; parte já está no sistema.", **dados)
            elif nova and nova not in na_planilha and (no_lote.get(nova, 0.0) > TOL or nova in sis.abertas
                                                       or op in d.op_no_sistema):
                d.aviso("OP_DIFERENTE", f"{rotulo}: a baixa de {kg:.1f} kg está na OP {op} na planilha; no sistema "
                        f"esse corte está na OP {nova}.", **dados)
            elif (lid, op) in sis.estornadas:
                d.aviso("CORTE_ESTORNADO", f"OP {op}, {rotulo}: {kg:.1f} kg na planilha, mas o corte foi estornado no "
                        "sistema.", **dados)
            elif do_corte and kg <= livre + 0.0005:
                libs = [x for x in proprios if abs(float(x.peso_real_kg) - kg) <= TOL] or proprios
                lib = (libs[0].id, libs[0].solicitacao_id) if len(libs) == 1 else (None, None)
                lancar = [Baixa(lid, lote.codigo, lp.conteiner, mat, m, *lib) for m in movs]
            elif len(gemeo) == 1 and kg <= livre + 0.0005:
                # corte já registrado no lote, com o mesmo peso e sem a baixa: é ele, com a OP errada na planilha
                certa, corte = gemeo[0]
                sis.cortes[certa].remove(corte)
                lancar = [Baixa(lid, lote.codigo, lp.conteiner, mat, movs[0], corte.id, corte.solicitacao_id,
                                op_corrigida=certa)]
            elif (outra := next((o for o, k in so_sistema.items() if abs(k - kg) <= TOL or (
                    not confirmada and o not in sis.ops_estoque | sis.ops_plano and abs(k - kg) <= kg * PARECIDO)),
                    "")) != "":
                d.aviso("OP_DIFERENTE", f"{rotulo}: a baixa de {kg:.1f} kg está na OP {op} na planilha e "
                        f"{f'na OP {outra}' if outra else 'sem OP'} no sistema.", **dados)
            elif sis.por_op.get(op, set()) - {lid}:
                d.aviso("BAIXA_EM_OUTRO_LOTE", f"OP {op}: a planilha baixa {kg:.1f} kg de {rotulo}; no sistema a "
                        "baixa dessa OP está em outro lote.", **dados)
            elif op in sis.abertas:
                d.aviso("CORTE_ABERTO_NO_SISTEMA", f"OP {op}, {rotulo}: {kg:.1f} kg baixados na planilha, mas o corte "
                        "ainda não foi registrado no sistema.", **dados)
            elif kg > livre + 0.0005:
                d.aviso("SALDO_NAO_COMPORTA", f"OP {op}, {rotulo}: a planilha baixa {kg:.1f} kg e o lote tem "
                        f"{livre:.1f} kg no sistema.", **dados)
            elif op not in sis.conhecidas and (op, lp.conteiner) not in sis.com_sa and (
                    so_sistema or lid in sis.lotes_abertos):
                d.aviso("OP_SEM_CORTE", f"OP {op}, {rotulo}: {kg:.1f} kg na planilha e nenhum corte dessa OP; o lote "
                        "tem corte aberto ou baixa de outra OP no sistema, pode ser a mesma com a OP digitada errada.",
                        **dados)
            else:
                libs = sis.cortes[op]                 # corte da OP registrado em outro lote, sem a baixa
                lib = (libs[0].id, libs[0].solicitacao_id) if len(libs) == 1 else (None, None)
                lancar = [Baixa(lid, lote.codigo, lp.conteiner, mat, m, *lib) for m in movs]
            if lancar is None:
                d.segurar(movs)
            else:
                novas += lancar
                livre -= kg
        # peso de abertura (saldo + o que saiu para OP) nos dois lados: a diferença é ajuste ou peso inicial mudado
        falta = round(lp.saldo + sum(kg_de.values()) - float(lote.saldo_kg) - sum(no_lote.values()), 3)
        no_ajuste = _ja_no_ajuste(novas, falta, sis.ajuste.get(lid))
        if no_ajuste:
            d.segurar([b.mov for b in no_ajuste])
            d.aviso("BAIXA_JA_AJUSTADA", f"{rotulo}: OP {', '.join(str(b.mov.op) for b in no_ajuste)}, "
                    f"{-sum(b.mov.kg for b in no_ajuste):.1f} kg na planilha; o saldo do lote já foi ajustado no "
                    f"sistema em {falta:.1f} kg.", lote=lote.codigo, conteiner=lp.conteiner, kg=falta)
        d.baixas += [b for b in novas if not any(b is x for x in no_ajuste)]
        if len(d.conferir) == avisos and abs(falta) > TOL:
            saldo = float(lote.saldo_kg) + sum(b.mov.kg for b in novas)
            d.aviso("SALDO_DIFERENTE", f"{rotulo}: {saldo:.1f} kg no sistema e {saldo + falta:.1f} kg pela planilha.",
                    lote=lote.codigo, conteiner=lp.conteiner, kg=-falta)
    for lp in d.lotes:                                # contêiner novo que já chega com baixas na planilha
        rotulo = f"{lp.conteiner} {_descricao(pl, lp)}"
        for m in (m for m in lp.movimentos if m.tipo == "SAIDA_CORTE_RJ" and m.op):
            dados = {"op": m.op, "conteiner": lp.conteiner, "kg_planilha": -m.kg}
            if m.op in sis.abertas:
                d.aviso("CORTE_ABERTO_NO_SISTEMA", f"OP {m.op}, {rotulo}: {-m.kg:.1f} kg baixados na planilha, mas o "
                        "corte ainda não foi registrado no sistema.", **dados)
            elif sis.por_op.get(m.op) or m.op in d.op_no_sistema:
                d.aviso("BAIXA_EM_OUTRO_LOTE", f"OP {m.op}: a planilha baixa {-m.kg:.1f} kg de {rotulo}; no sistema a "
                        "baixa dessa OP está em outro lote.", **dados)
            else:
                continue
            d.segurar([m])


def _solicitacoes(db: Session, pl: Plano, d: Diferenca, sis: _Sistema) -> None:
    """Linha do Controle de Corte cuja OP não tem nenhuma solicitação no sistema."""
    no_db: dict[int, list[str]] = defaultdict(list)
    for op, sit in db.execute(select(SolicitacaoCorte.op, SolicitacaoCorte.situacao)):
        no_db[op].append(sit)
    itu = set(db.scalars(select(CorteItu.op)))
    cops = {n: (ref, sit) for n, ref, sit in db.execute(select(Cop.numero, Cop.origem_ref, Cop.situacao))}
    lotes_novos = {id(lp) for lp in d.lotes}
    baixado = {id(m.liberacao) for lp in pl.lotes for m in lp.movimentos if m.liberacao is not None}
    ops_baixadas = {op for op, ls in sis.por_op.items() if ls} | {b.op for b in d.baixas}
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
        if s.op in d.op_no_sistema:
            d.aviso("OP_TROCADA", f"OP {s.op} ({ct} {mat}): o mesmo pedido está no sistema com a OP "
                    f"{d.op_no_sistema[s.op]}.", **dados)
        elif s.liberacoes and s.op in d.ops_seguradas:
            continue                                  # a baixa dela já está na lista: o corte entra junto com a baixa
        elif any(id(lp) not in lotes_novos and id(lp) not in d.lote_db
                 for lp in [s.lote, *(lib.lote for lib in s.liberacoes)]):
            d.aviso("SOLICITACAO_SEM_LOTE", f"OP {s.op} ({ct} {mat}): sem lote correspondente no sistema.", **dados)
        elif s.op in itu:
            d.aviso("OP_CORTADA_EM_ITU", f"OP {s.op} ({ct} {mat}): no Controle de Corte do RJ, mas no sistema foi "
                    "cortada em Itu.", **dados)
        elif any(lib.cop in cops and cops[lib.cop][1] == "RECEBIDO" and lib.situacao_item == "EM_TRANSITO"
                 for lib in s.liberacoes):
            d.aviso("COP_JA_RECEBIDO", f"OP {s.op} ({ct} {mat}): ainda em trânsito na planilha, mas o COP "
                    f"{s.liberacoes[0].cop} já está recebido no sistema.", **dados)
        elif any(lib.cop in cops and not cops[lib.cop][0] for lib in s.liberacoes):
            d.aviso("COP_DO_SISTEMA", f"OP {s.op} ({ct} {mat}): está no COP {s.liberacoes[0].cop}, que foi feito no "
                    "sistema sem essa OP.", **dados)
        elif not s.liberacoes and s.situacao in ABERTAS and s.op in ops_baixadas:
            d.aviso("PEDIDO_JA_BAIXADO", f"OP {s.op} ({ct} {mat}): aberta no Controle de Corte, mas a baixa dela já "
                    "está no sistema.", **dados)
        else:
            d.solicitacoes.append(s)
            if any(id(lib) not in baixado for lib in s.liberacoes):
                d.aviso("CORTE_SEM_BAIXA", f"OP {s.op} ({ct} {mat}): cortada no Controle de Corte, mas sem a baixa na "
                        "ESTOQUE 2026. O saldo do lote não muda.", **dados)


def _sas(db: Session, pl: Plano, d: Diferenca) -> None:
    """Linha da planilha de SA, já com código, que o sistema não tem. Só entra quando o corte também veio da planilha: o
    corte feito no sistema gera o próprio SA, e SA sem corte deixaria o saldo sem a baixa."""
    no_db: dict[int, list[CadastroSa]] = defaultdict(list)
    codigos_sem_op = set()
    for sa in db.scalars(select(CadastroSa)):
        if sa.op is None:
            codigos_sem_op.add(sa.sa_codigo)
        else:
            no_db[sa.op].append(sa)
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
        if op in d.ops_seguradas or op in d.op_no_sistema or any(
                sp.linha.origem_ct in d.aguardando for sp in linhas):
            continue                                  # entra junto com a baixa ou com o contêiner
        if no_db[op]:
            faltam = len(com_codigo) - len(no_db[op])
            if faltam <= 0:
                continue
            # SA que ganhou o código (ou a linha) depois dos outros da mesma OP
            resto = list(no_db[op])
            novas = []
            for sp in com_codigo:
                igual = next((sa for sa in resto if sa.sa_codigo == sp.linha.sa_codigo and
                              sa.quantidade == sp.linha.qtde and
                              abs(float(sa.peso_kg or 0) - (sp.linha.peso or 0)) <= TOL), None)
                if igual is None:
                    novas.append(sp)
                else:
                    resto.remove(igual)
            if resto or len(novas) != faltam or op in do_sistema or op not in da_planilha:
                d.aviso("SA_A_MAIS_NA_PLANILHA", f"OP {op}: {len(com_codigo)} SAs com código na planilha e "
                        f"{len(no_db[op])} no sistema.", op=op)
            else:
                d.sas += novas
            continue
        if not com_codigo:
            continue                                  # ainda sem código na planilha
        x = com_codigo[0].linha
        if any(sp.linha.sa_codigo in codigos_sem_op for sp in com_codigo):
            d.aviso("SA_SEM_OP", f"OP {op}: o SA {x.sa_codigo} já está no sistema, sem OP.", op=op, sa=x.sa_codigo)
        elif op in do_sistema:
            d.aviso("SA_A_FAZER_NO_SISTEMA", f"OP {op}: a planilha já tem o SA {x.sa_codigo}; no "
                    "sistema ele sai quando o corte e o COP forem fechados.", op=op)
        elif op not in da_planilha:
            d.aviso("SA_SEM_CORTE", f"OP {op}: SA {x.sa_codigo} na planilha ({x.origem_ct or 'sem contêiner'} "
                    f"{x.material or ''} {x.dimensao or ''}, {sum(s.linha.peso or 0 for s in linhas):.1f} kg), sem "
                    "nenhum corte no sistema: o saldo não foi baixado.", op=op, conteiner=x.origem_ct,
                    kg=round(sum(s.linha.peso or 0 for s in linhas), 3))
        else:
            d.sas += com_codigo


def travar(db: Session) -> None:
    """Antes de comparar para gravar: segura pedidos e lotes do RJ até o commit, na ordem em que os serviços travam
    (COP, solicitação, lote). Outra atualização ou um corte registrado no mesmo instante espera, e a mesma baixa não
    entra duas vezes."""
    for q in (select(Cop.id).order_by(Cop.id), select(SolicitacaoCorte.id).order_by(SolicitacaoCorte.id),
              select(Lote.id).where(Lote.planta_fiscal == "RJ").order_by(Lote.id)):
        db.execute(q.with_for_update()).all()


def comparar(db: Session, pl: Plano, liberados: set[str] | None = None) -> Diferenca:
    """O que falta no sistema. Não grava nada."""
    d = Diferenca()
    _lotes(db, pl, d, {c.strip().upper() for c in liberados or ()})
    _ops_trocadas(db, pl, d)
    sis = _Sistema(db, pl, d)
    _baixas(pl, d, sis, {l.id: l for l in db.scalars(select(Lote).where(Lote.id.in_(set(d.lote_db.values()))))})
    _solicitacoes(db, pl, d, sis)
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
                if id(m) not in d.seguradas:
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
    itens_por_cop: dict[int, set[str]] = defaultdict(set)
    for lib in (lib for s in d.solicitacoes for lib in s.liberacoes if lib.cop and lib.situacao_item):
        itens_por_cop[lib.cop].add(lib.situacao_item)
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
                recebido = itens_por_cop[lib.cop] == {"RECEBIDO"}
                situacao = ("RECEBIDO" if recebido else "RECEBIDO_PARCIAL" if "RECEBIDO" in itens_por_cop[lib.cop]
                            else "ENVIADO")
                cops[lib.cop] = Cop(numero=lib.cop, situacao=situacao,
                                    criado_em=_ts(lib.data), fechado_em=_ts(lib.data), enviado_em=_ts(lib.data),
                                    recebido_em=_ts(lib.data) if recebido else None,
                                    origem_ref=_ref({"arquivo": "CONTROLE DE CORTE - RIO DE JANEIRO.xlsx"}),
                                    observacao="Importado do Controle de Corte")
                db.add(cops[lib.cop])
                db.flush()
            db.add(CopItem(cop_id=cops[lib.cop].id, liberacao_id=corte.id, situacao=lib.situacao_item,
                           recebido_em=_ts(lib.data) if lib.situacao_item == "RECEBIDO" else None))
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
        # o corte que veio da planilha, desta rodada ou de uma anterior, no mesmo contêiner do SA; com mais de um, o das
        # mesmas peças e peso; na dúvida, o SA fica sem o item do COP
        do_ct = db.execute(
            select(LiberacaoCorte, CopItem)
            .join(SolicitacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
            .join(Lote, LiberacaoCorte.lote_id == Lote.id).join(Conteiner, Lote.conteiner_id == Conteiner.id)
            .outerjoin(CopItem, CopItem.liberacao_id == LiberacaoCorte.id)
            .where(SolicitacaoCorte.op == x.op, LiberacaoCorte.estornada.is_(False), Conteiner.codigo == x.origem_ct)
            .order_by(LiberacaoCorte.id)).all()
        livres = [(l, i) for l, i in do_ct if l.id not in usados]
        if len(do_ct) > 1:
            livres = [(l, i) for l, i in livres
                      if l.pecas == x.qtde and abs(float(l.peso_real_kg) - (x.peso or 0)) <= TOL]
        corte, item_cop = livres[0] if livres else (None, None)
        if corte is not None:
            usados.add(corte.id)
        solicitacao_id = corte.solicitacao_id if corte is not None else next(
            (l.solicitacao_id for l, _ in do_ct if len({y.solicitacao_id for y, _ in do_ct}) == 1), None)
        dt = x.data if x.data and x.data.year >= 2010 else date.today()
        extra = {"valor_precificador": x.valor_precificador, **x.extras}
        num = numero_nf(x.extras)
        nf = db.scalar(select(NfTransferencia).where(NfTransferencia.numero == num).order_by(
            NfTransferencia.emitente != EMITENTE_CARGA, NfTransferencia.id)) if num else None
        if num and nf is None:
            nf = NfTransferencia(numero=num, emitente=EMITENTE_CARGA)
            db.add(nf)
            db.flush()
        if nf is not None and item_cop is not None and item_cop.nf_id is None:
            item_cop.nf_id = nf.id
        db.add(CadastroSa(
            origem="CARGA", situacao="CONFIRMADO", data=dt, op=x.op, item_codigo=x.item, cliente=x.cliente,
            cop_item_id=item_cop.id if item_cop is not None else None, nf_id=nf.id if nf is not None else None,
            solicitacao_id=solicitacao_id,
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
