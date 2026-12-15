"""T19 Relatórios (F1.1, primeira parte, 2026-12-15): visão geral, estoque, movimentações, mais consumidos, perdas e
real × previsto, lotes parados e exceções, cada um com "Exportar para Excel". Somente leitura; todos os perfis
(spec §4.1), a Operação RJ só vê o RJ no Rio [P10]. Regras em `app/services/relatorios.py`."""
from __future__ import annotations

import io
import unicodedata
from datetime import date, datetime
from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api import deps
from app.api.routes.exportar import ESTOQUES, XLSX
from app.api.routes.lotes import Estoque, _visivel
from app.core.db import get_db
from app.models import Usuario
from app.services import relatorios as rel

router = APIRouter(prefix="/relatorios", tags=["relatórios"])

Agrupar = Literal["liga_bitola", "liga", "cliente", "op", "conteiner"]
Categoria = Literal["ABERTURA", "ENTRADA", "CORTE_RJ", "TRANSFERENCIA", "CONSUMO_OP", "PERDA", "SOBRA_RETO", "AJUSTE"]
NOME_AGRUPAR = {"liga_bitola": "Liga × bitola", "liga": "Liga", "cliente": "Cliente", "op": "OP",
                "conteiner": "Contêiner"}
NOME_ORIGEM = {"CORTE_RJ": "Corte no RJ", "CORTE_ITU": "Corte em Itu"}
NOME_SITUACAO = {"ACIMA": "Acima da tolerância", "ABAIXO": "Abaixo da tolerância", "OK": "Dentro"}


def filtros(u: Usuario = Depends(deps.usuario_liberado), estoque_: Estoque | None = Query(None, alias="estoque"),
            liga: str | None = Query(None, max_length=40), conteiner: str | None = Query(None, max_length=30)) -> dict:
    return _visivel({"estoque": estoque_, "liga": liga, "conteiner": conteiner}, u)


def periodo(de: date | None = None, ate: date | None = None,
            dia: date | None = Query(None, description="Atalho: de = até = dia (link do aviso de exceções)")
            ) -> tuple[date, date]:
    return rel.periodo(dia or de, dia or ate)


# ---------------- JSON (tela) ----------------

@router.get("/resumo")
def resumo(f: dict = Depends(filtros), p: tuple = Depends(periodo), db: Session = Depends(get_db)) -> dict:
    return rel.resumo(db, f, *p)


@router.get("/estoque")
def estoque(f: dict = Depends(filtros), db: Session = Depends(get_db)) -> dict:
    return rel.posicao(db, f)


@router.get("/movimentacoes")
def movimentacoes(f: dict = Depends(filtros), p: tuple = Depends(periodo), categoria: Categoria | None = None,
                  op: int | None = None, pagina: int = Query(1, ge=1), por_pagina: int = Query(100, ge=1, le=500),
                  db: Session = Depends(get_db)) -> dict:
    return rel.movimentacoes(db, f, *p, categoria_=categoria, op=op, pagina=pagina, por_pagina=por_pagina)


@router.get("/consumo")
def consumo(f: dict = Depends(filtros), p: tuple = Depends(periodo), agrupar: Agrupar = "liga_bitola",
            db: Session = Depends(get_db)) -> dict:
    return rel.consumo(db, f, *p, agrupar)


@router.get("/perdas")
def perdas(f: dict = Depends(filtros), p: tuple = Depends(periodo), db: Session = Depends(get_db)) -> dict:
    return rel.perdas(db, f, *p)


@router.get("/giro")
def giro(f: dict = Depends(filtros), dias: int | None = Query(None, ge=1, le=3650),
         db: Session = Depends(get_db)) -> dict:
    return rel.giro(db, f, dias)


@router.get("/excecoes")
def excecoes(f: dict = Depends(filtros), p: tuple = Depends(periodo), db: Session = Depends(get_db)) -> dict:
    return rel.excecoes(db, f, *p)


# ---------------- Excel ----------------

