"""Corte em Itu (2026-12-01): sem sobra fora da bitola a tela manda `conferi_regra_reto: null` (a caixa "Conferi a
regra do RETO" nem aparece). A API recusava com 422 ("Confira o campo conferi_regra_reto") e nenhum corte em Itu sem
sobra fora da bitola gravava, nem de lote RJ em Itu nem do Estoque Mega. null vale como caixa não marcada.

Dados fictícios (OP 100508 e lotes do fluxo_util)."""
from __future__ import annotations

import pytest

from tests.fluxo_util import catalogo_e_lotes, criar_usuarios, entrar, mega_falso

pytest.importorskip("fastapi")


@pytest.fixture()
def amb(client):
    u = criar_usuarios(client)
    ids = catalogo_e_lotes()
    fab = mega_falso()
    yield client, u, ids, fab
    fab.definir(None)


def _corpo_da_tela(lote_id, **kw):
    """Mesmo corpo que o LancamentoCorteItu.tsx monta sem sobra fora da bitola."""
    return {"op": 100508, "lote_id": lote_id, "consumo_kg": 50, "sobra_kg": 0, "sobra_na_bitola": True, "pecas": None,
            "peso_usado_kg": None, "previsto_kg": None, "data_corte": None, "observacao": None, "op_manual": None,
            "consumo_misto": False, "sobra_espessura_mm": None, "sobra_largura_mm": None, "sobra_vai_para_reto": None,
            "sobra_diametro_mm": None, "conferi_regra_reto": None, "confirmacoes": {}, **kw}


def _lote_rj_em_itu(reto: bool = False) -> int:
    from app.core.db import SessionLocal
    from app.models import ItemMP, Liga
    from app.services import movimentos as mov
    with SessionLocal() as db:
        h13 = db.query(Liga).filter_by(codigo="H13").one()
        it = (ItemMP(descricao="H13 RETO", liga_id=h13.id, formato="RETO") if reto
              else ItemMP(descricao="H13 Ø120", liga_id=h13.id, formato="REDONDO", diametro=120))
        db.add(it)
        db.flush()
        lote = mov.criar_lote(db, item=it, planta_fiscal="RJ", local_fisico="ITU", peso_inicial_kg=300)
        mov.lancar(db, lote, "ENTRADA", 300, usuario_id=None)
        db.commit()
        return lote.id


@pytest.mark.parametrize("origem", ["RJ_EM_ITU", "ESTOQUE_MEGA"])
def test_conferi_regra_reto_nulo_vale_como_nao_marcada(amb, origem):
    client, u, ids, _ = amb
    lote_id = _lote_rj_em_itu() if origem == "RJ_EM_ITU" else ids["lmega"]
    h = entrar(client, u["itu"])
    v = client.post("/api/cortes-itu/validar", json=_corpo_da_tela(lote_id), headers=h)
    assert v.status_code == 200, v.text
    assert v.json()["resultado"]["regra_reto"] is None
    assert all(not o["codigo"].startswith("REGRA_RETO") for o in v.json()["ocorrencias"])
    conf = {o["codigo"]: "teste" for o in v.json()["ocorrencias"] if o["nivel"] != "ERRO"}
    r = client.post("/api/cortes-itu", json=_corpo_da_tela(lote_id, confirmacoes=conf), headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["consumo_kg"] == 50


def test_reto_rj_em_itu_sem_previsto_por_peca_grava(amb):
    """2026-12-14 (Pedir corte com RETO RJ em Itu): o RETO não tem previsto por peça e a tela mandava previsto_kg 0;
    a API recusava com 422 "Confira o campo previsto_kg". 0 vale como sem previsto."""
    client, u, _, _ = amb
    lote_id = _lote_rj_em_itu(reto=True)
    h = entrar(client, u["itu"])
    corpo = _corpo_da_tela(lote_id, pecas=1, previsto_kg=0, consumo_kg=40, peso_usado_kg=45)
    v = client.post("/api/cortes-itu/validar", json=corpo, headers=h)
    assert v.status_code == 200, v.text
    assert not v.json()["resultado"].get("previsto_kg")
    conf = {o["codigo"]: "teste" for o in v.json()["ocorrencias"] if o["nivel"] != "ERRO"}
    r = client.post("/api/cortes-itu", json={**corpo, "confirmacoes": conf}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["consumo_kg"] == 40
    # previsto negativo continua recusado
    assert client.post("/api/cortes-itu/validar", json={**corpo, "previsto_kg": -1}, headers=h).status_code == 422


def test_sobra_fora_da_bitola_com_caixa_nula_continua_exigindo_a_conferencia(amb):
    client, u, ids, _ = amb
    h = entrar(client, u["itu"])
    corpo = _corpo_da_tela(ids["lmega"], sobra_kg=12, sobra_na_bitola=False, sobra_espessura_mm=40,
                           sobra_largura_mm=180)
    v = client.post("/api/cortes-itu/validar", json=corpo, headers=h)
    assert v.status_code == 200, v.text
    assert any(o["codigo"] == "REGRA_RETO_NAO_CONFERIDA" for o in v.json()["ocorrencias"])
