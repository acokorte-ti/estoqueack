"""2026-12-16: a aba Confirmados da T14 filtra pela data do SA (de/até) e o "Exportar para Excel" dela baixa a listagem
para faturamento (mesmo layout do botão do COP) de todas as OPs do filtro, num arquivo só."""
import io
from datetime import date

import pytest

from tests.fluxo_util import catalogo_e_lotes, corpo_solicitacao, criar_usuarios, entrar, mega_falso

pytest.importorskip("fastapi")
openpyxl = pytest.importorskip("openpyxl")


@pytest.fixture()
def amb(client):
    u = criar_usuarios(client)
    ids = catalogo_e_lotes()
    fab = mega_falso()
    yield client, u, ids, fab
    fab.definir(None)


def _cop_fechado(client, u, ids, numero: int) -> tuple[int, dict]:
    """Como o de test_v316 (12 peças / 85 kg, COP fechado, SA pendente), mas aceita a mesma OP de novo."""
    h = entrar(client, u["itu"])
    corpo = corpo_solicitacao(ids["l33"], confirmacoes={"OP_DUPLICADA": "Nova necessidade"})
    s = client.post("/api/solicitacoes", json=corpo, headers=h).json()["solicitacoes"][0]
    h = entrar(client, u["rj"])
    r = client.post(f"/api/solicitacoes/{s['id']}/corte", headers=h,
                    json={"linhas": [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": 85}],
                          "confirmacoes": {"EXCESSO_TOLERANCIA": "Desvio de serra"}})
    assert r.status_code == 201, r.text
    lib = client.get("/api/cops/cortes-prontos").json()[0]["liberacao_id"]
    cop = client.post("/api/cops", json={"numero": numero}, headers=h).json()
    client.post(f"/api/cops/{cop['id']}/itens", json={"liberacao_ids": [lib]}, headers=h)
    client.post(f"/api/cops/{cop['id']}/fechar", headers=h)
    h = entrar(client, u["itu"])
    return cop["id"], client.get("/api/sas", params={"cop": numero}).json()["itens"][0]


def _confirmado(sa_id: int, dia: date, codigo: int, rs_kg: float) -> None:
    """Põe o SA como confirmado num dia fixo (o fluxo de confirmação já tem os próprios testes)."""
    from app.core.db import SessionLocal
    from app.models import CadastroSa
    with SessionLocal() as db:
        sa = db.get(CadastroSa, sa_id)
        sa.situacao, sa.data, sa.sa_codigo, sa.rs_kg = "CONFIRMADO", dia, codigo, rs_kg
        db.commit()


def _planilha(r):
    assert r.status_code == 200, r.text
    return openpyxl.load_workbook(io.BytesIO(r.content)).active


def test_confirmados_por_data_e_listagem_de_todas_as_ops(amb):
    client, u, ids, _ = amb
    _, sa1 = _cop_fechado(client, u, ids, numero=811)
    _, sa2 = _cop_fechado(client, u, ids, numero=812)
    _, sa3 = _cop_fechado(client, u, ids, numero=813)   # fica pendente: não entra na listagem dos confirmados
    _confirmado(sa1["id"], date(2026, 12, 10), 50111, 40.0)
    _confirmado(sa2["id"], date(2026, 12, 11), 50112, 30.0)
    entrar(client, u["financeiro"])

    # filtro por data na lista (inclusive nas duas pontas)
    um_dia = client.get("/api/sas", params={"situacao": "CONFIRMADO", "de": "2026-12-10", "ate": "2026-12-10"}).json()
    assert [s["id"] for s in um_dia["itens"]] == [sa1["id"]]
    dois = client.get("/api/sas", params={"situacao": "CONFIRMADO", "de": "2026-12-10", "ate": "2026-12-11"}).json()
    assert {s["id"] for s in dois["itens"]} == {sa1["id"], sa2["id"]}

    # "Exportar para Excel" dos Confirmados: listagem para faturamento das OPs do filtro, por data
    r = client.get("/api/exportar/listagem-faturamento.xlsx",
                   params={"situacao": "CONFIRMADO", "de": "2026-12-10", "ate": "2026-12-11"})
    assert "listagem_faturamento_20261210_a_20261211_" in r.headers["content-disposition"]
    ws = _planilha(r)
    assert [c.value for c in ws[1]] == [None, "cod.Mega Semi Acabado", "descrição ", "OP nº", "qtde(pç)", "NCM", "kg",
                                        "vr.unit", "R$ TOTAL "]
    assert [ws["A2"].value, ws["B2"].value, ws["A3"].value, ws["B3"].value] == [1, 50111, 2, 50112]
    assert ws["H2"].value == pytest.approx(40.0 * 1.4 * 85 / 12) and ws["I3"].value == "=H3*E3"
    assert [ws["F4"].value, ws["G4"].value, ws["I4"].value] == ["PESO TOTAL", "=SUM(G2:G3)", "=SUM(I2:I3)"]

    # um dia só; sem situação, vale "Confirmado" (o SA pendente do COP 813 não entra)
    r = client.get("/api/exportar/listagem-faturamento.xlsx", params={"de": "2026-12-11", "ate": "2026-12-11"})
    assert "listagem_faturamento_20261211_" in r.headers["content-disposition"]
    ws = _planilha(r)
    assert ws["B2"].value == 50112 and ws["F3"].value == "PESO TOTAL"
    assert sa3["id"] not in {s["id"] for s in client.get("/api/sas", params={"situacao": "CONFIRMADO"}).json()["itens"]}


def test_listagem_por_sa_continua_igual(amb):
    client, u, ids, _ = amb
    _, sa = _cop_fechado(client, u, ids, numero=814)
    entrar(client, u["financeiro"])
    r = client.get("/api/exportar/listagem-faturamento.xlsx", params={"sa": sa["id"]})
    assert "listagem_faturamento_COP_814_" in r.headers["content-disposition"]
    assert _planilha(r)["D2"].value == sa["op"]
