"""T19 Relatórios (F1.1, primeira parte, 2026-12-15): movimentações por categoria com saldo inicial e final, mais
consumidos (curva ABC), perdas e real × previsto, lotes parados e exceções. Dados fictícios em novembro de 2025.

Lote A  H13 70x610 RJ no Rio   CHA1: abertura 1.000 (01/10), ajuste da carga −50, corte RJ −100 (estornado),
                                     peça inteira −200
Lote B  H13 70x610 RJ em Itu   CHA1: recebimento +200, consumo em OP −150, perda −5, RETO −40
Lote C  H13 RETO   RJ em Itu   CHA1: RETO +40 (filho de B)
Lote D  D2 50x300  Estoque Mega CHB2 (R$ 20/kg): abertura 500 (01/10), consumo −300 (com tolerância justificada),
                                     ajuste −10 registrado em 01/12 02:00 UTC = 30/11 23:00 em Brasília
"""
from __future__ import annotations

import io
from datetime import date, datetime, timezone

import pytest

from tests.fluxo_util import criar_usuarios, entrar

pytest.importorskip("fastapi")

NOV = "de=2025-11-01&ate=2025-11-30"


def _utc(d: date, hora: int = 12) -> datetime:
    return datetime(d.year, d.month, d.day, hora, tzinfo=timezone.utc)