FMT_KG = "#,##0.0"
FMT_PCT = '0.0"%"'
FMT_RS = '"R$" #,##0.00'


def _pasta(nome: str, f: dict, p: tuple[date, date] | None, abas: list[tuple[str, list[tuple[str, int, str | None]],
                                                                          list[list[Any]]]]) -> StreamingResponse:
    """Uma aba por bloco: título, filtros e período em cima; cabeçalho grafite; formato de kg, % e R$ por coluna."""
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    usados = "; ".join(f"{k}={v}" for k, v in f.items() if v) or "sem filtros"
    per = f" · período {p[0].strftime('%d/%m/%Y')} a {p[1].strftime('%d/%m/%Y')}" if p else ""
    for titulo, colunas, linhas in abas:
        ws = wb.create_sheet(titulo[:31])
        ws.append([f"{nome} · {titulo}{per} · gerado em {datetime.now(rel.FUSO).strftime('%d/%m/%Y %H:%M')}"])
        ws.append([f"Filtros: {usados}"])
        ws["A1"].font = Font(bold=True)
        ws.append([c[0] for c in colunas])
        for c in ws[3]:
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="3A3F44")
        for linha in linhas:
            ws.append(linha)
        for i, (_, largura, fmt) in enumerate(colunas, start=1):
            letra = ws.cell(3, i).column_letter
            ws.column_dimensions[letra].width = largura
            if fmt:
                for (cel,) in ws.iter_rows(min_row=4, min_col=i, max_col=i):
                    cel.number_format = fmt
        ws.freeze_panes = "A4"
        if linhas:
            ws.auto_filter.ref = f"A3:{ws.cell(3, len(colunas)).column_letter}{ws.max_row}"
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    base = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower().replace(" ", "_")
    arquivo = f"relatorio_{base}_{datetime.now(rel.FUSO).strftime('%Y%m%d_%H%M')}.xlsx"   # cabeçalho só aceita ASCII
    return StreamingResponse(buf, media_type=XLSX, headers={"Content-Disposition": f'attachment; filename="{arquivo}"'})


def _d(iso: str | None) -> date | None:
    return date.fromisoformat(iso[:10]) if iso else None


def _est(e: str | None) -> str | None:
    return ESTOQUES.get(e, e) if e else None


KG = ("kg", 12, FMT_KG)
PCT = ("%", 8, FMT_PCT)


@router.get("/estoque.xlsx")
def estoque_xlsx(f: dict = Depends(filtros), db: Session = Depends(get_db)) -> StreamingResponse:
    r = rel.posicao(db, f)
    t = r["totais"]
    resumo_ = [["Total em estoque", t["kg"], 100 if t["kg"] else None, t["lotes"], t["valor_rs"]]]
    resumo_ += [[_est(a["estoque"]), a["kg"], a["pct"], a["lotes"], a["valor_rs"]] for a in r["por_estoque"]]
    resumo_ += [[f"Tipo {a['tipo'].lower()}", a["kg"], a["pct"], a["lotes"], a["valor_rs"]] for a in r["por_tipo"]]
    resumo_ += [["Reservado", t["reservado_kg"], t["reservado_pct"], None, None],
                ["Sem R$/kg (fora do valor)", t["kg_sem_custo"], rel._pct(t["kg_sem_custo"], t["kg"]), None, None]]
    cols = [("Item", 28, None), ("kg", 14, FMT_KG), PCT, ("Lotes", 8, None), ("Valor R$", 16, FMT_RS)]
    ligas = [[a["liga"], a["kg"], a["pct"], a["lotes"], *(a["por_estoque"][e] for e in rel.ESTOQUES), a["valor_rs"]]
             for a in r["por_liga"]]
    cols_liga = [("Liga", 14, None), ("kg", 14, FMT_KG), PCT, ("Lotes", 8, None),
                 *((f"{ESTOQUES[e]} kg", 14, FMT_KG) for e in rel.ESTOQUES), ("Valor R$", 16, FMT_RS)]
    linhas = [[a["chave"], a["lotes"], a["kg"], a["pct"], *(a["por_estoque"][e] for e in rel.ESTOQUES)]
              for a in r["maiores_linhas"]]
    cols_linha = [("Liga × bitola", 26, None), ("Lotes", 8, None), ("kg", 14, FMT_KG), PCT,
                  *((f"{ESTOQUES[e]} kg", 14, FMT_KG) for e in rel.ESTOQUES)]
    return _pasta("Estoque", f, None, [("Resumo", cols, resumo_), ("Por liga", cols_liga, ligas),
                                       ("Maiores linhas", cols_linha, linhas)])


