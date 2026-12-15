"""Bruna, 2026-12-15: SA do corte em Itu saía sem contêiner (lote RJ em Itu da carga, origem não identificada).

O SA pega o contêiner do lote ou do primeiro ancestral que tiver; e, quando o Estoque Itu faz "Atribuir origem" (T05)
no lote, os SAs dele que estavam sem contêiner passam a ter."""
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


def _lotes_sem_origem(ids) -> tuple[int, int]:
    """Lote RJ em Itu da carga sem contêiner e um filho dele criado antes de a origem ser atribuída."""
    from app.core.db import SessionLocal
    from app.models import Lote
    from app.services import movimentos as mov
    with SessionLocal() as db:
        item = db.get(Lote, ids["l33"]).item
        pai = mov.criar_lote(db, item=item, planta_fiscal="RJ", local_fisico="ITU", peso_inicial_kg=500,
                             origem_identificada=False)
        mov.lancar(db, pai, "SALDO_INICIAL", 500, usuario_id=None)
        filho = mov.criar_lote(db, item=item, planta_fiscal="RJ", local_fisico="ITU", tipo="SOBRA", pai=pai,
                               peso_inicial_kg=80)
        mov.lancar(db, filho, "SALDO_INICIAL", 80, usuario_id=None)
        db.commit()
        assert pai.conteiner_id is None and filho.conteiner_id is None and not filho.origem_identificada
        return pai.id, filho.id


def _cortar(client, h, lote_id: int, op: int) -> int:
    corpo = {"op": op, "lote_id": lote_id, "consumo_kg": 50, "sobra_kg": 0, "pecas": 2, "peso_usado_kg": 50}
    v = client.post("/api/cortes-itu/validar", json=corpo, headers=h).json()
    corpo["confirmacoes"] = {o["codigo"]: "Teste" for o in v["ocorrencias"]}
    r = client.post("/api/cortes-itu", json=corpo, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["sa_id"]


def test_sa_do_corte_itu_recebe_conteiner_ao_atribuir_origem(amb):
    client, u, ids, _ = amb
    pai, filho = _lotes_sem_origem(ids)
    h = entrar(client, u["itu"])
    sa_id = _cortar(client, h, pai, 100508)
    sa = client.get(f"/api/sas/{sa_id}", headers=h).json()
    assert sa["origem"] == "CORTE_ITU" and sa["conteiner"] is None
    assert sa["lote_sem_origem"] is True and sa["lote_codigo"] == client.get(f"/api/lotes/{pai}").json()["codigo"]

    r = client.post(f"/api/lotes/{pai}/atribuir-origem", headers=h,
                    json={"conteiner": "ch33k", "justificativa": "Etiqueta achada na barra"})
    assert r.status_code == 200, r.text
    sa = client.get(f"/api/sas/{sa_id}", headers=h).json()
    assert sa["conteiner"] == "CH33K" and sa["lote_sem_origem"] is False

    # o filho nasceu antes da atribuição (sem contêiner): o SA do corte dele pega o contêiner do pai
    sa2 = client.get(f"/api/sas/{_cortar(client, h, filho, 100592)}", headers=h).json()
    assert sa2["conteiner"] == "CH33K"
