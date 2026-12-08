"""Spec v3.28 (Eduardo, 2026-12-08), T09: o RJ marca "Em processo" no que já passou para a produção e pode desmarcar.
É só um controle do RJ: não muda a situação nem a reserva."""
import pytest

from tests.fluxo_util import catalogo_e_lotes, corpo_solicitacao, criar_usuarios, entrar, mega_falso

pytest.importorskip("fastapi")


@pytest.fixture()
def amb(client):
    u = criar_usuarios(client)
    ids = catalogo_e_lotes()
    fab = mega_falso()
    yield client, u, ids
    fab.definir(None)


def _enviar(client, u, ids) -> str:
    h = entrar(client, u["itu"])
    r = client.post("/api/solicitacoes", json=corpo_solicitacao(ids["l33"]), headers=h)
    assert r.status_code == 201, r.text
    return f"/api/solicitacoes/{r.json()['solicitacoes'][0]['id']}"


def _marcar(client, url, h, valor=True):
    return client.post(f"{url}/em-processo", json={"em_processo": valor}, headers=h)


def _na_fila(client) -> list[bool]:
    return [s["em_processo"] for s in client.get("/api/fila-rj").json()]


def test_marca_e_desmarca_sem_mudar_o_pedido(amb):
    client, u, ids = amb
    url = _enviar(client, u, ids)
    h = entrar(client, u["rj"])
    antes = client.get(url).json()
    assert _na_fila(client) == [False]
    r = _marcar(client, url, h)
    assert r.status_code == 200 and r.json()["em_processo"] is True
    assert _marcar(client, url, h).status_code == 200                       # repetir não dá erro
    depois = client.get(url).json()
    assert {**depois, "em_processo": False} == antes                        # situação, reserva e prazo iguais
    entrar(client, u["itu"])
    assert _na_fila(client) == [True]                                       # Itu vê, mas não marca (matriz de perfis)
    h = entrar(client, u["rj"])
    assert _marcar(client, url, h, False).json()["em_processo"] is False
    assert _na_fila(client) == [False]

    from app.core.db import SessionLocal
    from app.models import Auditoria
    with SessionLocal() as db:                                              # uma linha por mudança de verdade
        n = [a.depois["em_processo"] for a in db.query(Auditoria).filter_by(acao="SOLICITACAO_EM_PROCESSO")
             .order_by(Auditoria.id)]
    assert n == [True, False]


def test_depois_do_corte_nao_marca_nem_desmarca(amb):
    client, u, ids = amb
    url = _enviar(client, u, ids)
    h = entrar(client, u["rj"])
    r = client.post(f"{url}/corte", headers=h, json={"linhas": [{"lote_id": ids["l33"], "pecas": 4,
                                                                 "peso_real_kg": 27.5}]})
    assert r.json()["situacao"] == "CORTADA_PARCIAL"
    assert _marcar(client, url, h).status_code == 400


def test_lote_ou_op_trocados_voltam_a_pendente(amb):
    client, u, ids = amb
    url = _enviar(client, u, ids)
    h = entrar(client, u["rj"])
    _marcar(client, url, h)
    client.post(f"{url}/material-insuficiente", headers=h, json={"observacao": "Sem material"})
    h = entrar(client, u["itu"])
    r = client.post(f"{url}/trocar-lote", headers=h, json={"lote_id": ids["l33b"]})
    assert r.status_code == 200 and r.json()["em_processo"] is False, r.text

    h = entrar(client, u["rj"])
    _marcar(client, url, h)
    h = entrar(client, u["itu"])
    r = client.post(f"{url}/trocar-op", headers=h, json={"op": 100508, "justificativa": "OP errada"})
    assert r.status_code == 200 and r.json()["em_processo"] is False, r.text