COLS_MOV = [("Data", 11, "DD/MM/YYYY"), ("Categoria", 26, None), ("Tipo", 20, None), ("Lote", 10, None),
            ("Estoque", 13, None), ("Liga", 10, None), ("Bitola", 11, None), ("Contêiner", 11, None),
            ("kg", 12, FMT_KG), ("Peças", 7, None), ("OP", 9, None), ("COP", 7, None), ("SA", 9, None),
            ("Documento", 22, None), ("Usuário", 18, None), ("Justificativa", 40, None), ("Da carga", 8, None)]


def _linha_mov(x: dict) -> list[Any]:
    return [_d(x["data"]), rel.CATEGORIAS[x["categoria"]], x["tipo_descricao"], x["lote"], _est(x["estoque"]),
            x["liga"], x["bitola"], x["conteiner"], x["kg"], x["pecas"], x["op"], x["cop"], x["sa"], x["documento"],
            x["usuario"], x["justificativa"], "Sim" if x["da_carga"] else None]


@router.get("/movimentacoes.xlsx")
def movimentacoes_xlsx(f: dict = Depends(filtros), p: tuple = Depends(periodo), categoria: Categoria | None = None,
                       op: int | None = None, db: Session = Depends(get_db)) -> StreamingResponse:
    r = rel.movimentacoes(db, f, *p, categoria_=categoria, op=op, por_pagina=10**7)
    est = rel.ESTOQUES
    resumo_ = [["Saldo inicial", None, None, None, r["saldo_inicial"]["total_kg"],
                *(r["saldo_inicial"]["por_estoque"][e] for e in est)]]
    resumo_ += [[c["nome"], c["movimentos"], c["entrada_kg"], c["saida_kg"], c["liquido_kg"],
                 *(c["por_estoque"][e] for e in est)] for c in r["categorias"]]
    resumo_ += [["Saldo final", None, None, None, r["saldo_final"]["total_kg"],
                 *(r["saldo_final"]["por_estoque"][e] for e in est)],
                ["Conferência (inicial + movimentos − final; tem de dar 0)", None, None, None, r["conferencia_kg"]]]
    cols = [("Categoria", 44, None), ("Movimentos", 11, None), ("Entrada kg", 13, FMT_KG), ("Saída kg", 13, FMT_KG),
            ("Líquido kg", 13, FMT_KG), *((f"{ESTOQUES[e]} kg", 14, FMT_KG) for e in est)]
    return _pasta("Movimentações", f, p, [("Resumo", cols, resumo_),
                                          ("Movimentos", COLS_MOV, [_linha_mov(x) for x in r["itens"]])])