@pytest.fixture()
def amb(client):
    from app.core.db import SessionLocal
    from app.models import (Conteiner, Cop, CopItem, CorteItu, DivergenciaRecebimento, ItemMP, LiberacaoCorte, Liga,
                            Lote, Movimento, OrdemProducao, SolicitacaoCorte)
    u = criar_usuarios(client)
    with SessionLocal() as db:
        h13, d2 = Liga(codigo="H13", nome="H13", densidade=7.8, apelidos=[]), Liga(codigo="D2", nome="D2",
                                                                                   densidade=7.7, apelidos=[])
        db.add_all([h13, d2])
        db.flush()
        b70 = ItemMP(descricao="H13 70x610", liga_id=h13.id, formato="RETANGULAR", espessura=70, largura=610)
        reto = ItemMP(descricao="H13 RETO", liga_id=h13.id, formato="RETO")
        b50 = ItemMP(descricao="D2 50x300", liga_id=d2.id, formato="RETANGULAR", espessura=50, largura=300,
                     codigo_mega=990001)
        c1, c2 = Conteiner(codigo="CHA1"), Conteiner(codigo="CHB2")
        db.add_all([b70, reto, b50, c1, c2])
        db.flush()

        def lote(item, pf, lf, ct, kg, tipo="ORIGINAL", pai=None, custo=None):
            x = Lote(codigo=f"T-{item.id}-{pf}{lf}-{tipo}", item_mp_id=item.id, planta_fiscal=pf, local_fisico=lf,
                     conteiner_id=ct.id, tipo=tipo, lote_pai_id=pai.id if pai else None, peso_inicial_kg=kg,
                     saldo_kg=0, custo_kg=custo, status="ATIVO", criado_em=_utc(date(2025, 10, 1)))
            db.add(x)
            db.flush()
            return x

        a = lote(b70, "RJ", "RJ", c1, 1000)
        b = lote(b70, "RJ", "ITU", c1, 200)
        c = lote(reto, "RJ", "ITU", c1, 40, tipo="RETO", pai=b)
        d = lote(b50, "ITU", "ITU", c2, 500, custo=20.0)
        s1 = SolicitacaoCorte(op=900001, lote_id=a.id, modo="CORTAR_RJ", quantidade=4, formato="RETANGULAR",
                              peso_previsto_kg=100, situacao="CORTADA", cliente="CLIENTE ALFA")
        s2 = SolicitacaoCorte(op=900003, lote_id=a.id, modo="TRAZER_INTEIRA", quantidade=1, formato="RETANGULAR",
                              peso_previsto_kg=190, situacao="CONCLUIDA", cliente="CLIENTE ALFA")
        s3 = SolicitacaoCorte(op=900004, lote_id=a.id, modo="CORTAR_RJ", quantidade=4, formato="RETANGULAR",
                              peso_previsto_kg=100, situacao="CORTADA_PARCIAL")
        db.add_all([s1, s2, s3, OrdemProducao(numero=900002, cliente="CLIENTE BETA")])
        db.flush()
        lib1 = LiberacaoCorte(solicitacao_id=s1.id, lote_id=a.id, pecas=4, peso_real_kg=100,
                              data_corte=date(2025, 11, 5), estornada=True)
        lib3 = LiberacaoCorte(solicitacao_id=s3.id, lote_id=a.id, pecas=2, peso_real_kg=56,
                              data_corte=date(2025, 11, 7))
        db.add_all([lib1, lib3])
        db.flush()
        ci_b = CorteItu(op=900003, lote_id=b.id, solicitacao_id=s2.id, pecas=2, peso_usado_kg=195, consumo_kg=150,
                        sobra_kg=40, perda_kg=5, previsto_kg=140, data_corte=date(2025, 11, 10))
        ci_d = CorteItu(op=900002, lote_id=d.id, pecas=3, peso_usado_kg=300, consumo_kg=300, sobra_kg=0, perda_kg=0,
                        previsto_kg=280, data_corte=date(2025, 11, 12))
        db.add_all([ci_b, ci_d])
        db.flush()
        cop = Cop(numero=7001, situacao="RECEBIDO_PARCIAL")
        db.add(cop)
        db.flush()
        item_cop = CopItem(cop_id=cop.id, liberacao_id=lib3.id, situacao="RECEBIDO")
        db.add(item_cop)
        db.flush()
        db.add(DivergenciaRecebimento(cop_item_id=item_cop.id, tipo="FALTANDO", pecas=1, kg=10,
                                      observacao="faltou 1 peça", criado_em=_utc(date(2025, 11, 15))))

        def mov(lt, tipo, kg, d=None, criado=None, **kw):
            m = Movimento(lote_id=lt.id, tipo=tipo, kg=kg, data_referencia=d, criado_em=criado or _utc(d), **kw)
            db.add(m)
            db.flush()
            lt.saldo_kg = round(float(lt.saldo_kg) + kg, 3)
            return m

        mov(a, "SALDO_INICIAL", 1000, date(2025, 10, 1), origem_ref={"arquivo": "carga"})
        mov(d, "SALDO_INICIAL", 500, date(2025, 10, 1), origem_ref={"arquivo": "carga"})
        mov(a, "AJUSTE_INVENTARIO", -50, date(2025, 11, 2), origem_ref={"arquivo": "ESTOQUE 2026"},
            justificativa="Carga ESTOQUE 2026")
        corte = mov(a, "SAIDA_CORTE_RJ", -100, date(2025, 11, 5), op=900001, pecas=4, solicitacao_id=s1.id,
                    liberacao_id=lib1.id)
        mov(a, "SAIDA_CORTE_RJ", -200, date(2025, 11, 6), op=900003, pecas=1, solicitacao_id=s2.id)
        mov(b, "RECEBIMENTO_ITU", 200, date(2025, 11, 8), op=900003, pecas=1)
        mov(b, "CONSUMO_OP", -150, date(2025, 11, 10), op=900003, pecas=2, corte_itu_id=ci_b.id)
        mov(b, "PERDA_CORTE", -5, date(2025, 11, 10), op=900003, corte_itu_id=ci_b.id)
        mov(b, "GERA_RETO", -40, date(2025, 11, 10), op=900003, corte_itu_id=ci_b.id)
        mov(c, "GERA_RETO", 40, date(2025, 11, 10), op=900003, corte_itu_id=ci_b.id)
        mov(d, "CONSUMO_OP", -300, date(2025, 11, 12), op=900002, pecas=3, corte_itu_id=ci_d.id,
            confirmacoes={"EXCESSO_PESO": "balança conferida"}, justificativa="balança conferida")
        mov(a, "ESTORNO", 100, None, criado=_utc(date(2025, 11, 20)), estorno_de_id=corte.id, op=900001,
            solicitacao_id=s1.id, justificativa="corte lançado em dobro")
        mov(d, "AJUSTE_INVENTARIO", -10, None, criado=_utc(date(2025, 12, 1), hora=2),
            justificativa="contagem física")
        for lt in (a, b, c, d):
            lt.status = "ATIVO" if lt.saldo_kg > 0 else "ESGOTADO"
        db.commit()
        ids = {"a": a.id, "b": b.id, "c": c.id, "d": d.id, "item_reto": reto.id, "ct": c1.id}
    yield client, u, ids


def _get(client, url):
    r = client.get(url)
    assert r.status_code == 200, r.text
    return r.json()


