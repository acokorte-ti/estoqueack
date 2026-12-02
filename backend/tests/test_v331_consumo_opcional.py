"""Eduardo, 2026-12-02: o "Consumo da OP (kg, balança)" do corte em Itu (aba de corte do Pedir corte) não é mais
obrigatório. Em branco, o consumo da OP é o peso previsto; sem peso previsto, continua obrigatório.

Dados fictícios (OP 100508 e lotes do fluxo_util)."""
from __future__ import annotations

import pytest

from tests.fluxo_util import catalogo_e_lotes, criar_usuarios, entrar, mega_falso
from tests.test_v328_corte_itu_corpo_da_tela import _corpo_da_tela, _lote_rj_em_itu

pytest.importorskip("fastapi")


@pytest.fixture()
def amb(client):
    u = criar_usuarios(client)
    ids = catalogo_e_lotes()
    fab = mega_falso()
    yield client, u, ids, fab
    fab.definir(None)


@pytest.mark.parametrize("origem", ["RJ_EM_ITU", "ESTOQUE_MEGA"])
def test_consumo_em_branco_vale_o_previsto(amb, origem):
    client, u, ids, _ = amb
    lote_id = _lote_rj_em_itu() if origem == "RJ_EM_ITU" else ids["lmega"]
    h = entrar(client, u["itu"])
    corpo = _corpo_da_tela(lote_id, consumo_kg=None, previsto_kg=42.5)
    v = client.post("/api/cortes-itu/validar", json=corpo, headers=h)
    assert v.status_code == 200, v.text
    assert v.json()["resultado"]["consumo_kg"] == 42.5 and v.json()["resultado"]["consumo_pelo_previsto"] is True
    assert v.json()["resultado"]["frase"].startswith("Consumo da OP sem pesagem: vale o peso previsto, 42,5 kg.")
    assert all(o["codigo"] not in ("CONSUMO_OBRIGATORIO", "PESO_INVALIDO", "EXCESSO_TOLERANCIA", "FALTA_TOLERANCIA")
               for o in v.json()["ocorrencias"])
    conf = {o["codigo"]: "teste" for o in v.json()["ocorrencias"] if o["nivel"] != "ERRO"}
    r = client.post("/api/cortes-itu", json={**corpo, "confirmacoes": conf}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["consumo_kg"] == 42.5
    consumo = [m for m in client.get(f"/api/lotes/{lote_id}/movimentos").json()["itens"] if m["tipo"] == "CONSUMO_OP"]
    assert consumo[-1]["kg"] == pytest.approx(-42.5)


def test_sem_consumo_e_sem_previsto_continua_obrigatorio(amb):
    client, u, ids, _ = amb
    h = entrar(client, u["itu"])
    v = client.post("/api/cortes-itu/validar", json=_corpo_da_tela(ids["lmega"], consumo_kg=None), headers=h)
    assert v.status_code == 200, v.text
    assert [o["nivel"] for o in v.json()["ocorrencias"] if o["codigo"] == "CONSUMO_OBRIGATORIO"] == ["ERRO"]
    r = client.post("/api/cortes-itu", json=_corpo_da_tela(ids["lmega"], consumo_kg=None), headers=h)
    assert r.status_code == 409


def test_consumo_pesado_continua_valendo_e_conferindo_a_tolerancia(amb):
    client, u, ids, _ = amb
    h = entrar(client, u["itu"])
    v = client.post("/api/cortes-itu/validar", json=_corpo_da_tela(ids["lmega"], consumo_kg=60, previsto_kg=42.5),
                    headers=h)
    assert v.json()["resultado"]["consumo_kg"] == 60 and v.json()["resultado"]["consumo_pelo_previsto"] is False
    assert any(o["codigo"] == "EXCESSO_TOLERANCIA" for o in v.json()["ocorrencias"])
