"""T14 "Buscar no Mega" (spec v3.29, contrato §7): SAs do cadastro do Mega pela descrição, os do item primeiro.
Formatos da descrição mapeados no Mega em 2026-12-10 (códigos aqui são fictícios)."""
import re
from datetime import date

import pytest

from app.integrations.mega import consultas
from app.services.sas import item_da_descricao
from tests.fluxo_util import criar_usuarios, entrar

pytest.importorskip("fastapi")

FORMATOS = ["SA PECA 30X100X250MM - CÓD.777", "SA PECA 30X100X250MM -CÓD. 777", "SA PECA 30X100MM-COD.777",
            "SA PECA 30X100MM - CÓD 777", "SA PECA 30X100MM CÓD777", "SA PECA 30X100MM - CÓD..777",
            "SA PECA 30X100MM - CÓS.777", "SA ROLO 109X20X84MM - 777", "SA PECA 30X100MM - CÓD.777 INATIVO",
            "sa peca 30x100mm - cód.0777"]


@pytest.mark.parametrize("descricao", FORMATOS)
def test_item_lido_da_descricao_em_todos_os_formatos(descricao):
    assert item_da_descricao(descricao) == 777
    # a mesma regra no ORDER BY do Oracle põe esses SAs na frente
    assert re.search(consultas.padrao_item_sa("777"), descricao.upper())


@pytest.mark.parametrize("descricao", ["SA FACA", "SA FACA PICADOR 12,7X127X609,6MM", "SA PECA - CÓD.17770",
                                       "SA PECA 7770X10MM - CÓD.888"])
def test_descricao_de_outro_item_nao_conta(descricao):
    assert item_da_descricao(descricao) != 777
    assert not re.search(consultas.padrao_item_sa("777"), descricao.upper())


def test_texto_da_busca_e_escapado():
    assert consultas.like_contem(" 10%_x ") == "%10\\%\\_X%"
    assert consultas.padrao_item_sa("A8 MOD") is None
    assert "ESCAPE" in consultas.BUSCAR_SA and ":padrao_item" in consultas.BUSCAR_SA


@pytest.fixture()
def amb(client):
    from app.integrations.mega import fabrica
    from app.integrations.mega.gateway import MegaFalso, SemiAcabado
    u = criar_usuarios(client)
    sas = [SemiAcabado(50001, "SA PECA 30X100X250MM - CÓD.777 INATIVO", date(2016, 8, 2)),
           SemiAcabado(50009, "SA BLOCO 7770X10MM - CÓD.888", date(2026, 11, 1)),
           SemiAcabado(50003, "SA PECA 30X100X250MM - CÓD. 777", date(2026, 3, 24)),
           SemiAcabado(50004, "SA PECA SEM CODIGO", None),
           SemiAcabado(50010, "PECA 777 (não é SA)", date(2026, 12, 1))]
    fabrica.definir(MegaFalso(sas=sas))
    yield client, u
    fabrica.definir(None)


def test_busca_pelo_item_traz_os_sas_do_item_primeiro(amb):
    client, u = amb
    entrar(client, u["sa"])
    r = client.get("/api/mega/sas", params={"texto": " 777 "})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["limite"] == 50
    assert [i["codigo"] for i in j["itens"]] == [50003, 50001, 50009]      # do item (mais recente 1º), depois o resto
    a, b, c = j["itens"]
    assert a == {"codigo": 50003, "descricao": "SA PECA 30X100X250MM - CÓD. 777", "data_cadastro": "2026-03-24",
                 "ativo": True, "item_codigo": 777}
    assert b["ativo"] is False and b["item_codigo"] == 777
    assert c["item_codigo"] == 888


def test_busca_por_texto_e_qualquer_perfil(amb):
    client, u = amb
    entrar(client, u["rj"])
    j = client.get("/api/mega/sas", params={"texto": "peca 30x100"}).json()
    assert [i["codigo"] for i in j["itens"]] == [50003, 50001]             # mais recente primeiro
    j = client.get("/api/mega/sas", params={"texto": "sem codigo"}).json()
    assert j["itens"] == [{"codigo": 50004, "descricao": "SA PECA SEM CODIGO", "data_cadastro": None,
                           "ativo": True, "item_codigo": None}]


def test_texto_curto_400_e_sem_login_401(amb):
    client, u = amb
    assert client.get("/api/mega/sas", params={"texto": "777"}).status_code == 401
    entrar(client, u["itu"])
    r = client.get("/api/mega/sas", params={"texto": " 7 "})
    assert r.status_code == 400 and "ao menos 2" in r.json()["detail"]


def test_mega_fora_do_ar_503(client):
    from app.integrations.mega import fabrica
    u = criar_usuarios(client)
    fabrica.definir(None)                     # integração desligada no teste
    entrar(client, u["sa"])
    r = client.get("/api/mega/sas", params={"texto": "777"})
    assert r.status_code == 503 and r.json()["pode_digitar"] is True