def test_movimentacoes_categorias_saldos_e_conferencia(amb):
    client, u, _ = amb
    entrar(client, u["analise"])
    r = _get(client, f"/api/relatorios/movimentacoes?{NOV}")
    assert r["saldo_inicial"]["total_kg"] == 1500
    assert r["saldo_inicial"]["por_estoque"] == {"ESTOQUE_MEGA": 500, "RJ_NO_RIO": 1000, "RJ_EM_ITU": 0}
    assert r["saldo_final"]["total_kg"] == 985
    assert r["saldo_final"]["por_estoque"] == {"ESTOQUE_MEGA": 190, "RJ_NO_RIO": 750, "RJ_EM_ITU": 45}
    assert r["conferencia_kg"] == 0
    cat = {c["categoria"]: c for c in r["categorias"]}
    # o estorno cai na categoria do corte que desfaz: corte no RJ líquido 0
    assert (cat["CORTE_RJ"]["movimentos"], cat["CORTE_RJ"]["liquido_kg"]) == (2, 0)
    # peça inteira: sai do RJ no Rio e entra no RJ em Itu, soma 0
    assert cat["TRANSFERENCIA"]["por_estoque"] == {"ESTOQUE_MEGA": 0, "RJ_NO_RIO": -200, "RJ_EM_ITU": 200}
    assert cat["CONSUMO_OP"]["saida_kg"] == 450
    assert cat["PERDA"]["liquido_kg"] == -5
    assert (cat["SOBRA_RETO"]["entrada_kg"], cat["SOBRA_RETO"]["liquido_kg"]) == (40, 0)
    # ajuste de 01/12 02:00 UTC é 30/11 em Brasília: entra em novembro; o ajuste da carga é abertura
    assert cat["AJUSTE"]["liquido_kg"] == -10 and cat["AJUSTE"]["movimentos"] == 1
    assert cat["ABERTURA"]["liquido_kg"] == -50 and cat["ABERTURA"]["movimentos"] == 1
    assert r["total"] == 11
    assert r["itens"][0]["data"] == "2025-11-30"            # mais recente primeiro
    # filtro só da lista
    lista = _get(client, f"/api/relatorios/movimentacoes?{NOV}&categoria=CONSUMO_OP")
    assert lista["total"] == 2 and lista["saldo_final"]["total_kg"] == 985
    dez = _get(client, "/api/relatorios/movimentacoes?de=2025-12-01&ate=2025-12-31")
    assert dez["saldo_inicial"]["total_kg"] == 985 and dez["total"] == 0


def test_movimentacoes_filtros_de_lote(amb):
    client, u, _ = amb
    entrar(client, u["analise"])
    r = _get(client, f"/api/relatorios/movimentacoes?{NOV}&liga=d2")
    assert (r["saldo_inicial"]["total_kg"], r["saldo_final"]["total_kg"], r["total"]) == (500, 190, 2)
    r = _get(client, f"/api/relatorios/movimentacoes?{NOV}&conteiner=cha1&estoque=RJ_EM_ITU")
    assert r["saldo_final"]["total_kg"] == 45 and r["conferencia_kg"] == 0


def test_operacao_rj_so_ve_rj_no_rio(amb):
    client, u, _ = amb
    entrar(client, u["rj"])
    r = _get(client, f"/api/relatorios/movimentacoes?{NOV}&estoque=ESTOQUE_MEGA")
    assert r["saldo_final"]["por_estoque"] == {"ESTOQUE_MEGA": 0, "RJ_NO_RIO": 750, "RJ_EM_ITU": 0}
    assert {x["estoque"] for x in r["itens"]} == {"RJ_NO_RIO"}
    e = _get(client, "/api/relatorios/estoque")
    assert [x["estoque"] for x in e["por_estoque"] if x["kg"]] == ["RJ_NO_RIO"]


def test_consumo_ranking_abc_e_cliente(amb):
    client, u, _ = amb
    entrar(client, u["itu"])
    r = _get(client, f"/api/relatorios/consumo?{NOV}")
    assert r["total_kg"] == 450
    d2, h13 = r["itens"]
    assert (d2["nome"], d2["consumo_kg"], d2["pct"], d2["classe"]) == ("D2 50X300", 300, 66.67, "A")
    assert (h13["nome"], h13["consumo_kg"], h13["pct_acumulado"]) == ("H13 70X610", 150, 100)
    # corte do RJ estornado não conta: nem kg, nem peça, nem OP
    assert (h13["corte_rj_kg"], h13["consumo_op_kg"], h13["pecas"], h13["ops"], h13["cortes"]) == (0, 150, 2, 1, 1)
    assert (h13["perda_kg"], h13["perda_pct"]) == (5, 3.23)
    assert r["por_mes"] == [{"mes": "2025-11", "consumo_kg": 450}]
    cli = _get(client, f"/api/relatorios/consumo?{NOV}&agrupar=cliente")
    assert [(g["nome"], g["consumo_kg"]) for g in cli["itens"]] == [("CLIENTE BETA", 300), ("CLIENTE ALFA", 150)]


