"""T19 Relatórios (F1.1, primeira parte, 2026-12-15). Somente leitura.

Regras comuns (spec T19):
- **Data de cada movimento = data do fato**: `data_referencia` (data do corte, da entrada, do movimento importado na
  carga) ou, sem ela, a data do registro no horário de Brasília (mesma regra do fechamento mensal, T19 item 10).
- **Categoria** do movimento (colunas do fechamento): o `ESTORNO` cai na categoria do movimento que ele desfaz, com o
  sinal contrário. `SAIDA_CORTE_RJ` de solicitação "trazer inteira" é transferência (a barra continua estoque, agora
  RJ em Itu); a de peça cortada é consumo.
- **Consumo** = corte no RJ (peça cortada) + consumo em OP em Itu, líquidos de estorno. Perda e sucata ficam à parte.
- Filtros de lote: estoque, liga (por "contém", como na T04) e contêiner. A visibilidade [P10] (Operação RJ só vê o
  RJ no Rio) é aplicada pela rota, que trava o filtro de estoque.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.models import (Conteiner, Cop, CopItem, CorteItu, DivergenciaRecebimento, ItemMP, LiberacaoCorte, Liga, Lote,
                        Movimento, OrdemProducao, SolicitacaoCorte, Usuario)

from . import estoque as svc_estoque
from .base import ErroNegocio, parametro

FUSO = ZoneInfo("America/Sao_Paulo")
ESTOQUES = tuple(svc_estoque.BALDE.values())            # ESTOQUE_MEGA, RJ_NO_RIO, RJ_EM_ITU
EPS = 0.0005

CATEGORIAS: dict[str, str] = {
    "ABERTURA": "Abertura e acertos da carga",
    "ENTRADA": "Entradas (NF e Mega)",
    "CORTE_RJ": "Corte no RJ (peça cortada)",
    "TRANSFERENCIA": "Peça inteira do RJ para Itu",
    "CONSUMO_OP": "Consumo em OP em Itu",
    "PERDA": "Perda de corte e sucata",
    "SOBRA_RETO": "Sobra e RETO",
    "AJUSTE": "Ajustes e origem atribuída",
}
CONSUMO = ("CORTE_RJ", "CONSUMO_OP")
AGRUPAMENTOS = ("liga_bitola", "liga", "cliente", "op", "conteiner")
FAIXAS_GIRO = ((30, "Até 30 dias"), (90, "31 a 90 dias"), (180, "91 a 180 dias"), (365, "181 a 365 dias"),
               (None, "Mais de 365 dias"))
TIPOS_EXCECAO = {"TOLERANCIA": "Tolerância justificada", "AJUSTE": "Ajuste de inventário", "ESTORNO": "Estorno"}


# ---------------- período e filtros ----------------

def hoje_br() -> date:
    return datetime.now(FUSO).date()


def periodo(de: date | None, ate: date | None) -> tuple[date, date]:
    """Padrão: do dia 1 do mês até hoje (Brasília)."""
    h = hoje_br()
    de = de or h.replace(day=1)
    ate = ate or h
    if de > ate:
        raise ErroNegocio("A data inicial do período é depois da data final.")
    return de, ate


def _limites_utc(de: date, ate: date) -> tuple[datetime, datetime]:
    ini = datetime.combine(de, time.min, FUSO).astimezone(timezone.utc)
    fim = datetime.combine(ate + timedelta(days=1), time.min, FUSO).astimezone(timezone.utc)
    return ini, fim


def _no_periodo(de: date, ate: date):
    ini, fim = _limites_utc(de, ate)
    return or_(and_(Movimento.data_referencia.is_not(None), Movimento.data_referencia >= de,
                    Movimento.data_referencia <= ate),
               and_(Movimento.data_referencia.is_(None), Movimento.criado_em >= ini, Movimento.criado_em < fim))


def _antes(d: date):
    ini, _ = _limites_utc(d, d)
    return or_(and_(Movimento.data_referencia.is_not(None), Movimento.data_referencia < d),
               and_(Movimento.data_referencia.is_(None), Movimento.criado_em < ini))


def _utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt


def data_fato(m: Movimento) -> date:
    return m.data_referencia or _utc(m.criado_em).astimezone(FUSO).date()


def _filtro_lote(q, f: dict[str, Any]):
    if f.get("estoque"):
        pf, lf = svc_estoque.BALDE_INV[f["estoque"]]
        q = q.where(Lote.planta_fiscal == pf, Lote.local_fisico == lf)
    if (f.get("liga") or "").strip():
        q = q.where(svc_estoque.filtro_liga(Liga.codigo, f["liga"]))
    if (f.get("conteiner") or "").strip():
        q = q.where(Conteiner.codigo == f["conteiner"].strip().upper())
    return q


def _juntar_lote(q, coluna_lote):
    return (q.join(Lote, coluna_lote == Lote.id).join(ItemMP, Lote.item_mp_id == ItemMP.id)
            .join(Liga, ItemMP.liga_id == Liga.id).outerjoin(Conteiner, Lote.conteiner_id == Conteiner.id))


def _pct(parte: float, todo: float) -> float | None:
    return round(parte / todo * 100, 2) if abs(todo) > EPS else None


def _r(v: float) -> float:
    return round(v + 0.0, 3)


# ---------------- movimentos do período ----------------

def categoria(tipo: str, trazer_inteira: bool = False, da_carga: bool = False) -> str:
    # o ajuste que a carga faz para bater o saldo das planilhas é abertura, não ajuste de inventário de verdade
    if tipo == "SALDO_INICIAL" or (da_carga and tipo == "AJUSTE_INVENTARIO"):
        return "ABERTURA"
    if tipo == "ENTRADA":
        return "ENTRADA"
    if tipo == "SAIDA_CORTE_RJ":
        return "TRANSFERENCIA" if trazer_inteira else "CORTE_RJ"
    if tipo in ("ENVIO_ITU", "RECEBIMENTO_ITU"):
        return "TRANSFERENCIA"
    if tipo == "CONSUMO_OP":
        return "CONSUMO_OP"
    if tipo in ("PERDA_CORTE", "SUCATA"):
        return "PERDA"
    if tipo in ("GERA_SOBRA", "GERA_RETO"):
        return "SOBRA_RETO"
    return "AJUSTE"


def linhas_movimento(db: Session, f: dict[str, Any], de: date, ate: date, *, cond=None) -> list[dict[str, Any]]:
    """Movimentos do período (data do fato) dos lotes do filtro, já com a categoria. `cond` troca o filtro de data."""
    q = _juntar_lote(select(Movimento, Lote, ItemMP, Liga.codigo, Conteiner.codigo, Usuario.nome)
                     .select_from(Movimento), Movimento.lote_id)
    q = _filtro_lote(q.outerjoin(Usuario, Movimento.usuario_id == Usuario.id), f)
    q = q.where(_no_periodo(de, ate) if cond is None else cond)
    linhas = db.execute(q).all()
    orig_ids = {m.estorno_de_id for m, *_ in linhas if m.estorno_de_id}
    originais = {i: (t, p, o is not None) for i, t, p, o in db.execute(
        select(Movimento.id, Movimento.tipo, Movimento.pecas, Movimento.origem_ref)
        .where(Movimento.id.in_(orig_ids)))} if orig_ids else {}
    inteiras = set(db.scalars(select(SolicitacaoCorte.id).where(SolicitacaoCorte.modo == "TRAZER_INTEIRA")))
    out = []
    for m, lote, item, liga, conteiner, usuario in linhas:
        tipo_base, pecas, carga_base = m.tipo, m.pecas, m.origem_ref is not None
        if m.tipo == "ESTORNO" and m.estorno_de_id in originais:
            tipo_base, pecas_orig, carga_base = originais[m.estorno_de_id]
            pecas = -pecas_orig if pecas_orig else None
        out.append({
            "id": m.id, "data": data_fato(m).isoformat(), "registrado_em": _utc(m.criado_em).isoformat(),
            "tipo": m.tipo, "tipo_descricao": svc_estoque.TIPO_MOV_DESCRICAO.get(m.tipo, m.tipo),
            "categoria": categoria(tipo_base, m.solicitacao_id in inteiras, carga_base), "kg": _r(m.kg), "pecas": pecas,
            "op": m.op, "cop": m.cop_numero, "sa": m.sa_codigo, "documento": m.documento,
            "justificativa": m.justificativa, "confirmacoes": m.confirmacoes or None, "usuario": usuario,
            "lote_id": lote.id, "lote": lote.codigo, "lote_tipo": lote.tipo,
            "estoque": svc_estoque.BALDE.get((lote.planta_fiscal, lote.local_fisico)), "liga": liga,
            "bitola": svc_estoque.bitola(item), "descricao": item.descricao, "conteiner": conteiner,
            "solicitacao_id": m.solicitacao_id, "corte_itu_id": m.corte_itu_id, "estorno_de": m.estorno_de_id,
            "da_carga": m.origem_ref is not None,
        })
    out.sort(key=lambda x: (x["data"], x["id"]))
    return out


def _saldos(db: Session, f: dict[str, Any], cond) -> dict[str, Any]:
    q = _juntar_lote(select(Lote.planta_fiscal, Lote.local_fisico, func.coalesce(func.sum(Movimento.kg), 0))
                     .select_from(Movimento), Movimento.lote_id)
    q = _filtro_lote(q, f).where(cond).group_by(Lote.planta_fiscal, Lote.local_fisico)
    por = {e: 0.0 for e in ESTOQUES}
    for pf, lf, kg in db.execute(q):
        e = svc_estoque.BALDE.get((pf, lf))
        if e:
            por[e] = _r(por[e] + float(kg))
    return {"total_kg": _r(sum(por.values())), "por_estoque": por}


def movimentacoes(db: Session, f: dict[str, Any], de: date, ate: date, *, categoria_: str | None = None,
                  op: int | None = None, pagina: int = 1, por_pagina: int = 100,
                  linhas: list[dict] | None = None) -> dict[str, Any]:
    """Resumo por categoria (com o saldo inicial e final do período, por estoque) e a lista de movimentos.
    O resumo usa só os filtros de lote; `categoria_` e `op` filtram só a lista."""
    linhas = linhas_movimento(db, f, de, ate) if linhas is None else linhas
    inicial = _saldos(db, f, _antes(de))
    final = _saldos(db, f, _antes(ate + timedelta(days=1)))
    cats = {c: {"categoria": c, "nome": n, "movimentos": 0, "entrada_kg": 0.0, "saida_kg": 0.0, "liquido_kg": 0.0,
                "por_estoque": {e: 0.0 for e in ESTOQUES}} for c, n in CATEGORIAS.items()}
    for x in linhas:
        c = cats[x["categoria"]]
        c["movimentos"] += 1
        if x["kg"] > 0:
            c["entrada_kg"] = _r(c["entrada_kg"] + x["kg"])
        else:
            c["saida_kg"] = _r(c["saida_kg"] - x["kg"])
        c["liquido_kg"] = _r(c["liquido_kg"] + x["kg"])
        if x["estoque"]:
            c["por_estoque"][x["estoque"]] = _r(c["por_estoque"][x["estoque"]] + x["kg"])
    liquido = _r(sum(c["liquido_kg"] for c in cats.values()))
    lista = [x for x in linhas if (not categoria_ or x["categoria"] == categoria_) and (op is None or x["op"] == op)]
    lista.reverse()                                     # mais recente primeiro
    ini = (pagina - 1) * por_pagina
    return {
        "de": de.isoformat(), "ate": ate.isoformat(), "saldo_inicial": inicial, "saldo_final": final,
        "entradas_kg": _r(sum(c["entrada_kg"] for c in cats.values())),
        "saidas_kg": _r(sum(c["saida_kg"] for c in cats.values())), "liquido_kg": liquido,
        # saldo inicial + movimentos do período − saldo final: tem de dar 0 (a mesma conta do fechamento)
        "conferencia_kg": _r(inicial["total_kg"] + liquido - final["total_kg"]),
        "categorias": list(cats.values()), "total": len(lista), "pagina": pagina, "por_pagina": por_pagina,
        "itens": lista[ini:ini + por_pagina],
    }


# ---------------- consumo (mais usados) ----------------

def _clientes(db: Session) -> dict[int, str]:
    """OP → cliente: o da OP lida do Mega; sem ela, o gravado na solicitação ou no corte em Itu."""
    mapa: dict[int, str] = {}
    for modelo in (CorteItu, SolicitacaoCorte):
        for op, cli in db.execute(select(modelo.op, modelo.cliente).where(modelo.cliente.is_not(None))):
            mapa[op] = cli
    for op, cli in db.execute(select(OrdemProducao.numero, OrdemProducao.cliente)
                              .where(OrdemProducao.cliente.is_not(None))):
        mapa[op] = cli
    return mapa


def consumo(db: Session, f: dict[str, Any], de: date, ate: date, agrupar: str = "liga_bitola", *,
            linhas: list[dict] | None = None) -> dict[str, Any]:
    """Ranking do que mais saiu para produção no período, com %, % acumulado e curva ABC (A até 80 %, B até 95 %)."""
    if agrupar not in AGRUPAMENTOS:
        raise ErroNegocio("Agrupamento inválido.")
    linhas = linhas_movimento(db, f, de, ate) if linhas is None else linhas
    clientes = _clientes(db) if agrupar == "cliente" else {}

    def chave(x: dict) -> tuple[str, str]:
        if agrupar == "liga_bitola":
            return f"{x['liga']} {x['bitola']}", f"{x['liga']} {x['bitola']}"
        if agrupar == "liga":
            return x["liga"], x["liga"]
        if agrupar == "conteiner":
            return x["conteiner"] or "-", x["conteiner"] or "Sem contêiner"
        if agrupar == "op":
            return str(x["op"] or "-"), (f"OP {x['op']}" if x["op"] else "Sem OP")
        cli = clientes.get(x["op"]) if x["op"] else None
        return cli or "-", cli or "Cliente não identificado"

    grupos: dict[str, dict] = {}
    por_mes: dict[str, float] = defaultdict(float)
    total = 0.0
    for x in linhas:
        if x["categoria"] not in CONSUMO and x["categoria"] != "PERDA":
            continue
        k, nome = chave(x)
        g = grupos.setdefault(k, {"chave": k, "nome": nome, "consumo_kg": 0.0, "perda_kg": 0.0, "pecas": 0,
                                  "cortes": 0, "ops": defaultdict(float), "corte_rj_kg": 0.0, "consumo_op_kg": 0.0})
        if x["categoria"] == "PERDA":
            g["perda_kg"] = _r(g["perda_kg"] - x["kg"])
            continue
        g["consumo_kg"] = _r(g["consumo_kg"] - x["kg"])
        campo = "corte_rj_kg" if x["categoria"] == "CORTE_RJ" else "consumo_op_kg"
        g[campo] = _r(g[campo] - x["kg"])
        g["pecas"] += x["pecas"] or 0
        g["cortes"] += -1 if x["tipo"] == "ESTORNO" else 1
        if x["op"]:
            g["ops"][x["op"]] -= x["kg"]                 # OP só conta se sobrar consumo depois dos estornos
        por_mes[x["data"][:7]] = _r(por_mes[x["data"][:7]] - x["kg"])
        total = _r(total - x["kg"])
    itens = [g for g in grupos.values() if abs(g["consumo_kg"]) > EPS or abs(g["perda_kg"]) > EPS]
    itens.sort(key=lambda g: (-g["consumo_kg"], g["nome"]))
    acum = 0.0
    for g in itens:
        g["ops"] = sum(1 for v in g["ops"].values() if v > EPS)
        g["pct"] = _pct(g["consumo_kg"], total)
        acum += g["consumo_kg"]
        g["pct_acumulado"] = _pct(acum, total)
        antes = (acum - g["consumo_kg"]) / total * 100 if total > EPS else 100
        g["classe"] = "A" if antes < 80 else ("B" if antes < 95 else "C")
        g["perda_pct"] = _pct(g["perda_kg"], g["consumo_kg"] + g["perda_kg"])
    return {"de": de.isoformat(), "ate": ate.isoformat(), "agrupar": agrupar, "total_kg": total,
            "perda_kg": _r(sum(g["perda_kg"] for g in itens)), "pecas": sum(g["pecas"] for g in itens),
            "por_mes": [{"mes": m, "consumo_kg": v} for m, v in sorted(por_mes.items())], "itens": itens}


# ---------------- perdas, aproveitamento e real × previsto ----------------

def _cortes_itu_estornados(db: Session) -> set[int]:
    orig = aliased(Movimento)
    return set(db.scalars(select(orig.corte_itu_id).select_from(Movimento)
                          .join(orig, Movimento.estorno_de_id == orig.id)
                          .where(Movimento.tipo == "ESTORNO", orig.tipo == "CONSUMO_OP",
                                 orig.corte_itu_id.is_not(None))))


def perdas(db: Session, f: dict[str, Any], de: date, ate: date) -> dict[str, Any]:
    """Cortes em Itu (material usado → consumo, sobra e perda, por liga) e peso real × previsto dos cortes do RJ e
    de Itu (diferença em %, quantos passaram da tolerância). Corte estornado não entra."""
    max_perda = parametro(db, "PERDA_CORTE_MAX_PCT")
    tol, tol_rj = parametro(db, "TOLERANCIA_EXCESSO_PCT"), parametro(db, "TOLERANCIA_EXCESSO_RJ_INTEIRO_PCT")
    tol_falta = parametro(db, "TOLERANCIA_FALTA_PCT")
    estornados = _cortes_itu_estornados(db)
    q = _juntar_lote(select(CorteItu, Lote, ItemMP, Liga.codigo).select_from(CorteItu), CorteItu.lote_id)
    q = _filtro_lote(q, f).where(CorteItu.data_corte >= de, CorteItu.data_corte <= ate)
    cortes_itu = [r for r in db.execute(q).all() if r[0].id not in estornados]

    def zerado(nome: str) -> dict:
        return {"liga": nome, "cortes": 0, "usado_kg": 0.0, "consumo_kg": 0.0, "sobra_kg": 0.0, "perda_kg": 0.0,
                "acima_limite": 0}

    ligas: dict[str, dict] = {}
    tot = zerado("Total")
    for c, _lote, _item, liga in cortes_itu:
        acima = c.peso_usado_kg > EPS and c.perda_kg / c.peso_usado_kg * 100 > max_perda + 1e-9
        for g in (ligas.setdefault(liga, zerado(liga)), tot):
            g["cortes"] += 1
            for campo, v in (("usado_kg", c.peso_usado_kg), ("consumo_kg", c.consumo_kg), ("sobra_kg", c.sobra_kg),
                             ("perda_kg", c.perda_kg)):
                g[campo] = _r(g[campo] + float(v or 0))
            g["acima_limite"] += int(acima)
    aproveitamento = sorted(ligas.values(), key=lambda g: -g["usado_kg"])
    for g in [*aproveitamento, tot]:
        g["consumo_pct"] = _pct(g["consumo_kg"], g["usado_kg"])
        g["sobra_pct"] = _pct(g["sobra_kg"], g["usado_kg"])
        g["perda_pct"] = _pct(g["perda_kg"], g["usado_kg"])

    casos: list[dict] = []
    sem_pesagem = 0
    for c, lote, item, liga in cortes_itu:
        if not c.previsto_kg or c.previsto_kg <= EPS:
            continue
        if abs(float(c.consumo_kg) - float(c.previsto_kg)) < EPS:
            sem_pesagem += 1                       # consumo em branco: baixou o previsto, não há o que comparar
            continue
        casos.append(_caso("CORTE_ITU", c.data_corte, c.op, lote, item, liga, float(c.previsto_kg),
                           float(c.consumo_kg), tol_rj if lote.planta_fiscal == "RJ" else tol, tol_falta,
                           corte_itu_id=c.id, solicitacao_id=c.solicitacao_id))
    q = _juntar_lote(select(LiberacaoCorte, SolicitacaoCorte, Lote, ItemMP, Liga.codigo).select_from(LiberacaoCorte)
                     .join(SolicitacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id),
                     LiberacaoCorte.lote_id)
    q = _filtro_lote(q, f).where(LiberacaoCorte.estornada.is_(False), SolicitacaoCorte.modo == "CORTAR_RJ",
                                 LiberacaoCorte.data_corte >= de, LiberacaoCorte.data_corte <= ate)
    for lib, sol, lote, item, liga in db.execute(q).all():
        if not sol.quantidade or not lib.pecas or not sol.peso_previsto_kg or sol.peso_previsto_kg <= EPS:
            continue
        previsto = float(sol.peso_previsto_kg) * lib.pecas / sol.quantidade
        casos.append(_caso("CORTE_RJ", lib.data_corte, sol.op, lote, item, liga, previsto, float(lib.peso_real_kg),
                           tol, tol_falta, solicitacao_id=sol.id))

    def resumo(chave_: str) -> list[dict]:
        g: dict[str, dict] = {}
        for x in casos:
            k = x[chave_]
            a = g.setdefault(k, {chave_: k, "cortes": 0, "previsto_kg": 0.0, "real_kg": 0.0, "acima": 0, "abaixo": 0})
            a["cortes"] += 1
            a["previsto_kg"] = _r(a["previsto_kg"] + x["previsto_kg"])
            a["real_kg"] = _r(a["real_kg"] + x["real_kg"])
            a["acima"] += int(x["situacao"] == "ACIMA")
            a["abaixo"] += int(x["situacao"] == "ABAIXO")
        for a in g.values():
            a["diferenca_kg"] = _r(a["real_kg"] - a["previsto_kg"])
            a["diferenca_pct"] = _pct(a["diferenca_kg"], a["previsto_kg"])
            a["fora_pct"] = _pct(a["acima"] + a["abaixo"], a["cortes"])
        return sorted(g.values(), key=lambda a: -a["previsto_kg"])

    por_origem = resumo("origem")
    tot_rp = {"cortes": len(casos), "previsto_kg": _r(sum(x["previsto_kg"] for x in casos)),
              "real_kg": _r(sum(x["real_kg"] for x in casos)), "acima": sum(x["situacao"] == "ACIMA" for x in casos),
              "abaixo": sum(x["situacao"] == "ABAIXO" for x in casos), "sem_pesagem_itu": sem_pesagem}
    tot_rp["diferenca_kg"] = _r(tot_rp["real_kg"] - tot_rp["previsto_kg"])
    tot_rp["diferenca_pct"] = _pct(tot_rp["diferenca_kg"], tot_rp["previsto_kg"])
    tot_rp["fora_pct"] = _pct(tot_rp["acima"] + tot_rp["abaixo"], tot_rp["cortes"])
    casos.sort(key=lambda x: (-abs(x["diferenca_pct"] or 0), x["data"]))
    return {"de": de.isoformat(), "ate": ate.isoformat(),
            "limites": {"perda_max_pct": max_perda, "excesso_pct": tol, "excesso_rj_inteiro_pct": tol_rj,
                        "falta_pct": tol_falta},
            "aproveitamento_itu": {"ligas": aproveitamento, "total": tot},
            "real_previsto": {"total": tot_rp, "por_origem": por_origem, "por_liga": resumo("liga"),
                              "casos": casos}}


def _caso(origem: str, d: date, op: int | None, lote: Lote, item: ItemMP, liga: str, previsto: float, real: float,
          limite: float, falta: float, **ids) -> dict[str, Any]:
    dif = real - previsto
    pct = dif / previsto * 100
    situacao = "ACIMA" if pct > limite + 1e-9 else ("ABAIXO" if pct < -falta - 1e-9 else "OK")
    return {"origem": origem, "data": d.isoformat(), "op": op, "lote_id": lote.id, "lote": lote.codigo, "liga": liga,
            "bitola": svc_estoque.bitola(item), "previsto_kg": _r(previsto), "real_kg": _r(real),
            "diferenca_kg": _r(dif), "diferenca_pct": round(pct, 2), "limite_pct": limite, "situacao": situacao,
            **ids}


# ---------------- posição de estoque e giro ----------------

def posicao(db: Session, f: dict[str, Any]) -> dict[str, Any]:
    """Estoque de hoje: total, % por estoque, por tipo (original, sobra, RETO), por liga e as maiores linhas
    liga × bitola. Valor em R$ = saldo × R$/kg do lote (o lote filho usa o da origem, como na T04)."""
    itens = svc_estoque.lote_resumo(db, svc_estoque.consulta_lotes(db, {**f, "com_saldo": True}))
    total = _r(sum(i["saldo_kg"] for i in itens))
    reservado = _r(sum(i["reservado_kg"] for i in itens))

    def agrega(chave_: str, valores: list | None = None) -> list[dict]:
        g: dict[str, dict] = {v: {chave_: v, "kg": 0.0, "lotes": 0, "valor_rs": 0.0} for v in (valores or [])}
        for i in itens:
            a = g.setdefault(i[chave_], {chave_: i[chave_], "kg": 0.0, "lotes": 0, "valor_rs": 0.0})
            a["kg"] = _r(a["kg"] + i["saldo_kg"])
            a["lotes"] += 1
            if i["custo_kg"] is not None:
                a["valor_rs"] = round(a["valor_rs"] + i["saldo_kg"] * i["custo_kg"], 2)
        for a in g.values():
            a["pct"] = _pct(a["kg"], total)
        return list(g.values())

    por_liga = sorted(agrega("liga"), key=lambda a: -a["kg"])
    for a in por_liga:
        a["por_estoque"] = {e: _r(sum(i["saldo_kg"] for i in itens if i["liga"] == a["liga"] and i["estoque"] == e))
                            for e in ESTOQUES}
    linhas = sorted(svc_estoque.agrupado(itens), key=lambda a: -a["saldo_kg"])
    com_custo = [i for i in itens if i["custo_kg"] is not None]
    return {
        "totais": {"kg": total, "lotes": len(itens), "reservado_kg": reservado,
                   "disponivel_kg": _r(total - reservado), "reservado_pct": _pct(reservado, total),
                   "valor_rs": round(sum(i["saldo_kg"] * i["custo_kg"] for i in com_custo), 2),
                   "kg_sem_custo": _r(sum(i["saldo_kg"] for i in itens if i["custo_kg"] is None))},
        "por_estoque": agrega("estoque", list(ESTOQUES)),
        "por_tipo": agrega("tipo", ["ORIGINAL", "SOBRA", "RETO"]),
        "por_liga": por_liga,
        "maiores_linhas": [{"chave": a["chave"], "liga": a["liga"], "bitola": a["bitola"], "lotes": a["lotes"],
                            "kg": a["saldo_kg"], "pct": _pct(a["saldo_kg"], total), "por_estoque": a["por_estoque"]}
                           for a in linhas[:20]],
    }


# não mexem no material: acerto de saldo (inclusive o da carga), estorno e origem atribuída
NAO_CONTA_NO_GIRO = ("AJUSTE_INVENTARIO", "ESTORNO", "ATRIBUIR_ORIGEM")


def _ultimo_movimento(db: Session) -> dict[int, date]:
    """Data (do fato) do último movimento físico de cada lote; sem nenhum, a do último movimento qualquer."""
    d = func.coalesce(Movimento.data_referencia, func.date(Movimento.criado_em))
    fisico = func.max(case((Movimento.tipo.not_in(NAO_CONTA_NO_GIRO), d)))
    out = {}
    for lote_id, f, qualquer in db.execute(select(Movimento.lote_id, fisico, func.max(d)).group_by(Movimento.lote_id)):
        v = f if f is not None else qualquer
        if v is not None:
            out[lote_id] = date.fromisoformat(v[:10]) if isinstance(v, str) else v
    return out


def giro(db: Session, f: dict[str, Any], dias: int | None = None) -> dict[str, Any]:
    """Lotes com saldo por tempo sem movimento (faixas) e a lista dos parados há `dias` ou mais (padrão: GIRO_DIAS
    da T23, 180), para apoiar as compras."""
    dias = int(dias if dias is not None else parametro(db, "GIRO_DIAS"))
    lotes = svc_estoque.consulta_lotes(db, {**f, "com_saldo": True})
    ultimo = _ultimo_movimento(db)
    h = hoje_br()
    total = _r(sum(float(l.saldo_kg) for l in lotes))
    faixas = [{"faixa": n, "ate_dias": d, "kg": 0.0, "lotes": 0} for d, n in FAIXAS_GIRO]
    parados = []
    for l in lotes:
        u = ultimo.get(l.id) or (_utc(l.criado_em).astimezone(FUSO).date() if l.criado_em else h)
        parado = max((h - u).days, 0)
        fx = next(x for x in faixas if x["ate_dias"] is None or parado <= x["ate_dias"])
        fx["kg"] = _r(fx["kg"] + float(l.saldo_kg))
        fx["lotes"] += 1
        if parado >= dias:
            custo = l.custo_kg
            if custo is None and l.lote_pai_id is not None:
                custo = svc_estoque.raiz(db, l).custo_kg
            parados.append({"id": l.id, "codigo": l.codigo,
                            "estoque": svc_estoque.BALDE.get((l.planta_fiscal, l.local_fisico)),
                            "liga": l.item.liga.codigo, "bitola": svc_estoque.bitola(l.item),
                            "descricao": l.item.descricao, "conteiner": l.conteiner.codigo if l.conteiner else None,
                            "tipo": l.tipo, "saldo_kg": _r(float(l.saldo_kg)), "ultimo_movimento": u.isoformat(),
                            "dias_parado": parado, "custo_kg": float(custo) if custo is not None else None,
                            "valor_rs": round(float(l.saldo_kg) * float(custo), 2) if custo is not None else None})
    for fx in faixas:
        fx["pct"] = _pct(fx["kg"], total)
    parados.sort(key=lambda x: (-x["saldo_kg"], x["codigo"]))
    parado_kg = _r(sum(x["saldo_kg"] for x in parados))
    return {"dias": dias, "total_kg": total, "lotes": len(lotes), "parado_kg": parado_kg,
            "parado_pct": _pct(parado_kg, total), "lotes_parados": len(parados),
            "parado_valor_rs": round(sum(x["valor_rs"] or 0 for x in parados), 2), "faixas": faixas,
            "itens": parados}


# ---------------- exceções ----------------

def excecoes(db: Session, f: dict[str, Any], de: date, ate: date) -> dict[str, Any]:
    """Pela data do REGISTRO (Brasília), como o aviso diário do sino: tolerâncias justificadas ("estou ciente"),
    ajustes e estornos (fora a carga) e divergências de transporte do recebimento."""
    ini, fim = _limites_utc(de, ate)
    linhas = linhas_movimento(db, f, de, ate, cond=and_(Movimento.criado_em >= ini, Movimento.criado_em < fim))
    itens = []
    for x in linhas:
        if x["da_carga"] or not (x["confirmacoes"] or x["tipo"] in ("AJUSTE_INVENTARIO", "ESTORNO")):
            continue
        tipo = "ESTORNO" if x["tipo"] == "ESTORNO" else ("AJUSTE" if x["tipo"] == "AJUSTE_INVENTARIO" else
                                                         "TOLERANCIA")
        itens.append({**x, "tipo_excecao": tipo, "tipo_excecao_descricao": TIPOS_EXCECAO[tipo],
                      "ocorrencias": [{"codigo": k, "justificativa": v} for k, v in (x["confirmacoes"] or {}).items()]})
    itens.sort(key=lambda x: x["registrado_em"], reverse=True)
    q = _juntar_lote(select(DivergenciaRecebimento, Cop.numero, SolicitacaoCorte.op, Lote, ItemMP, Liga.codigo,
                            Usuario.nome).select_from(DivergenciaRecebimento)
                     .join(CopItem, DivergenciaRecebimento.cop_item_id == CopItem.id)
                     .join(Cop, CopItem.cop_id == Cop.id)
                     .join(LiberacaoCorte, CopItem.liberacao_id == LiberacaoCorte.id)
                     .join(SolicitacaoCorte, LiberacaoCorte.solicitacao_id == SolicitacaoCorte.id),
                     LiberacaoCorte.lote_id).outerjoin(Usuario, DivergenciaRecebimento.usuario_id == Usuario.id)
    q = _filtro_lote(q, f).where(DivergenciaRecebimento.criado_em >= ini, DivergenciaRecebimento.criado_em < fim)
    divergencias = [{"id": d.id, "registrado_em": _utc(d.criado_em).isoformat(), "cop": cop, "op": op,
                     "tipo": d.tipo, "pecas": d.pecas, "kg": d.kg, "observacao": d.observacao, "usuario": usuario,
                     "lote_id": lote.id, "lote": lote.codigo, "liga": liga, "bitola": svc_estoque.bitola(item)}
                    for d, cop, op, lote, item, liga, usuario in db.execute(q).all()]
    divergencias.sort(key=lambda x: x["registrado_em"], reverse=True)
    contagem = {t: sum(1 for x in itens if x["tipo_excecao"] == t) for t in TIPOS_EXCECAO}
    return {"de": de.isoformat(), "ate": ate.isoformat(),
            "resumo": {**contagem, "DIVERGENCIA": len(divergencias),
                       "ajuste_kg": _r(sum(x["kg"] for x in itens if x["tipo_excecao"] == "AJUSTE"))},
            "itens": itens, "divergencias": divergencias}


# ---------------- visão geral ----------------

def resumo(db: Session, f: dict[str, Any], de: date, ate: date) -> dict[str, Any]:
    """Os números principais de cada relatório numa tela só."""
    linhas = linhas_movimento(db, f, de, ate)
    mv = movimentacoes(db, f, de, ate, por_pagina=0, linhas=linhas)
    cats = {c["categoria"]: c for c in mv["categorias"]}
    cons = consumo(db, f, de, ate, "liga_bitola", linhas=linhas)
    pe = perdas(db, f, de, ate)
    gi = giro(db, f)
    ex = excecoes(db, f, de, ate)
    pos = posicao(db, f)
    return {
        "de": de.isoformat(), "ate": ate.isoformat(),
        "estoque": {"totais": pos["totais"], "por_estoque": pos["por_estoque"], "por_tipo": pos["por_tipo"],
                    "por_liga": pos["por_liga"][:8]},
        "periodo": {"saldo_inicial_kg": mv["saldo_inicial"]["total_kg"],
                    "saldo_final_kg": mv["saldo_final"]["total_kg"], "entradas_kg": cats["ENTRADA"]["liquido_kg"],
                    "consumo_kg": cons["total_kg"],
                    "perda_kg": -cats["PERDA"]["liquido_kg"], "ajustes_kg": cats["AJUSTE"]["liquido_kg"],
                    "sobra_reto_gerada_kg": cats["SOBRA_RETO"]["entrada_kg"],
                    "movimentos": sum(c["movimentos"] for c in mv["categorias"]),
                    "categorias": mv["categorias"]},
        "mais_consumidos": cons["itens"][:10], "consumo_por_mes": cons["por_mes"],
        "aproveitamento_itu": pe["aproveitamento_itu"]["total"], "real_previsto": pe["real_previsto"]["total"],
        "limites": pe["limites"],
        "giro": {k: gi[k] for k in ("dias", "parado_kg", "parado_pct", "lotes_parados", "parado_valor_rs", "faixas")},
        "excecoes": ex["resumo"],
    }