@router.get("/consumo.xlsx")
def consumo_xlsx(f: dict = Depends(filtros), p: tuple = Depends(periodo), agrupar: Agrupar = "liga_bitola",
                 db: Session = Depends(get_db)) -> StreamingResponse:
    r = rel.consumo(db, f, *p, agrupar)
    linhas = [[n, g["nome"], g["consumo_kg"], g["pct"], g["pct_acumulado"], g["classe"], g["corte_rj_kg"],
               g["consumo_op_kg"], g["perda_kg"], g["perda_pct"], g["pecas"], g["cortes"], g["ops"]]
              for n, g in enumerate(r["itens"], start=1)]
    linhas.append([None, "Total", r["total_kg"], 100 if r["total_kg"] else None, None, None, None, None, r["perda_kg"],
                   None, r["pecas"], None, None])
    cols = [("Nº", 5, None), (NOME_AGRUPAR[agrupar], 30, None), ("Consumo kg", 13, FMT_KG), PCT,
            ("% acumulado", 11, FMT_PCT), ("Curva ABC", 9, None), ("Corte no RJ kg", 14, FMT_KG),
            ("Consumo em OP (Itu) kg", 14, FMT_KG), ("Perda kg", 11, FMT_KG), ("Perda %", 9, FMT_PCT),
            ("Peças", 8, None), ("Cortes", 8, None), ("OPs", 7, None)]
    meses = [[m["mes"], m["consumo_kg"]] for m in r["por_mes"]]
    return _pasta("Mais consumidos", f, p, [(f"Por {NOME_AGRUPAR[agrupar].lower()}", cols, linhas),
                                            ("Por mês", [("Mês", 10, None), ("Consumo kg", 14, FMT_KG)], meses)])


@router.get("/perdas.xlsx")
def perdas_xlsx(f: dict = Depends(filtros), p: tuple = Depends(periodo), db: Session = Depends(get_db)
                ) -> StreamingResponse:
    r = rel.perdas(db, f, *p)
    ap = r["aproveitamento_itu"]
    aprov = [[g["liga"], g["cortes"], g["usado_kg"], g["consumo_kg"], g["consumo_pct"], g["sobra_kg"], g["sobra_pct"],
              g["perda_kg"], g["perda_pct"], g["acima_limite"]] for g in [*ap["ligas"], ap["total"]]]
    cols_ap = [("Liga", 14, None), ("Cortes", 8, None), ("Material usado kg", 15, FMT_KG), ("Consumo kg", 13, FMT_KG),
               ("Consumo %", 10, FMT_PCT), ("Sobra kg", 12, FMT_KG), ("Sobra %", 9, FMT_PCT),
               ("Perda kg", 11, FMT_KG), ("Perda %", 9, FMT_PCT),
               (f"Perda acima de {r['limites']['perda_max_pct']:g} %", 14, None)]
    rp = r["real_previsto"]
    cols_rp = [("Grupo", 22, None), ("Cortes", 8, None), ("Previsto kg", 13, FMT_KG), ("Real kg", 13, FMT_KG),
               ("Diferença kg", 13, FMT_KG), ("Diferença %", 11, FMT_PCT), ("Acima", 7, None), ("Abaixo", 7, None),
               ("Fora %", 8, FMT_PCT)]

    def lrp(nome: str, a: dict) -> list:
        return [nome, a["cortes"], a["previsto_kg"], a["real_kg"], a["diferenca_kg"], a["diferenca_pct"], a["acima"],
                a["abaixo"], a["fora_pct"]]

    resumo_rp = [lrp("Total", rp["total"]), *(lrp(NOME_ORIGEM[a["origem"]], a) for a in rp["por_origem"]),
                 *(lrp(f"Liga {a['liga']}", a) for a in rp["por_liga"])]
    casos = [[_d(x["data"]), NOME_ORIGEM[x["origem"]], x["op"], x["lote"], x["liga"], x["bitola"], x["previsto_kg"],
              x["real_kg"], x["diferenca_kg"], x["diferenca_pct"], x["limite_pct"], NOME_SITUACAO[x["situacao"]]]
             for x in rp["casos"]]
    cols_c = [("Data", 11, "DD/MM/YYYY"), ("Origem", 13, None), ("OP", 9, None), ("Lote", 10, None), ("Liga", 10, None),
              ("Bitola", 11, None), ("Previsto kg", 12, FMT_KG), ("Real kg", 12, FMT_KG),
              ("Diferença kg", 12, FMT_KG), ("Diferença %", 11, FMT_PCT), ("Tolerância %", 11, FMT_PCT),
              ("Situação", 20, None)]
    return _pasta("Perdas", f, p, [("Aproveitamento Itu", cols_ap, aprov), ("Real x previsto", cols_rp, resumo_rp),
                                   ("Cortes", cols_c, casos)])