def test_perdas_aproveitamento_e_real_previsto(amb):
    client, u, _ = amb
    entrar(client, u["itu"])
    r = _get(client, f"/api/relatorios/perdas?{NOV}")
    tot = r["aproveitamento_itu"]["total"]
    assert (tot["cortes"], tot["usado_kg"], tot["perda_kg"], tot["perda_pct"]) == (2, 495, 5, 1.01)
    h13 = next(g for g in r["aproveitamento_itu"]["ligas"] if g["liga"] == "H13")
    assert (h13["consumo_pct"], h13["sobra_pct"], h13["perda_pct"]) == (76.92, 20.51, 2.56)
    rp = r["real_previsto"]
    # B (RJ em Itu, +7,1 % < 8 %) ok; D (Estoque Mega, +7,1 % > 5 %) acima; S3 no RJ (+12 %) acima; S1 estornado fora
    assert (rp["total"]["cortes"], rp["total"]["acima"], rp["total"]["abaixo"]) == (3, 2, 0)
    assert (rp["total"]["previsto_kg"], rp["total"]["real_kg"]) == (470, 506)
    assert rp["casos"][0]["origem"] == "CORTE_RJ" and rp["casos"][0]["diferenca_pct"] == 12
    assert {a["origem"]: a["cortes"] for a in rp["por_origem"]} == {"CORTE_ITU": 2, "CORTE_RJ": 1}


def test_giro_lotes_parados(amb):
    from app.core.db import SessionLocal
    from app.models import ItemMP
    from app.services import movimentos as mov
    client, u, ids = amb
    with SessionLocal() as db:                         # lote novo, movimentado hoje: não está parado
        novo = mov.criar_lote(db, item=db.get(ItemMP, ids["item_reto"]), planta_fiscal="RJ", local_fisico="ITU",
                              tipo="RETO", peso_inicial_kg=30, conteiner_id=ids["ct"])
        mov.lancar(db, novo, "ENTRADA", 30, usuario_id=None)
        db.commit()
    entrar(client, u["analise"])
    r = _get(client, "/api/relatorios/giro?dias=180")
    assert (r["total_kg"], r["lotes"]) == (1015, 5)
    assert (r["parado_kg"], r["lotes_parados"]) == (985, 4)
    # o estorno de 20/11 e o ajuste da carga não contam como movimento
    assert r["itens"][0]["saldo_kg"] == 750 and r["itens"][0]["ultimo_movimento"] == "2025-11-06"
    d = next(x for x in r["itens"] if x["liga"] == "D2")
    assert (d["custo_kg"], d["valor_rs"]) == (20.0, 3800.0)
    fx = {x["faixa"]: x for x in r["faixas"]}
    assert fx["Até 30 dias"]["kg"] == 30 and fx["Mais de 365 dias"]["lotes"] == 4


def test_excecoes_pela_data_do_registro_sem_a_carga(amb):
    client, u, _ = amb
    entrar(client, u["admin"])
    r = _get(client, f"/api/relatorios/excecoes?{NOV}")
    assert r["resumo"] == {"TOLERANCIA": 1, "AJUSTE": 1, "ESTORNO": 1, "DIVERGENCIA": 1, "ajuste_kg": -10}
    tol = next(x for x in r["itens"] if x["tipo_excecao"] == "TOLERANCIA")
    assert tol["ocorrencias"] == [{"codigo": "EXCESSO_PESO", "justificativa": "balança conferida"}]
    assert r["divergencias"][0]["cop"] == 7001
    # link do aviso diário do sino: /relatorios/excecoes?dia=…
    dia = _get(client, "/api/relatorios/excecoes?dia=2025-11-30")
    assert [x["kg"] for x in dia["itens"]] == [-10]


def test_resumo_e_periodo_invalido(amb):
    client, u, _ = amb
    entrar(client, u["financeiro"])
    r = _get(client, f"/api/relatorios/resumo?{NOV}")
    assert r["periodo"]["consumo_kg"] == 450 and r["periodo"]["saldo_final_kg"] == 985
    assert r["estoque"]["totais"]["kg"] == 985 and r["estoque"]["totais"]["valor_rs"] == 3800.0
    assert r["mais_consumidos"][0]["nome"] == "D2 50X300"
    assert r["excecoes"]["ESTORNO"] == 1
    assert client.get("/api/relatorios/resumo?de=2025-12-01&ate=2025-11-01").status_code == 400


@pytest.mark.parametrize("nome", ["estoque", "movimentacoes", "consumo", "perdas", "giro", "excecoes"])
def test_exportar_excel(amb, nome):
    import openpyxl
    client, u, _ = amb
    entrar(client, u["sa"])
    r = client.get(f"/api/relatorios/{nome}.xlsx?{NOV}")
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("application/vnd.openxmlformats")
    wb = openpyxl.load_workbook(io.BytesIO(r.content))
    assert wb.sheetnames and wb.worksheets[0].max_row >= 3
    if nome == "movimentacoes":
        assert wb["Movimentos"].max_row == 3 + 11


def test_sem_login_401(client):
    assert client.get("/api/relatorios/resumo").status_code == 401
