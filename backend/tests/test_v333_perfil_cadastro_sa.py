"""Spec v3.27 (Eduardo, 2026-12-07): só a Amanda (perfil Cadastro de SA) e o Admin gravam o código do SA; com ele
gravado, o PREÇO/KG libera para a Bruna (Financeiro), que recebe o aviso. Estoque Itu e Análise não gravam
nenhum dos dois."""
import pytest

from tests.fluxo_util import catalogo_e_lotes, criar_usuarios, entrar, mega_falso
from tests.test_v321_perfil_financeiro import _cop_fechado

pytest.importorskip("fastapi")


@pytest.fixture()
def amb(client):
    u = criar_usuarios(client)
    ids = catalogo_e_lotes()
    fab = mega_falso()
    yield client, u, ids
    fab.definir(None)


def _avisos(client, tipo: str) -> list[dict]:
    return [a for a in client.get("/api/notificacoes").json()["itens"] if a["tipo"] == tipo]


def test_so_a_amanda_grava_o_codigo_e_so_depois_a_bruna_grava_o_preco(amb):
    client, u, ids = amb
    cop = _cop_fechado(client, u, ids)
    entrar(client, u["sa"])
    sa = client.get("/api/sas").json()["itens"][0]
    url = f"/api/sas/{sa['id']}"

    # Estoque Itu e Análise não gravam o código: a Bruna continua travada e sem aviso
    for perfil in ("itu", "analise", "financeiro", "rj"):
        h = entrar(client, u[perfil])
        assert client.post(f"{url}/codigo", json={"sa_codigo": 50301}, headers=h).status_code == 403, perfil
    h = entrar(client, u["financeiro"])
    assert client.patch(url, json={"rs_kg": 42.5}, headers=h).status_code == 400
    assert not _avisos(client, "SA_AGUARDANDO_PRECIFICADOR")

    # a Amanda é avisada do COP fechado, vê a pendência no Painel e grava o código
    h = entrar(client, u["sa"])
    assert _avisos(client, "COP_FECHADO")[0]["link"] == f"/sa?cop={cop['numero']}"
    grupos = client.get("/api/painel/pendencias").json()["grupos"]
    assert set(grupos) == {"CADASTRO_SA"}
    card = grupos["CADASTRO_SA"][0]
    assert card["codigo"] == "SA_SEM_CODIGO" and card["quantidade"] == 1 and card["itens"][0]["cop"] == cop["numero"]
    assert client.patch(url, json={"rs_kg": 42.5}, headers=h).status_code == 403          # o valor é da Bruna
    assert client.post(f"{url}/codigo", json={"sa_codigo": 50301}, headers=h).status_code == 200
    assert client.get("/api/painel/pendencias").json()["grupos"]["CADASTRO_SA"][0]["quantidade"] == 0

    # com o código gravado, Itu, Análise e Amanda continuam sem gravar o PREÇO/KG
    for perfil in ("itu", "analise", "sa", "rj"):
        h = entrar(client, u[perfil])
        assert client.patch(url, json={"rs_kg": 42.5}, headers=h).status_code == 403, perfil
    h = entrar(client, u["itu"])
    assert client.patch(url, json={"pedido": "9-1"}, headers=h).json()["pedido"] == "9-1"  # os outros dados, sim

    # a Bruna recebe o aviso e grava
    h = entrar(client, u["financeiro"])
    assert len(_avisos(client, "SA_AGUARDANDO_PRECIFICADOR")) == 1
    assert client.patch(url, json={"rs_kg": 42.5}, headers=h).json()["rs_kg"] == 42.5


def test_amanda_consulta_o_resto_sem_alterar(amb):
    client, u, ids = amb
    cop = _cop_fechado(client, u, ids)
    h = entrar(client, u["sa"])
    for url in ("/api/lotes", "/api/solicitacoes", f"/api/cops/{cop['id']}", "/api/entradas-nf",
                "/api/exportar/sas.xlsx"):
        assert client.get(url).status_code == 200, url
    for url in ("/api/solicitacoes/validar", "/api/sas/preparar", "/api/sas/nf", "/api/cops",
                f"/api/lotes/{ids['l33']}/destinacoes"):
        assert client.post(url, json={}, headers=h).status_code == 403, url


def test_corte_em_itu_de_lote_rj_avisa_a_amanda(amb):
    from app.core.db import SessionLocal
    from app.models import Lote
    client, u, ids = amb
    with SessionLocal() as db:
        db.get(Lote, ids["l33b"]).local_fisico = "ITU"
        db.commit()
    h = entrar(client, u["itu"])
    corpo = {"op": 100592, "lote_id": ids["l33b"], "pecas": 12, "consumo_kg": 84, "sobra_kg": 314, "peso_usado_kg": 400,
             "sobra_na_bitola": True}
    v = client.post("/api/cortes-itu/validar", json=corpo, headers=h).json()
    corpo["confirmacoes"] = {o["codigo"]: "Teste" for o in v["ocorrencias"] if o["nivel"] == "CIENCIA"}
    r = client.post("/api/cortes-itu", json=corpo, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["sa_id"]
    entrar(client, u["sa"])
    assert "100592" in _avisos(client, "SA_AGUARDANDO_CODIGO")[0]["texto"]
