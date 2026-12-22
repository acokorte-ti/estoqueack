"""Spec v3.34 T07 (Eduardo, 2026-12-22): o pedido só promete as peças que o lote comporta.

Caso que motivou (medidas e números fictícios): OP com várias peças num lote sem peso para todas; a revisão só avisava
"será consumido por inteiro" e o pedido saía com todas as peças."""
import pytest

from app.domain import regras
from tests.fluxo_util import entrar
from tests.test_ajustes_teste_manual_1117 import _pedido_op50, amb_op50  # noqa: F401  (fixture)


def _validar(client, ids, h, partes, **item):
    corpo = _pedido_op50(ids, partes)
    corpo["itens"][0].update(item)
    v = client.post("/api/solicitacoes/validar", json=corpo, headers=h).json()
    return corpo, v, {o["codigo"]: o for o in v["ocorrencias"]}


def test_pecas_que_cabem():
    assert regras.pecas_que_cabem(232, 34.2, 27.1) == 6
    assert regras.pecas_que_cabem(68.4, 34.2, 27.1) == 2           # exato: não perde a última por arredondamento
    assert regras.pecas_que_cabem(30, 34.2, 27.1) == 1             # fim de lote: cobre a peça acabada
    assert regras.pecas_que_cabem(20, 34.2, 27.1) == 0
    assert regras.pecas_que_cabem(0, 34.2, 0) == 0 and regras.pecas_que_cabem(100, 0) == 0


def test_lote_sem_peso_para_todas_as_pecas_bloqueia_e_diz_quantas_cabem(amb_op50):  # noqa: F811
    client, u, ids = amb_op50
    h = entrar(client, u["itu"])
    # 35 kg ÷ 10,4 kg por peça = 3 peças; as 4 acabadas pesam 33,7 kg (antes passava com o aviso de lote inteiro)
    corpo, v, oc = _validar(client, ids, h, [("fim", 4), ("grande", 46)])
    o = oc["SALDO_INSUFICIENTE"]
    assert o["nivel"] == "ERRO" and "CONSUMO_LOTE_INTEIRO" not in oc
    assert o["dados"]["pecas_cabem"] == 3 and o["dados"]["faltam"] == 1
    assert "comporta só 3 das 4 peças" in o["mensagem"] and "escolha outro lote para a peça que falta" in o["mensagem"]
    assert "comporta só 3 das 4 peças" in v["resultado"]["frase"]
    assert "4 peça(s)" not in v["resultado"]["frase"]              # não promete o que não dá
    assert client.post("/api/solicitacoes", json=corpo, headers=h).status_code == 409


def test_pedido_com_o_que_cabe_e_o_restante_de_outro_lote(amb_op50):  # noqa: F811
    client, u, ids = amb_op50
    h = entrar(client, u["itu"])
    corpo, v, oc = _validar(client, ids, h, [("fim", 3), ("grande", 47)])
    assert not {"SALDO_INSUFICIENTE", "CONSUMO_LOTE_INTEIRO", "PECAS_ABAIXO_OP", "PECAS_ACIMA_OP"} & set(oc)
    corpo["confirmacoes"] = {k: "teste" for k, o in oc.items() if o["nivel"] == "CIENCIA"}
    r = client.post("/api/solicitacoes", json=corpo, headers=h)
    assert r.status_code == 201, r.text
    assert [s["quantidade"] for s in r.json()["solicitacoes"]] == [3, 47]
    livre = client.get(f"/api/lotes/{ids['fim']}").json()["disponivel_kg"]
    assert livre == pytest.approx(35 - v["resultado"]["efeitos"][0]["peso_previsto_kg"], abs=0.01) and livre > 0


def test_so_o_que_cabe_pode_ir_como_pedido_parcial(amb_op50):  # noqa: F811
    client, u, ids = amb_op50
    h = entrar(client, u["itu"])
    _, _, oc = _validar(client, ids, h, [("fim", 3)])
    assert "SALDO_INSUFICIENTE" not in oc and oc["PECAS_ABAIXO_OP"]["nivel"] == "ALERTA"


def test_sobremetal_muda_quantas_cabem(amb_op50):  # noqa: F811
    client, u, ids = amb_op50
    h = entrar(client, u["itu"])
    _, _, oc = _validar(client, ids, h, [("fim", 3), ("grande", 47)], sobremetal_comprimento_mm=40)
    assert oc["SALDO_INSUFICIENTE"]["dados"]["pecas_cabem"] == 2
    _, _, oc = _validar(client, ids, h, [("fim", 5), ("grande", 45)])
    assert "escolha outro lote para as 2 que faltam" in oc["SALDO_INSUFICIENTE"]["mensagem"]


def test_nenhuma_peca_cabe(amb_op50):  # noqa: F811
    client, u, ids = amb_op50
    h = entrar(client, u["itu"])
    _, _, oc = _validar(client, ids, h, [("toco", 2), ("grande", 48)])
    assert "não comporta nenhuma das 2 peças" in oc["SALDO_INSUFICIENTE"]["mensagem"]


def test_peca_inteira_nao_entra_no_limite(amb_op50):  # noqa: F811
    """Trazer peça inteira: a quantidade é de barras; vale a regra de antes (só avisa)."""
    client, u, ids = amb_op50
    h = entrar(client, u["itu"])
    _, _, oc = _validar(client, ids, h, [("fim", 4)], modo="TRAZER_INTEIRA")
    assert "SALDO_INSUFICIENTE" not in oc and "CONSUMO_LOTE_INTEIRO" in oc


def test_compativeis_trazem_bitola_e_densidade_para_a_tela_refazer_a_conta(amb_op50):  # noqa: F811
    client, u, ids = amb_op50
    entrar(client, u["itu"])
    r = client.get("/api/lotes/compativeis?liga=H13&espessura=40&largura=150&comprimento=180&quantidade=50").json()
    i = next(x for x in r["itens"] if x["id"] == ids["fim"])
    assert i["medida_bitola"] == {"espessura": 47, "largura": 153, "diametro": None} and i["densidade"] == 7.8
    por_peca = 47 * 153 * 185 * 7.8e-6
    assert i["peso_previsto_kg"] / 50 == pytest.approx(por_peca, abs=0.001)
