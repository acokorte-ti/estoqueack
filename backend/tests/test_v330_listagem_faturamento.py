"""Eduardo, 2026-12-02: o campo vira "PREÇO/KG" e, ao gravar, a tela baixa a listagem para faturamento (colunas A–I
da planilha "Listagem para faturamento MOD"): uma linha por OP do COP; vr.unit = PREÇO/KG × TX.C.FIXO (1,4) × kg ÷
peças; R$ TOTAL = vr.unit × peças. A taxa fica na T23 e o SA guarda a do dia em que o PREÇO/KG foi gravado.
O PREÇO/KG só pode ser gravado depois do código do SA."""
import io

import pytest

from tests.fluxo_util import catalogo_e_lotes, criar_usuarios, entrar, mega_falso
from tests.test_v316_precificador_nf import _cop_fechado

pytest.importorskip("fastapi")
openpyxl = pytest.importorskip("openpyxl")


@pytest.fixture()
def amb(client):
    u = criar_usuarios(client)
    ids = catalogo_e_lotes()
    fab = mega_falso()
    yield client, u, ids, fab
    fab.definir(None)


def _planilha(r):
    assert r.status_code == 200, r.text
    return openpyxl.load_workbook(io.BytesIO(r.content)).active


def test_listagem_do_cop_com_taxa_de_custo_fixo(amb):
    client, u, ids, _ = amb
    _, sa = _cop_fechado(client, u, ids, numero=804)   # 12 peças, 85 kg

    # o PREÇO/KG só depois do código do SA
    h = entrar(client, u["itu"])
    client.post(f"/api/sas/{sa['id']}/codigo", json={"sa_codigo": 50104}, headers=h)
    # Financeiro (Bruna) grava o PREÇO/KG; o SA guarda a taxa e o valor por peça já vem com ela
    h = entrar(client, u["financeiro"])
    r = client.patch(f"/api/sas/{sa['id']}", json={"rs_kg": 42.5}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["tx_custo_fixo"] == 1.4
    assert r.json()["valor_precificador"] == pytest.approx(round(42.5 * 1.4 * 85 / 12, 2))

    r = client.get("/api/exportar/listagem-faturamento.xlsx", params={"sa": sa["id"]})
    assert "listagem_faturamento_COP_804_" in r.headers["content-disposition"]
    ws = _planilha(r)
    assert [c.value for c in ws[1]] == [None, "cod.Mega Semi Acabado", "descrição ", "OP nº", "qtde(pç)", "NCM", "kg",
                                        "vr.unit", "R$ TOTAL "]
    a, b, _c, d, e, _f, g, hh, i = (c.value for c in ws[2])
    assert (a, b, d, e, g) == (1, 50104, sa["op"], 12, 85)
    assert hh == pytest.approx(42.5 * 1.4 * 85 / 12)          # sem arredondar, como a planilha
    assert i == "=H2*E2"
    assert [ws["F3"].value, ws["G3"].value, ws["H3"].value, ws["I3"].value] == ["PESO TOTAL", "=SUM(G2:G2)",
                                                                               "VR.TOTAL", "=SUM(I2:I2)"]
    assert ws["C4"].value.startswith("ATENÇÃO: UNIDADE É PEÇA")
    assert ws["H2"].number_format == '"R$"\\ #,##0.00'


def test_listagem_sem_codigo_e_sem_preco_deixa_em_branco(amb):
    client, u, ids, _ = amb
    _, sa = _cop_fechado(client, u, ids, numero=805)
    entrar(client, u["financeiro"])
    ws = _planilha(client.get("/api/exportar/listagem-faturamento.xlsx", params={"sa": sa["id"]}))
    # a sugestão do código não vai para a listagem; sem PREÇO/KG, vr.unit e R$ TOTAL em branco
    assert ws["D2"].value == sa["op"] and ws["B2"].value is None and ws["H2"].value is None and ws["I2"].value is None


def test_listagem_de_sa_inexistente_da_404(amb):
    client, u, _, _ = amb
    entrar(client, u["financeiro"])
    assert client.get("/api/exportar/listagem-faturamento.xlsx", params={"sa": 999999}).status_code == 404
