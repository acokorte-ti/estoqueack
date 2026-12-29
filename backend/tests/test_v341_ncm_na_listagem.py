"""Eduardo, 2026-12-29: a listagem para faturamento saiu sem NCM nos SAs de código novo. O NCM só vinha do histórico
do item ou da entrada da carga no Mega, que acontece depois da NF. Agora vem do cadastro do produto assim que o
código do SA é gravado (ou na verificação seguinte, se o produto ainda não estava completo no Mega)."""
import io
from datetime import date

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


def _no_mega(fab, codigo, ncm=None, ipi=None, entrada=0.0):
    from app.integrations.mega.gateway import SituacaoSa
    fab.obter().situacoes_sa[codigo] = SituacaoSa(codigo, True, f"SA PECA {codigo} - CÓD.777", True, date.today(),
                                                  entrada, None, ncm, ipi)


def _gravar_codigo(client, h, sa, codigo):
    v = client.post(f"/api/sas/{sa['id']}/codigo/validar", json={"sa_codigo": codigo}, headers=h).json()
    r = client.post(f"/api/sas/{sa['id']}/codigo", json={
        "sa_codigo": codigo, "confirmacoes": {o["codigo"]: "Teste" for o in v["ocorrencias"]}}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def _verificar():
    from app.core.db import SessionLocal
    from app.services import sync_mega
    with SessionLocal() as db:
        assert sync_mega.verificar_sas(db).situacao == "OK"


def test_codigo_novo_sai_na_listagem_com_o_ncm_do_mega_antes_da_carga(amb):
    client, u, ids, fab = amb
    _, sa = _cop_fechado(client, u, ids, numero=811)
    assert sa["ncm"] is None                       # item sem histórico
    _no_mega(fab, 50111, "84669490", 0.0)          # cadastrado, sem entrada da carga
    h = entrar(client, u["sa"])
    j = _gravar_codigo(client, h, sa, 50111)
    assert (j["situacao"], j["ncm"], j["ipi"]) == ("AGUARDANDO_MEGA", "84669490", "0")

    entrar(client, u["financeiro"])
    r = client.get("/api/exportar/listagem-faturamento.xlsx", params={"sa": sa["id"]})
    assert r.status_code == 200, r.text
    assert openpyxl.load_workbook(io.BytesIO(r.content)).active["F2"].value == "84669490"


def test_ncm_que_faltava_no_mega_entra_na_verificacao_seguinte(amb):
    client, u, ids, fab = amb
    _, sa = _cop_fechado(client, u, ids, numero=812)
    _no_mega(fab, 50112)                           # produto ainda sem NCM
    h = entrar(client, u["sa"])
    assert _gravar_codigo(client, h, sa, 50112)["ncm"] is None
    _no_mega(fab, 50112, "84669490", 5.2)
    _verificar()
    j = client.get(f"/api/sas/{sa['id']}").json()
    assert (j["situacao"], j["ncm"], j["ipi"]) == ("AGUARDANDO_MEGA", "84669490", "0.052")


def test_codigo_corrigido_troca_o_ncm_que_veio_do_mega(amb):
    client, u, ids, fab = amb
    _, sa = _cop_fechado(client, u, ids, numero=813)
    _no_mega(fab, 50113, "84669490", 0.0)
    _no_mega(fab, 50114, "82089000", 5.2)
    h = entrar(client, u["sa"])
    _gravar_codigo(client, h, sa, 50113)
    j = _gravar_codigo(client, h, sa, 50114)
    assert (j["ncm"], j["ipi"]) == ("82089000", "0.052")
    # código que o Mega ainda não tem: o NCM do anterior não fica
    j = _gravar_codigo(client, h, sa, 50115)
    assert (j["ncm"], j["ipi"]) == (None, None)


def test_ncm_digitado_nao_e_trocado_pelo_do_mega(amb):
    client, u, ids, fab = amb
    _, sa = _cop_fechado(client, u, ids, numero=814)
    h = entrar(client, u["admin"])
    r = client.patch(f"/api/sas/{sa['id']}", json={"ncm": "73269090"}, headers=h)
    assert r.status_code == 200, r.text
    _no_mega(fab, 50116, "84669490", 0.0)
    assert _gravar_codigo(client, h, sa, 50116)["ncm"] == "73269090"
    _verificar()
    assert client.get(f"/api/sas/{sa['id']}").json()["ncm"] == "73269090"


def test_preco_gravado_durante_a_leitura_do_mega_nao_se_perde(amb, monkeypatch):
    """A verificação lê o Mega sem travar a linha: o PREÇO/KG gravado nesse meio-tempo (com a taxa) tem de ficar."""
    from app.core.db import SessionLocal
    from app.models import CadastroSa
    client, u, ids, fab = amb
    _, sa = _cop_fechado(client, u, ids, numero=815)
    _no_mega(fab, 50117)
    h = entrar(client, u["sa"])
    _gravar_codigo(client, h, sa, 50117)
    _no_mega(fab, 50117, "84669490", 0.0)
    g = fab.obter()
    ler = g.situacao_sa

    def ler_devagar(codigo, desde):
        st = ler(codigo, desde)
        with SessionLocal() as outra:
            x = outra.get(CadastroSa, sa["id"])
            x.rs_kg, x.dados_extra = 42.5, {**(x.dados_extra or {}), "tx_custo_fixo": 1.4}
            outra.commit()
        return st

    monkeypatch.setattr(g, "situacao_sa", ler_devagar)
    h = entrar(client, u["itu"])
    r = client.post("/api/sas/verificar", json={"ids": [sa["id"]]}, headers=h)
    assert r.status_code == 200 and r.json()["erro"] is None, r.text
    j = client.get(f"/api/sas/{sa['id']}").json()
    assert (j["ncm"], j["rs_kg"], j["tx_custo_fixo"]) == ("84669490", 42.5, 1.4)