@router.get("/giro.xlsx")
def giro_xlsx(f: dict = Depends(filtros), dias: int | None = Query(None, ge=1, le=3650),
              db: Session = Depends(get_db)) -> StreamingResponse:
    r = rel.giro(db, f, dias)
    faixas = [[x["faixa"], x["lotes"], x["kg"], x["pct"]] for x in r["faixas"]]
    faixas.append([f"Parados há {r['dias']} dias ou mais", r["lotes_parados"], r["parado_kg"], r["parado_pct"]])
    itens = [[x["codigo"], _est(x["estoque"]), x["liga"], x["bitola"], x["descricao"], x["conteiner"], x["tipo"],
              x["saldo_kg"], _d(x["ultimo_movimento"]), x["dias_parado"], x["custo_kg"], x["valor_rs"]]
             for x in r["itens"]]
    cols = [("Lote", 10, None), ("Estoque", 13, None), ("Liga", 10, None), ("Bitola", 11, None),
            ("Descrição", 30, None), ("Contêiner", 11, None), ("Tipo", 10, None), ("Saldo kg", 12, FMT_KG),
            ("Último movimento", 12, "DD/MM/YYYY"), ("Dias parado", 10, None), ("R$/kg", 10, FMT_RS),
            ("Valor R$", 14, FMT_RS)]
    return _pasta("Lotes parados", f, None, [
        ("Faixas", [("Tempo sem movimento", 30, None), ("Lotes", 8, None), ("kg", 14, FMT_KG), PCT], faixas),
        (f"Parados {r['dias']} dias", cols, itens)])


@router.get("/excecoes.xlsx")
def excecoes_xlsx(f: dict = Depends(filtros), p: tuple = Depends(periodo), db: Session = Depends(get_db)
                  ) -> StreamingResponse:
    r = rel.excecoes(db, f, *p)
    itens = [[datetime.fromisoformat(x["registrado_em"]).astimezone(rel.FUSO).replace(tzinfo=None), _d(x["data"]),
              x["tipo_excecao_descricao"], x["tipo_descricao"], x["lote"], _est(x["estoque"]), x["liga"], x["bitola"],
              x["kg"], x["op"], x["usuario"], ", ".join(o["codigo"] for o in x["ocorrencias"]) or None,
              x["justificativa"]] for x in r["itens"]]
    cols = [("Registrado em", 16, "DD/MM/YYYY HH:MM"), ("Data do fato", 11, "DD/MM/YYYY"), ("Exceção", 22, None),
            ("Movimento", 18, None), ("Lote", 10, None), ("Estoque", 13, None), ("Liga", 10, None),
            ("Bitola", 11, None), ("kg", 12, FMT_KG), ("OP", 9, None), ("Usuário", 18, None),
            ("Ocorrências", 30, None), ("Justificativa", 50, None)]
    div = [[datetime.fromisoformat(x["registrado_em"]).astimezone(rel.FUSO).replace(tzinfo=None), x["cop"], x["op"],
            x["tipo"], x["pecas"], x["kg"], x["lote"], x["liga"], x["bitola"], x["usuario"], x["observacao"]]
           for x in r["divergencias"]]
    cols_d = [("Registrado em", 16, "DD/MM/YYYY HH:MM"), ("COP", 7, None), ("OP", 9, None), ("Tipo", 16, None),
              ("Peças", 7, None), ("kg", 11, FMT_KG), ("Lote", 10, None), ("Liga", 10, None), ("Bitola", 11, None),
              ("Usuário", 18, None), ("Observação", 50, None)]
    return _pasta("Exceções", f, p, [("Exceções", cols, itens), ("Divergências de transporte", cols_d, div)])
