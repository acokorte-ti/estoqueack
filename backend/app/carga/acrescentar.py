"""Atualização diária pelas planilhas (spec v3.38 §10.10): só ACRESCENTA o que falta no sistema.

Usa o mesmo plano da carga (`plano.montar`, com as correções respondidas) e o compara com o banco. Nunca apaga nem
altera o que existe: o que já está no sistema fica como está, e o que diverge vai para a lista "conferir".

`comparar` só lê; `gravar` lança o que `comparar` achou. Rodar duas vezes não duplica nada.
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import (Auditoria, CadastroSa, Conteiner, Cop, CopItem, CorteItu, Destinacao, ItemMP, LiberacaoCorte,
                        Liga, Lote, Movimento, NfTransferencia, Nota, SolicitacaoCorte)
from app.services import auditoria, movimentos

from .gravar import EMITENTE_CARGA, CargaRecusada, _ts, numero_nf
from .planilhas import LinhaSa
from .plano import ItemP, LoteP, MovP, Plano, SaP, SolP, chave_familia, chave_mat

TOL = 1.0              # kg: diferença de arredondamento entre a planilha e o sistema
PARECIDO = 0.10        # baixa só do sistema com até 10 % de diferença: pode ser a da planilha, com outra OP
PERTO = 30             # dias entre o corte e a baixa para serem o mesmo, quando a OP não confirma
ATRASO = 10            # dias que a baixa pode levar para ser digitada depois da contagem que já a descontou
LINHA_NOVA = 60        # dias: linha do Controle de Corte mais velha que isso, sem lote, já foi vista na carga
LIMITE_NOVOS = 60      # baixas + solicitações + SAs numa rodada; acima disso, provavelmente é a planilha errada
ABERTAS = ("RASCUNHO", "ENVIADA", "MATERIAL_INSUFICIENTE", "CORTADA_PARCIAL")
FORA_DE_COP = ("CORTADA", "CORTADA_PARCIAL", "MATERIAL_INSUFICIENTE")     # os "cortes prontos" da T11
# avisos que se resolvem sozinhos quando o RJ ou Itu termina o lançamento no sistema
EM_ANDAMENTO = ("CORTE_ABERTO_NO_SISTEMA", "SA_A_FAZER_NO_SISTEMA", "CORTE_SEM_COP", "CORTE_SEM_PESO")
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
    ops_esperando: set[int] = field(default_factory=set)          # cortadas na planilha, ainda sem peso ou sem COP
    ops_ja_baixadas: set[int] = field(default_factory=set)        # a baixa dela já está no sistema com outra OP ou lote
    linhas_novas: set[int] = field(default_factory=set)           # id(SolP) de linha a mais de uma OP que já existe
    ops_refeitas: set[int] = field(default_factory=set)           # só com pedido cancelado, e com linha nova
    ops_canceladas: set[int] = field(default_factory=set)         # com linha cancelada de um pedido aberto no sistema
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
    # lotes com saldo cujo contêiner sumiu da planilha: contêiner "novo" igual a um deles é ele, com o código corrigido
    na_planilha = {lp.conteiner for lp in pl.lotes}
    sumidos = {(_chave_item_rj(l.item, l.item.liga.codigo), round(float(l.peso_inicial_kg))): ct
               for (ct, _), ls in no_db.items() if ct not in na_planilha for l in ls if float(l.saldo_kg) > TOL}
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
                        "2026 sem lote igual no sistema; as baixas delas não entram.", conteiner=ct,
                        material=_descricao(pl, sem_par[0]), linhas=len(sem_par))
            continue
        ativos = [lp for lp in lps if lp.estoque == "RJ_NO_RIO"]
        if not ativos:
            continue                                  # contêiner já esgotado, só no HISTORICO: não muda saldo
        if achados:
            d.aviso("LINHAS_DO_MATERIAL", f"{ct} {_descricao(pl, lps[0])}: {len(lps)} linha(s) na ESTOQUE 2026 e "
                    f"{len(achados)} lote(s) no sistema; as baixas não entram.", conteiner=ct,
                    material=_descricao(pl, lps[0]), linhas=[len(lps), len(achados)])
        elif ct not in cts and (velho := next((sumidos[k] for lp in ativos
                                               if (k := (lp.item, round(lp.peso_inicial))) in sumidos), None)):
            d.aguardando.setdefault(ct, []).extend(ativos)
            d.aviso("CONTEINER_RENOMEADO", f"{ct} {_descricao(pl, ativos[0])}: não está no sistema, mas é igual ao "
                    f"{velho}, que saiu da planilha. Se for o mesmo, corrigir o código do {velho} na T27; não entra "
                    "como novo.", conteiner=ct)
        elif ct in liberados and ct not in cts:
            d.lotes += ativos
        elif ct in cts:
            d.aviso("MATERIAL_NOVO_NO_CONTEINER", f"{ct} {_descricao(pl, ativos[0])}: "
                    f"{sum(lp.saldo for lp in ativos):.1f} kg na ESTOQUE 2026; o contêiner já existe no sistema, mas "
                    "sem esse material.", conteiner=ct, kg=round(sum(lp.saldo for lp in ativos), 3))
        else:
            d.aguardando.setdefault(ct, []).extend(ativos)
    for ct in sorted(liberados - set(cts) - na_planilha):
        d.aviso("LIBERADO_NAO_ENCONTRADO", f"{ct} está na lista de contêineres liberados, mas não existe na "
                "ESTOQUE 2026: conferir o código.", conteiner=ct)


def _parear(linhas: list[SolP], pedidos: list[SolicitacaoCorte], d: Diferenca) -> tuple[
        list[SolP], list[SolicitacaoCorte]]:
    """Linhas do Controle de Corte e pedidos da mesma OP. Devolve as linhas não canceladas que são de um pedido que o
    sistema não tem e os pedidos que ficaram sem linha."""
    linhas, pedidos = list(linhas), list(pedidos)

    def casar(vale_linha, *igual) -> None:
        for serve in igual:
            for s in [s for s in linhas if vale_linha(s)]:
                x = next((x for x in pedidos if serve(s, x)), None)
                if x is not None:
                    linhas.remove(s)
                    pedidos.remove(x)
                    if s.situacao == "CANCELADA" and x.situacao in ABERTAS:
                        d.ops_canceladas.add(s.op)

    def lote(s: SolP, x: SolicitacaoCorte) -> bool:
        return d.lote_db.get(id(s.lote)) == x.lote_id

    def viva(s: SolP) -> bool:
        return s.situacao != "CANCELADA"

    def voltou(s: SolP, x: SolicitacaoCorte) -> bool:
        """Entrou já cancelado pela planilha, e ela o reativou (cancelar no sistema não mexe na observação)."""
        return viva(s) and x.situacao == "CANCELADA" and bool(x.origem_ref) and (
            "CANCELAD" in (x.observacao or "").upper())

    def mesma_linha(s: SolP, x: SolicitacaoCorte) -> bool:
        return not voltou(s, x) and bool(x.origem_ref) and x.origem_ref.get("linha") == (s.origem or {}).get(
            "linha") and (lote(s, x) or x.quantidade == s.quantidade)

    casar(lambda s: not viva(s), lambda s, x: x.situacao != "CANCELADA" and mesma_linha(s, x))
    casar(lambda s: True, mesma_linha)
    casar(lambda s: not viva(s), lambda s, x: x.situacao == "CANCELADA" and lote(s, x))
    casar(viva, lambda s, x: x.situacao != "CANCELADA" and lote(s, x) and x.quantidade == s.quantidade,
          lambda s, x: x.situacao != "CANCELADA" and lote(s, x), lambda s, x: x.situacao != "CANCELADA",
          lambda s, x: lote(s, x) and x.quantidade == s.quantidade and not voltou(s, x))
    return [s for s in linhas if viva(s)], pedidos


def _ops_trocadas(db: Session, pl: Plano, d: Diferenca) -> None:
    """OP que o sistema e a planilha têm com números diferentes: trocada no sistema (T08, T11) ou corrigida no Controle
    de Corte depois de lançada. `d.op_no_sistema`: OP da planilha → OP com que o mesmo corte está no sistema."""
    todos: dict[int, list[SolicitacaoCorte]] = defaultdict(list)
    for x in db.scalars(select(SolicitacaoCorte).order_by(SolicitacaoCorte.id)):
        todos[x.op].append(x)
    sols = [x for xs in todos.values() for x in xs if x.situacao != "CANCELADA"]
    no_db, ops_plano = {s.op for s in sols}, {s.op for s in pl.solicitacoes}
    trocas: dict[int, int] = {}
    for antes, depois in db.execute(select(Auditoria.antes, Auditoria.depois).where(
            Auditoria.acao.in_(("SOLICITACAO_OP_TROCADA", "COP_ITEM_EDITADO"))).order_by(Auditoria.id)):
        velha, nova = (antes or {}).get("op"), (depois or {}).get("op")
        if velha and nova and velha != nova:
            trocas = {o: (nova if n == velha else n) for o, n in trocas.items()} | {velha: nova}

    def na_linha(s: SolP, x: SolicitacaoCorte) -> bool:
        return bool(x.origem_ref) and x.origem_ref.get("linha") == (s.origem or {}).get("linha") and (
            x.lote_id == d.lote_db.get(id(s.lote)))

    # com as duas OPs na planilha, a troca só vale enquanto a linha de origem do pedido ainda tem a OP antiga
    for velha, nova in trocas.items():
        if velha != nova and nova in no_db and (nova not in ops_plano or velha not in ops_plano or any(
                s.op == velha and s.situacao != "CANCELADA" and na_linha(s, x)
                for s in pl.solicitacoes for x in todos[nova])):
            d.op_no_sistema[velha] = nova
    # pedidos que vieram da planilha e cuja OP saiu dela (os trocados no sistema já estão explicados acima)
    com_linha = ops_plano | {c.op for _, c in pl.linhas_sem_pedido} | set(trocas.values())
    sem_linha = [x for x in sols if x.origem_ref and x.op not in com_linha]
    linhas: dict[int, list[SolP]] = defaultdict(list)
    for s in pl.solicitacoes:
        linhas[s.op].append(s)
    ops_com_defeito = {c.op for _, c in pl.linhas_sem_pedido}
    # a linha do pedido agora tem outra OP, e a OP antiga foi para outra linha, de outro pedido: é o mesmo pedido, com a
    # OP corrigida. Se a OP antiga ainda tem um pedido igual, ele só mudou de linha
    for s in pl.solicitacoes:
        if s.op in no_db or s.op in d.op_no_sistema:
            continue
        x = next((x for x in sols if na_linha(s, x) and x.quantidade == s.quantidade and not any(
            (y.quantidade, y.item_codigo) == (x.quantidade, x.item_codigo) and d.lote_db.get(id(y.lote)) == x.lote_id
            for y in linhas.get(x.op, []))), None)
        if x is not None and any(y is x for y in todos[x.op]):
            d.op_no_sistema[s.op] = x.op
            todos[x.op].remove(x)
            sem_linha = [y for y in sem_linha if y is not x]
    for op, ss in linhas.items():
        if op not in todos:
            continue
        novas, sem = _parear(ss, todos[op], d)
        d.linhas_novas |= {id(s) for s in novas}
        if novas and op not in no_db:
            d.ops_refeitas.add(op)                    # cancelada na planilha e pedida de novo em outra linha
        if op not in ops_com_defeito and op not in set(trocas.values()):
            # linha copiada com a OP repetida e corrigida depois: o segundo pedido da OP ficou sem linha
            sem_linha += [x for x in sem if x.origem_ref and x.situacao != "CANCELADA"]
    for s in pl.solicitacoes:
        if s.op in no_db or s.op in d.op_no_sistema:
            continue
        x = next((x for x in sem_linha if x.lote_id == d.lote_db.get(id(s.lote)) and (
            (x.item_codigo, x.quantidade) == (s.item_codigo, s.quantidade)
            or x.origem_ref.get("linha") == (s.origem or {}).get("linha"))), None)
        if x is not None:
            d.op_no_sistema[s.op] = x.op
            sem_linha.remove(x)
    for x in sem_linha:
        if x.situacao in ABERTAS:
            d.aviso("PEDIDO_SAIU_DA_PLANILHA", f"OP {x.op}: o pedido de {x.quantidade} peças, aberto no sistema, não "
                    f"está mais no Controle de Corte (era a linha {x.origem_ref.get('linha')}).", op=x.op,
                    linha=x.origem_ref.get("linha"))


class _Sistema:
    """O que o sistema já tem: kg que saiu por lote e OP, cortes sem baixa, pedidos abertos."""

    def __init__(self, db: Session, pl: Plano, d: Diferenca) -> None:
        self.saiu: dict[tuple[int, int | None], float] = defaultdict(float)     # (lote, OP) → kg líquido que saiu
        self.por_op: dict[int, set[int]] = defaultdict(set)                     # OP → lotes com baixa
        self.corrigidas: dict[tuple[int, int], tuple[int, float]] = {}   # (lote, OP da planilha) → OP certa, kg lançado
        self.trocadas: dict[tuple[int, int], int] = {}                   # (lote, OP do movimento) → OP atual do corte
        self.estornadas: set[tuple[int, int | None]] = set()
        # lote → movimentos de baixa que vieram da planilha, na carga ou na atualização, com a OP atual do corte
        self.da_planilha: dict[int, list[tuple[Movimento, int | None]]] = defaultdict(list)
        self.devolvido: dict[int, list[tuple[int, float]]] = defaultdict(list)  # lote → ajustes a mais (id, kg)
        self.soltas: dict[tuple[int, int | None], float] = defaultdict(float)   # baixas sem ligação com um corte
        self.acertado: dict[int, float] = defaultdict(float)     # lote → kg de baixa errada já devolvidos por ajuste
        self.colunas: dict[tuple[int, int | None], set[str | None]] = {}        # (lote, OP) das `_sobras`
        self.lancado: dict[tuple[int, int | None], float] = {}
        self.dias: dict[tuple[int, int | None], set[date | None]] = {}
        self.ajuste: dict[int, date] = {}                                # lote → data do último ajuste de saldo
        self.tirado: dict[int, float] = defaultdict(float)       # lote → kg dos ajustes a menos, desde o último a mais
        self.ops_estoque = {m.op for lp in pl.lotes for m in lp.movimentos if m.tipo == "SAIDA_CORTE_RJ" and m.op}
        self.ops_plano = {s.op for s in pl.solicitacoes}
        estorno_de = dict(db.execute(select(Movimento.id, Movimento.op).where(Movimento.op.is_not(None))).all())
        op_do_corte = dict(db.execute(
            select(LiberacaoCorte.id, SolicitacaoCorte.op)
            .join(SolicitacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)).all())
        com_baixa = set()
        for m in db.scalars(select(Movimento).order_by(Movimento.id)):
            op = m.op or estorno_de.get(m.estorno_de_id)
            atual = op_do_corte.get(m.liberacao_id) or op
            if m.tipo == "AJUSTE_INVENTARIO" and not m.liberacao_id and not m.origem_ref:
                dia = m.data_referencia or m.criado_em.date()
                self.ajuste[m.lote_id] = max(dia, self.ajuste.get(m.lote_id, dia))
                self.tirado[m.lote_id] = 0.0 if float(m.kg) > 0 else self.tirado[m.lote_id] - float(m.kg)
                if float(m.kg) > 0:
                    self.devolvido[m.lote_id].append((m.id, float(m.kg)))
            # o ajuste ligado a um corte é o peso corrigido no COP (T11): conta como baixa
            if m.tipo not in TIPOS_BAIXA and not (m.tipo == "ESTORNO" and op) and not (
                    m.tipo == "AJUSTE_INVENTARIO" and m.liberacao_id):
                continue
            if m.tipo in TIPOS_BAIXA:
                if m.liberacao_id:
                    com_baixa.add(m.liberacao_id)
                else:
                    self.soltas[(m.lote_id, atual)] -= float(m.kg)
                if m.origem_ref and m.tipo == "SAIDA_CORTE_RJ":
                    self.da_planilha[m.lote_id].append((m, atual))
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
        self.canceladas = {op for op, _, _ in sols} - validas - d.ops_refeitas
        # a que entra aberta nesta rodada também conta: quem baixa é o registro do corte no sistema
        entram = [s for s in pl.solicitacoes if s.situacao in ABERTAS and not s.liberacoes
                  and (id(s) in d.linhas_novas if s.op in d.ops_refeitas else s.op not in validas | self.canceladas)]
        self.lotes_abertos = {lid for _, sit, lid in sols if sit in ABERTAS} | {
            d.lote_db[id(s.lote)] for s in entram if id(s.lote) in d.lote_db}
        self.novos_abertos = {id(s.lote) for s in entram}
        self.abertas = {op for op, sit, _ in sols if sit in ABERTAS} | {s.op for s in entram}
        self.conhecidas = validas | set(db.scalars(select(CorteItu.op))) | self.ops_plano
        self.com_sa = {(sp.linha.op, sp.linha.origem_ct) for sp in pl.sas if sp.linha.op}
        # OP com pedido, corte ou SA no próprio contêiner
        self.no_conteiner = self.com_sa | {(s.op, lp.conteiner) for s in pl.solicitacoes
                                           for lp in [s.lote, *(lib.lote for lib in s.liberacoes)]}
        for q in (select(SolicitacaoCorte.op, Conteiner.codigo).join(Lote, SolicitacaoCorte.lote_id == Lote.id)
                  .where(SolicitacaoCorte.situacao != "CANCELADA"),
                  select(SolicitacaoCorte.op, Conteiner.codigo)
                  .join(LiberacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
                  .join(Lote, LiberacaoCorte.lote_id == Lote.id).where(LiberacaoCorte.estornada.is_(False)),
                  select(CorteItu.op, Conteiner.codigo).join(Lote, CorteItu.lote_id == Lote.id)):
            self.no_conteiner |= {(op, ct) for op, ct in db.execute(
                q.join(Conteiner, Lote.conteiner_id == Conteiner.id))}
        # cortes que só a pessoa resolve no sistema, onde registrar o corte já faz a baixa
        self.itu = set(db.scalars(select(CorteItu.op).where(CorteItu.consumo_misto.is_(False))))
        self.cops = {n: (ref, sit) for n, ref, sit in db.execute(select(Cop.numero, Cop.origem_ref, Cop.situacao))}
        no_db = validas | self.canceladas
        self.a_mao = {s.op for s in pl.solicitacoes if s.liberacoes and s.op not in no_db and (
            s.op in self.itu or self.cop_do_sistema(s))}
        self.cortes: dict[int, list[LiberacaoCorte]] = defaultdict(list)        # OP → cortes sem a baixa do saldo
        for op, lib in db.execute(select(SolicitacaoCorte.op, LiberacaoCorte)
                                  .join(LiberacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
                                  .where(LiberacaoCorte.estornada.is_(False)).order_by(LiberacaoCorte.id)):
            if lib.id in com_baixa:
                continue
            if self.soltas[(lib.lote_id, op)] >= float(lib.peso_real_kg) - TOL:
                self.soltas[(lib.lote_id, op)] -= float(lib.peso_real_kg)      # a baixa chegou antes do corte
                continue
            self.cortes[op].append(lib)

    def cop_do_sistema(self, s: SolP) -> bool:
        return any(lib.cop in self.cops and not self.cops[lib.cop][0] for lib in s.liberacoes)


def _perto(corte: date | None, baixa: date | None) -> bool:
    return corte is not None and baixa is not None and abs((corte - baixa).days) <= PERTO


def _sobras(pl: Plano, d: Diferenca, sis: _Sistema) -> dict[int, dict[int | None, float]]:
    """Lote → OP → kg que a planilha já baixou no sistema e que não estão mais nela: OP corrigida, célula dividida,
    baixa levada para outra linha ou apagada. A que já foi devolvida ao saldo por ajuste (T18, T27) não conta."""
    out: dict[int, dict[int | None, float]] = {}
    for lp in pl.lotes:
        lid = d.lote_db.get(id(lp))
        if lid is None or lp.estoque != "RJ_NO_RIO":
            continue
        kg_de: dict[int | None, float] = defaultdict(float)
        for m in lp.movimentos:
            if m.tipo == "SAIDA_CORTE_RJ":
                kg_de[m.op] -= m.kg
        entrou: dict[int | None, list[Movimento]] = defaultdict(list)
        for mov, atual in sis.da_planilha[lid]:
            op = (mov.origem_ref or {}).get("op_planilha") or mov.op
            entrou[atual if op not in kg_de and atual in kg_de else op].append(mov)
        out[lid] = {}
        ajustes = list(sis.devolvido[lid])
        for op, movs in entrou.items():
            sobra = round(-sum(float(m.kg) for m in movs) - kg_de.get(op, 0.0), 3)
            if sobra <= TOL:
                continue
            volta = next((a for a in ajustes if a[0] > max(m.id for m in movs)
                          and abs(a[1] - sobra) <= max(TOL, sobra * PARECIDO)), None)
            if volta is not None:
                ajustes.remove(volta)
                sis.acertado[lid] += sobra
                continue
            out[lid][op] = sobra
            sis.lancado[(lid, op)] = -sum(float(m.kg) for m in movs)
            sis.colunas[(lid, op)] = {_coluna(m.origem_ref) for m in movs} - {None}
            sis.dias[(lid, op)] = {m.data_referencia for m in movs} - {None}
    return out


def _coluna(origem: dict[str, Any] | None) -> str | None:
    """Coluna da célula da ESTOQUE 2026 de onde veio a baixa (a linha muda quando a planilha ganha ou perde linhas)."""
    return re.sub(r"\d+", "", str((origem or {}).get("celula") or "")) or None


def _mesma_baixa(kg_novas: dict[int, float], colunas: dict[int, set[str | None]], sobras: dict[int | None, float],
                 colunas_velhas: dict[int | None, set[str | None]],
                 lancado: dict[int | None, float]) -> dict[int, int | None]:
    """OP nova na planilha → OP com que a mesma baixa já está no sistema: a que está na mesma célula, a de peso parecido
    ou, na célula dividida, as que somam o peso (ou a que cobre o que falta dele: cada parte tem o próprio peso)."""
    out: dict[int, int | None] = {}
    for velha, kg in sobras.items():
        livres = [op for op in kg_novas if op not in out]
        grupo = next((g for n in range(2, len(livres[:12]) + 1) for g in combinations(livres[:12], n)
                      if abs(sum(kg_novas[op] for op in g) - kg) <= TOL), ())
        na_celula = next((op for op in livres if colunas[op] & colunas_velhas.get(velha, set())), None)
        margem = max(TOL, lancado[velha] * PARECIDO)
        uma = na_celula if na_celula is not None else min(livres, key=lambda op: abs(kg_novas[op] - kg), default=None)
        if na_celula in grupo or uma is None or (na_celula is None and abs(kg_novas[uma] - kg) > margem):
            out |= {op: velha for op in grupo}
            continue
        out[uma] = velha
        resto = kg - kg_novas[uma]
        outra = min((op for op in livres if op != uma), key=lambda op: abs(kg_novas[op] - resto), default=None)
        if resto > TOL and outra is not None and abs(kg_novas[outra] - resto) <= margem:
            out[outra] = velha
    return out


def _ja_no_ajuste(novas: list[Baixa], falta: float, ajuste: date | None) -> list[Baixa]:
    """`falta`: kg que o sistema já descontou do lote sem corte (ajuste T18 ou T27). As baixas até a data do ajuste, ou
    digitadas poucos dias depois dele, que somam esse peso já estão nele; se nenhuma combinação fecha, as que cabem nele
    também esperam a conferência."""
    if falta <= TOL or ajuste is None:
        return []
    cand = [b for b in novas if b.mov.data is None or b.mov.data <= ajuste + timedelta(days=ATRASO)][:12]
    for n in range(1, len(cand) + 1):
        for grupo in combinations(cand, n):
            if abs(-sum(b.mov.kg for b in grupo) - falta) <= TOL:
                return list(grupo)
    # a balança não fecha no quilo: a margem é a mesma do peso parecido
    return [b for b in cand if -b.mov.kg <= falta + max(TOL, -b.mov.kg * PARECIDO)]


def _baixas(pl: Plano, d: Diferenca, sis: _Sistema, lotes: dict[int, Lote]) -> None:
    """Baixa da ESTOQUE 2026 que não existe no sistema (mesmo lote + mesma OP). Movimento não se apaga: só entra a que
    não pode estar lá de outra forma."""
    todas = _sobras(pl, d, sis)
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
        mesma = _mesma_baixa(
            {op: kg for op, kg in kg_de.items() if op and corrigidas.get(op, no_lote.get(op, 0.0)) <= TOL},
            {op: {_coluna(m.origem) for m in movs} - {None} for op, movs in na_planilha.items()},
            todas[lid], {op: sis.colunas[(lid, op)] for op in todas[lid]},
            {op: sis.lancado[(lid, op)] for op in todas[lid]})
        livre, avisos, novas = float(lote.saldo_kg), len(d.conferir), []
        for op, movs in na_planilha.items():
            kg = kg_de[op]
            no_sistema = round(corrigidas.get(op, no_lote.get(op, 0.0)), 3)
            outras = {o for m in movs for o in m.ops} - {op}
            if (no_sistema > 0 and abs(kg - no_sistema) <= TOL) or (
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
            sem_registro = op not in sis.conhecidas and (op, lp.conteiner) not in sis.com_sa and not confirmada
            gemeo = [] if not sem_registro or len(movs) > 1 else [
                (o, x) for o, xs in sis.cortes.items() for x in xs
                if o not in na_planilha and x.lote_id == lid and abs(float(x.peso_real_kg) - kg) <= TOL
                and _perto(x.data_corte, movs[0].data)]
            lancar: list[Baixa] | None = None
            antes = len(d.conferir)
            if any(m.kg >= 0 for m in movs):
                d.aviso("BAIXA_NEGATIVA", f"{f'OP {op}' if op else 'Consumo sem OP'}, {rotulo}: peso com sinal de "
                        "menos na planilha; nada foi lançado.", **dados)
            elif op is None:
                d.aviso("CONSUMO_SEM_OP", f"{rotulo}: {kg:.1f} kg sem OP na planilha e {no_sistema:.1f} kg no "
                        "sistema.", **dados)
            elif no_sistema > TOL:
                d.aviso("PESO_DIFERENTE", f"OP {op}, {rotulo}: {kg:.1f} kg na planilha e {no_sistema:.1f} kg no "
                        "sistema.", **dados)
            elif outras and any(fora.get(o, 0.0) > TOL or o in sis.abertas for o in outras):
                d.aviso("VARIAS_OPS", f"{rotulo}: {kg:.1f} kg na planilha para as OPs "
                        f"{', '.join(map(str, sorted({op} | outras)))}; parte já está no sistema.", **dados)
            elif op in mesma:
                d.aviso("OP_DIFERENTE", f"{rotulo}: a baixa de {kg:.1f} kg está na OP {op} na planilha; no sistema ela "
                        f"já entrou {f'na OP {mesma[op]}' if mesma[op] else 'sem OP'}.", **dados)
            elif any(op in ops or any(abs(k - kg) <= TOL and movs[0].data in sis.dias[(outro, o)]
                                      for o, k in ops.items()) for outro, ops in todas.items() if outro != lid):
                d.aviso("BAIXA_EM_OUTRO_LOTE", f"OP {op}: a planilha agora baixa {kg:.1f} kg de {rotulo}; no sistema a "
                        "baixa entrou no lote em que estava antes.", **dados)
            elif nova and (nova not in na_planilha or abs(kg_de[nova] - no_lote.get(nova, 0.0)) > TOL) and (
                    no_lote.get(nova, 0.0) > TOL or nova in sis.abertas or op in d.op_no_sistema):
                d.aviso("OP_DIFERENTE", f"{rotulo}: a baixa de {kg:.1f} kg está na OP {op} na planilha; no sistema "
                        f"esse corte está na OP {nova}.", **dados)
            elif (lid, op) in sis.estornadas:
                d.aviso("CORTE_ESTORNADO", f"OP {op}, {rotulo}: {kg:.1f} kg na planilha, mas o corte foi estornado no "
                        "sistema.", **dados)
            elif op in sis.a_mao:
                pass                                  # o aviso sai no pedido: registrar o corte já faz a baixa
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
            elif op in sis.canceladas:
                d.aviso("PEDIDO_CANCELADO", f"OP {op}, {rotulo}: {kg:.1f} kg baixados na planilha, mas o pedido está "
                        "cancelado no sistema.", **dados)
            elif sis.por_op.get(op, set()) - {lid}:
                d.aviso("BAIXA_EM_OUTRO_LOTE", f"OP {op}: a planilha baixa {kg:.1f} kg de {rotulo}; no sistema a "
                        "baixa dessa OP está em outro lote.", **dados)
            elif op in sis.abertas:
                d.aviso("CORTE_ABERTO_NO_SISTEMA", f"OP {op}, {rotulo}: {kg:.1f} kg baixados na planilha, mas o corte "
                        "ainda não foi registrado no sistema.", **dados)
            elif kg > livre + 0.0005:
                d.aviso("SALDO_NAO_COMPORTA", f"OP {op}, {rotulo}: a planilha baixa {kg:.1f} kg e o lote tem "
                        f"{livre:.1f} kg no sistema.", **dados)
            elif (op, lp.conteiner) not in sis.no_conteiner and not confirmada and (
                    so_sistema or lid in sis.lotes_abertos):
                d.aviso("OP_SEM_CORTE", f"OP {op}, {rotulo}: {kg:.1f} kg na planilha e nenhum corte dessa OP no "
                        f"{lp.conteiner}; o lote tem corte aberto ou baixa de outra OP no sistema, pode ser a mesma "
                        "com a OP digitada errada.",
                        **dados)
            else:
                # corte da OP registrado em outro lote, sem a baixa
                libs = [x for x in sis.cortes[op] if _perto(x.data_corte, movs[0].data)]
                lib = (libs[0].id, libs[0].solicitacao_id) if len(libs) == 1 else (None, None)
                lancar = [Baixa(lid, lote.codigo, lp.conteiner, mat, m, *lib) for m in movs]
            if lancar is None:
                d.segurar(movs)
                if any(x["tipo"] in ("OP_DIFERENTE", "BAIXA_EM_OUTRO_LOTE") for x in d.conferir[antes:]):
                    d.ops_ja_baixadas.add(op)
            else:
                novas += lancar
                livre -= kg
        # peso de abertura (saldo + o que saiu para OP) nos dois lados: a diferença é ajuste ou peso inicial mudado
        falta = round(lp.saldo + sum(kg_de.values()) - float(lote.saldo_kg) - sum(no_lote.values())
                      + sis.acertado[lid], 3)
        # um ajuste a mais feito antes esconde parte do que a última contagem tirou
        a_mais = sum(kg for _, kg in sis.devolvido[lid]) - sis.acertado[lid]
        ajustado = round(max(falta, min(sis.tirado[lid], falta + a_mais)), 3)
        no_ajuste = _ja_no_ajuste(novas, ajustado, sis.ajuste.get(lid))
        d.segurar([b.mov for b in no_ajuste])
        for b in no_ajuste:
            d.aviso("BAIXA_JA_AJUSTADA", f"OP {b.mov.op}, {rotulo}: {-b.mov.kg:.1f} kg na planilha; o saldo do lote já "
                    f"foi ajustado no sistema em {ajustado:.1f} kg.", op=b.mov.op, lote=lote.codigo,
                    conteiner=lp.conteiner, kg_planilha=-b.mov.kg, kg_ajuste=ajustado)
        d.baixas += [b for b in novas if not any(b is x for x in no_ajuste)]
        for op, kg in todas[lid].items():
            if op not in na_planilha and op not in mesma.values():
                d.aviso("BAIXA_SAIU_DA_PLANILHA", f"{f'OP {op}' if op else 'Consumo sem OP'}, {rotulo}: {kg:.1f} kg "
                        "que a planilha baixou no sistema não estão mais nela.", op=op, lote=lote.codigo,
                        conteiner=lp.conteiner, kg_sistema=kg)
        if len(d.conferir) == avisos and abs(falta) > TOL:
            saldo = float(lote.saldo_kg) + sum(b.mov.kg for b in novas)
            d.aviso("SALDO_DIFERENTE", f"{rotulo}: o sistema tem {abs(falta):.1f} kg a "
                    f"{'menos' if falta > 0 else 'mais'} que a planilha.", lote=lote.codigo, conteiner=lp.conteiner,
                    kg=-falta,
                    kg_sistema=round(saldo, 3), kg_planilha=round(saldo + falta, 3))
    for lp in d.lotes:                                # contêiner novo que já chega com baixas na planilha
        rotulo = f"{lp.conteiner} {_descricao(pl, lp)}"
        livre = sum(m.kg for m in lp.movimentos if m.tipo != "SAIDA_CORTE_RJ")
        for m in (m for m in lp.movimentos if m.tipo == "SAIDA_CORTE_RJ"):
            dados = {"op": m.op, "conteiner": lp.conteiner, "kg_planilha": -m.kg}
            if m.kg >= 0:
                d.aviso("BAIXA_NEGATIVA", f"{f'OP {m.op}' if m.op else 'Consumo sem OP'}, {rotulo}: peso com sinal de "
                        "menos na planilha; o lote entra sem essa baixa.", **dados)
            elif m.op is None:
                d.aviso("CONSUMO_SEM_OP", f"{rotulo}: {-m.kg:.1f} kg sem OP na planilha; o lote entra sem essa "
                        "baixa.", **dados)
            elif m.op in sis.a_mao:
                pass                                  # o aviso sai no pedido
            elif m.op in sis.abertas:
                d.aviso("CORTE_ABERTO_NO_SISTEMA", f"OP {m.op}, {rotulo}: {-m.kg:.1f} kg baixados na planilha, mas o "
                        "corte ainda não foi registrado no sistema.", **dados)
            elif sis.por_op.get(m.op) or m.op in d.op_no_sistema:
                d.aviso("BAIXA_EM_OUTRO_LOTE", f"OP {m.op}: a planilha baixa {-m.kg:.1f} kg de {rotulo}; no sistema a "
                        "baixa dessa OP está em outro lote.", **dados)
                d.ops_ja_baixadas.add(m.op)
            elif id(lp) in sis.novos_abertos and (m.op, lp.conteiner) not in sis.no_conteiner:
                d.aviso("OP_SEM_CORTE", f"OP {m.op}, {rotulo}: {-m.kg:.1f} kg na planilha e nenhum corte dessa OP; o "
                        "lote tem corte a fazer de outra OP, pode ser a mesma com a OP digitada errada.", **dados)
            elif -m.kg > livre + 0.0005:
                d.aviso("SALDO_NAO_COMPORTA", f"OP {m.op}, {rotulo}: a planilha baixa {-m.kg:.1f} kg e o lote tem "
                        f"{livre:.1f} kg.", **dados)
            else:
                livre += m.kg
                continue
            d.segurar([m])


def _espera(s: SolP) -> str | None:
    """O que falta para o corte entrar: o peso real, ou a liberação no COP (sem ela, o corte cairia nos "cortes prontos"
    e sairia num segundo COP, com outro SA)."""
    if s.situacao == "CANCELADA":
        return None
    if any(lib.previsto for lib in s.liberacoes):
        return "PESO"
    if s.situacao not in ("CORTADA", "EM_TRANSITO", "CONCLUIDA"):
        return None
    if not s.liberacoes:
        return "PESO"
    return None if all(lib.cop and lib.situacao_item for lib in s.liberacoes) else "COP"


def _solicitacoes(db: Session, pl: Plano, d: Diferenca, sis: _Sistema) -> None:
    """Linha do Controle de Corte cuja OP não tem nenhuma solicitação no sistema."""
    no_db: dict[int, list[str]] = defaultdict(list)
    do_lote: dict[int, list[tuple[str, int]]] = defaultdict(list)     # pedidos que vieram da planilha
    for op, sit, lid, ref in db.execute(select(SolicitacaoCorte.op, SolicitacaoCorte.situacao,
                                               SolicitacaoCorte.lote_id, SolicitacaoCorte.origem_ref)):
        no_db[op].append(sit)
        if ref:
            do_lote[op].append((sit, lid))
    com_cop = set(db.scalars(select(SolicitacaoCorte.op)
                             .join(LiberacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
                             .join(CopItem, CopItem.liberacao_id == LiberacaoCorte.id)))
    linhas: dict[int, list[SolP]] = defaultdict(list)
    for s in pl.solicitacoes:
        linhas[s.op].append(s)
    cops = sis.cops
    lotes_novos = {id(lp) for lp in d.lotes}
    baixado = {id(m.liberacao) for lp in pl.lotes for m in lp.movimentos if m.liberacao is not None}
    ops_baixadas = {op for op, ls in sis.por_op.items() if ls} | {b.op for b in d.baixas} | d.ops_ja_baixadas
    # a OP com uma linha esperando o peso ou o COP espera inteira: a que entra depois seria de uma OP que já existe
    espera = {id(s): falta for s in pl.solicitacoes if (falta := _espera(s))}
    d.ops_esperando |= {s.op for s in pl.solicitacoes if id(s) in espera and (
        s.op not in no_db or s.op in d.ops_refeitas)}
    for s in pl.solicitacoes:
        ct, mat = s.lote.conteiner, _descricao(pl, s.lote)
        dados = {"op": s.op, "conteiner": ct}
        nova = id(s) in d.linhas_novas
        if s.op in no_db and not (nova and s.op in d.ops_refeitas):
            if nova:
                refeito = s.op in d.ops_canceladas and sum(x != "CANCELADA" for x in no_db[s.op]) == 1
                d.aviso("LINHA_NOVA_DA_OP", f"OP {s.op}: a linha {(s.origem or {}).get('linha')} do Controle de Corte "
                        f"({ct} {mat}, {s.quantidade} peças) é um pedido a mais de uma OP que já está no sistema, e "
                        "não entrou. " + ("Entra sozinho quando o pedido antigo for cancelado no sistema." if refeito
                                          else "Se for mesmo outro corte, pedir no sistema."),
                        linha=(s.origem or {}).get("linha"), **dados)
            cortada = s.situacao in ("CORTADA", "EM_TRANSITO", "CONCLUIDA")
            if cortada and all(x in ("RASCUNHO", "ENVIADA") for x in no_db[s.op]):
                d.aviso("CORTE_ABERTO_NO_SISTEMA", f"OP {s.op} ({ct} {mat}): cortada na planilha e ainda aberta no "
                        "sistema.", **dados)
            if s is not linhas[s.op][0]:
                continue                              # um aviso por OP
            abertas = [lid for sit, lid in do_lote[s.op] if sit in ABERTAS]
            if s.op in d.ops_canceladas or (
                    any(x in ABERTAS for x in no_db[s.op]) and all(x.situacao == "CANCELADA" for x in linhas[s.op])):
                d.aviso("CANCELADO_NA_PLANILHA", f"OP {s.op} ({ct} {mat}): cancelada no Controle de Corte e ainda "
                        "aberta no sistema, na lista do RJ.", **dados)
            elif len(linhas[s.op]) == len(do_lote[s.op]) == len(abertas) == 1 and (
                    d.lote_db.get(id(s.lote), abertas[0]) != abertas[0]):
                d.aviso("PEDIDO_MUDOU_DE_LOTE", f"OP {s.op}: no Controle de Corte agora é {ct} {mat}; no sistema o "
                        "pedido está em outro lote.", **dados)
            elif cortada and s.op not in com_cop and do_lote[s.op] and all(
                    sit in (*FORA_DE_COP, "EM_TRANSITO") for sit, _ in do_lote[s.op]) and any(
                    lib.cop and lib.situacao_item for lib in s.liberacoes):
                d.aviso("COP_SO_NA_PLANILHA", f"OP {s.op} ({ct} {mat}): na planilha está no COP "
                        f"{next(lib.cop for lib in s.liberacoes if lib.cop)}; no sistema o corte está sem COP.",
                        **dados)
            continue
        if ct in d.aguardando:
            continue                                  # entra junto com o contêiner
        if s.op in d.op_no_sistema:
            d.aviso("OP_TROCADA", f"OP {s.op} ({ct} {mat}): o mesmo pedido está no sistema com a OP "
                    f"{d.op_no_sistema[s.op]}.", **dados)
        elif s.op in sis.itu:
            d.aviso("OP_CORTADA_EM_ITU", f"OP {s.op} ({ct} {mat}): no Controle de Corte do RJ, mas no sistema foi "
                    "cortada em Itu.", **dados)
        elif sis.cop_do_sistema(s):
            d.aviso("COP_DO_SISTEMA", f"OP {s.op} ({ct} {mat}): está no COP {s.liberacoes[0].cop}, que foi feito no "
                    "sistema sem essa OP. Pedir e registrar o corte no sistema (a baixa sai junto).", **dados)
        elif s.liberacoes and s.op in d.ops_seguradas:
            continue                                  # a baixa dela já está na lista: o corte entra junto com a baixa
        elif espera.get(id(s)) == "PESO":
            d.aviso("CORTE_SEM_PESO", f"OP {s.op} ({ct} {mat}): cortada no Controle de Corte, ainda sem o peso. Entra "
                    + ("quando o PESO2 de cada linha da OP for preenchido." if len(linhas[s.op]) > 1
                       else "quando o peso aparecer."), **dados)
        elif espera.get(id(s)) == "COP":
            d.aviso("CORTE_SEM_COP", f"OP {s.op} ({ct} {mat}): cortada no Controle de Corte, ainda sem a liberação no "
                    "COP. Entra quando for liberada.", **dados)
        elif s.op in d.ops_esperando:
            continue                                  # o aviso sai na outra linha da OP
        elif any(id(lp) not in lotes_novos and id(lp) not in d.lote_db
                 for lp in [s.lote, *(lib.lote for lib in s.liberacoes)]):
            d.aviso("SOLICITACAO_SEM_LOTE", f"OP {s.op} ({ct} {mat}): sem lote correspondente no sistema.", **dados)
        elif any(lib.cop in cops and cops[lib.cop][1] == "RECEBIDO" and lib.situacao_item == "EM_TRANSITO"
                 for lib in s.liberacoes):
            d.aviso("COP_JA_RECEBIDO", f"OP {s.op} ({ct} {mat}): ainda em trânsito na planilha, mas o COP "
                    f"{s.liberacoes[0].cop} já está recebido no sistema.", **dados)
        elif not s.liberacoes and s.situacao in ABERTAS and s.op in ops_baixadas:
            d.aviso("PEDIDO_JA_BAIXADO", f"OP {s.op} ({ct} {mat}): aberta no Controle de Corte, mas a baixa dela já "
                    "está no sistema.", **dados)
        else:
            d.solicitacoes.append(s)
            if any(id(lib) not in baixado for lib in s.liberacoes):
                d.aviso("CORTE_SEM_BAIXA", f"OP {s.op} ({ct} {mat}): cortada no Controle de Corte, mas sem a baixa na "
                        "ESTOQUE 2026. O saldo do lote não muda.", **dados)


def _linhas_sem_pedido(db: Session, pl: Plano, d: Diferenca, sis: _Sistema) -> None:
    """Linha recente do Controle de Corte que não casa com nenhum lote ou não tem OP: não vira pedido, e alguém precisa
    acertar a planilha."""
    situacoes: dict[int, set[str]] = defaultdict(set)
    for op, sit in db.execute(select(SolicitacaoCorte.op, SolicitacaoCorte.situacao)):
        situacoes[op].add(sit)
    ops_plano = {s.op for s in pl.solicitacoes}
    baixadas = {op for op, ls in sis.por_op.items() if ls} | {b.op for b in d.baixas}
    for tipo, c in pl.linhas_sem_pedido:
        cancelada = "CANCELAD" in (c.observacao or "").upper()
        dados = {"op": c.op, "conteiner": c.conteiner, "linha": c.linha}
        if c.op in ops_plano:
            continue
        if c.op in situacoes:
            if cancelada and situacoes[c.op] & set(ABERTAS):
                d.aviso("CANCELADO_NA_PLANILHA", f"OP {c.op} ({c.conteiner} {c.mp}): cancelada no Controle de Corte e "
                        "ainda aberta no sistema, na lista do RJ.", **dados)
            continue
        if cancelada or c.data is None or pl.hoje is None or (pl.hoje - c.data).days > LINHA_NOVA:
            continue
        if tipo == "LINHA_SEM_OP":
            d.aviso(tipo, f"Controle de Corte, linha {c.linha} ({c.conteiner} {c.mp}): sem uma OP válida "
                    f"(\"{c.op_texto}\"). O pedido não entrou.", **dados)
        else:
            d.aviso(tipo, f"OP {c.op}: a linha {c.linha} do Controle de Corte diz {c.conteiner} {c.mp}, que não existe "
                    "na ESTOQUE 2026. O pedido não entrou; acertar na planilha." + (
                        " A baixa já está no sistema: não registrar o corte de novo." if c.op in baixadas else ""),
                    **dados)


def _sas(db: Session, pl: Plano, d: Diferenca, sis: _Sistema) -> None:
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
    do_sistema = sis.itu | {s.op for s in d.solicitacoes if not s.liberacoes}
    # corte da planilha ainda fora de COP: o SA sai quando o COP fechar no sistema
    sem_cop = {s.op for s in d.solicitacoes if s.situacao in FORA_DE_COP and s.liberacoes} | set(db.scalars(
        select(SolicitacaoCorte.op).join(LiberacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
        .outerjoin(CopItem, CopItem.liberacao_id == LiberacaoCorte.id).outerjoin(Cop, CopItem.cop_id == Cop.id)
        .where(or_(CopItem.id.is_(None), Cop.situacao == "ABERTO"), LiberacaoCorte.estornada.is_(False),
               SolicitacaoCorte.situacao.in_(FORA_DE_COP))))
    com_baixa = {op for op, ls in sis.por_op.items() if ls} | {b.op for b in d.baixas}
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

    def mesmo(sa: CadastroSa, x: LinhaSa) -> bool:
        return (sa.sa_codigo, sa.quantidade) == (x.sa_codigo, x.qtde) and (
            abs(float(sa.peso_kg or 0) - (x.peso or 0)) <= TOL)

    # SA que entrou numa OP e não está mais nela na planilha: em outra OP, é a mesma linha com a OP corrigida
    sairam: list[tuple[int, CadastroSa]] = []
    for op, sas in no_db.items():
        restam = [sp.linha for sp in na_planilha.get(op, [])]
        for sa in (sa for sa in sas if sa.origem == "CARGA" and sa.sa_codigo):
            i = next((i for i, x in enumerate(restam) if mesmo(sa, x)), None)
            if i is None:
                sairam.append((op, sa))
            else:
                del restam[i]
    pecas: dict[int, int] = defaultdict(int)          # OP → peças cortadas, no sistema e nesta rodada
    for op, n in [*db.execute(select(SolicitacaoCorte.op, LiberacaoCorte.pecas)
                              .join(LiberacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id)
                              .where(LiberacaoCorte.estornada.is_(False), SolicitacaoCorte.situacao != "CANCELADA")),
                  *((s.op, lib.pecas) for s in d.solicitacoes for lib in s.liberacoes)]:
        pecas[op] += n or 0

    def lancar(op: int, novas: list[SaP]) -> None:
        qtdes = [sa.quantidade or 0 for sa in no_db[op]] + [sp.linha.qtde or 0 for sp in novas]
        if len(qtdes) > 1 and sum(qtdes) > pecas[op]:
            d.aviso("SA_A_MAIS_NA_PLANILHA", f"OP {op}: {len(qtdes)} SAs com código na planilha, com {sum(qtdes)} "
                    f"peças, e só {pecas[op]} cortadas no sistema.", op=op)
            return
        for sp in novas:
            de = next((o for o, sa in sairam if o != op and mesmo(sa, sp.linha)), None)
            if de is None:
                d.sas.append(sp)
            else:
                d.aviso("SA_MUDOU_DE_OP", f"OP {op}: o SA {sp.linha.sa_codigo} da planilha já está no sistema na OP "
                        f"{de}.", op=op, sa=sp.linha.sa_codigo)

    for op, linhas in na_planilha.items():
        com_codigo = [sp for sp in linhas if sp.linha.sa_codigo]
        if op in d.ops_seguradas | d.ops_esperando or op in d.op_no_sistema or any(
                sp.linha.origem_ct in d.aguardando for sp in linhas):
            continue                                  # entra junto com a baixa ou com o contêiner
        if no_db[op]:
            faltam = len(com_codigo) - len(no_db[op])
            codigos = {sp.linha.sa_codigo for sp in com_codigo}
            if faltam == 0 and all(sa.origem == "CARGA" for sa in no_db[op]) and (
                    codigos != {sa.sa_codigo for sa in no_db[op]}):
                d.aviso("SA_CODIGO_DIFERENTE", f"OP {op}: SA {', '.join(map(str, sorted(codigos)))} na planilha e "
                        f"{', '.join(sorted(str(sa.sa_codigo or 'sem código') for sa in no_db[op]))} no sistema.",
                        op=op)
            if faltam <= 0:
                continue
            # SA que ganhou o código (ou a linha) depois dos outros da mesma OP
            resto = list(no_db[op])
            novas = []
            for sp in com_codigo:
                igual = next((sa for sa in resto if mesmo(sa, sp.linha)), None)
                if igual is None:
                    novas.append(sp)
                else:
                    resto.remove(igual)
            if resto or len(novas) != faltam or op in do_sistema | sem_cop or op not in da_planilha:
                d.aviso("SA_A_MAIS_NA_PLANILHA", f"OP {op}: {len(com_codigo)} SAs com código na planilha e "
                        f"{len(no_db[op])} no sistema.", op=op)
            else:
                lancar(op, novas)
            continue
        if not com_codigo:
            continue                                  # ainda sem código na planilha
        x = com_codigo[0].linha
        if any(sp.linha.sa_codigo in codigos_sem_op for sp in com_codigo):
            d.aviso("SA_SEM_OP", f"OP {op}: o SA {x.sa_codigo} já está no sistema, sem OP.", op=op, sa=x.sa_codigo)
        elif op in do_sistema | sem_cop:
            d.aviso("SA_A_FAZER_NO_SISTEMA", f"OP {op}: a planilha já tem o SA {x.sa_codigo}; no "
                    "sistema ele sai quando o corte e o COP forem fechados.", op=op)
        elif op not in da_planilha:
            d.aviso("SA_SEM_CORTE", f"OP {op}: SA {x.sa_codigo} na planilha ({x.origem_ct or 'sem contêiner'} "
                    f"{x.material or ''} {x.dimensao or ''}, {sum(s.linha.peso or 0 for s in linhas):.1f} kg), sem "
                    "nenhum corte no sistema: " + ("a baixa do lote já entrou, falta só o pedido."
                                                   if op in com_baixa else "o saldo não foi baixado."),
                    op=op, conteiner=x.origem_ct,
                    kg=round(sum(s.linha.peso or 0 for s in linhas), 3))
        else:
            lancar(op, com_codigo)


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
    for s in pl.solicitacoes:
        if s.situacao == "CANCELADA":                 # o peso previsto de uma linha cancelada não é um corte
            s.liberacoes = [lib for lib in s.liberacoes if not lib.previsto]
    _lotes(db, pl, d, {c.strip().upper() for c in liberados or ()})
    _ops_trocadas(db, pl, d)
    sis = _Sistema(db, pl, d)
    _baixas(pl, d, sis, {l.id: l for l in db.scalars(select(Lote).where(Lote.id.in_(set(d.lote_db.values()))))})
    _solicitacoes(db, pl, d, sis)
    _linhas_sem_pedido(db, pl, d, sis)
    _sas(db, pl, d, sis)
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
    # cortes cujo item do COP já tem SA: cada item recebe um só
    usados: set[int] = set(db.scalars(select(CopItem.liberacao_id)
                                      .join(CadastroSa, CadastroSa.cop_item_id == CopItem.id)))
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

        def igual(corte: LiberacaoCorte, linha: LinhaSa) -> bool:
            return corte.pecas == linha.qtde and abs(float(corte.peso_real_kg) - (linha.peso or 0)) <= TOL

        if len(do_ct) > 1 or any(y is not sp and y.linha.op == x.op and y.linha.origem_ct == x.origem_ct and
                                 igual(do_ct[0][0], y.linha) for y in pl.sas if do_ct):
            livres = [(l, i) for l, i in livres if igual(l, x)]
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
                "peso_inicial": lp.peso_inicial, "custo_kg": lp.custo_kg, "linha": (lp.origem or {}).get("linha")}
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
