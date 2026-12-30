"""Spec v3.40 T07 (Eduardo, 2026-12-30): lote com faixa de comprimento na descrição ('9,5x300x2000-6000') tem barras
até o maior valor. Antes o sistema lia só o menor e escondia o lote de toda peça mais comprida que ele."""
import pytest

from tests.fluxo_util import corpo_solicitacao, criar_usuarios, entrar, mega_falso

pytest.importorskip("fastapi")

AVISO = "O lote tem barras de 2000 a 6000 mm: confira se há barra maior que a peça (3100 mm)."


@pytest.fixture()
def amb(client):
    u = criar_usuarios(client)
    from app.core.db import SessionLocal
    from app.models import Conteiner, ItemMP, Liga
    from app.services import movimentos as mov
    ids = {}
    with SessionLocal() as db:
        ligas = {c: Liga(codigo=c, nome=c, densidade=7.85, apelidos=[]) for c in ("A8", "A8MOD")}
        ct = Conteiner(codigo="CH77FX")
        db.add_all([*ligas.values(), ct])
        db.flush()
        for nome, liga, desc in (("faixa", "A8MOD", "A8 MOD 9,5x300x2000-6000"), ("curto", "A8", "A8 9,5x300x2000"),
                                 ("faixa_curta", "A8", "A8 9,5x300x1500-3100"),
                                 ("multiplo", "A8", "A8 9,5x300x1110 Múltiplo")):
            item = ItemMP(descricao=desc, liga_id=ligas[liga].id, formato="RETANGULAR", espessura=9.5, largura=300)
            db.add(item)
            db.flush()
            lote = mov.criar_lote(db, item=item, planta_fiscal="RJ", local_fisico="RJ", conteiner_id=ct.id,
                                  peso_inicial_kg=800)
            mov.lancar(db, lote, "SALDO_INICIAL", 800, usuario_id=None)
            ids[nome] = lote.id
        db.commit()
    fab = mega_falso()
    yield client, u, ids
    fab.definir(None)


def _busca(client, comprimento):
    r = client.get("/api/lotes/compativeis", params={"liga": "A8", "espessura": 6.35, "largura": 95,
                                                     "comprimento": comprimento, "quantidade": 1}).json()
    return {i["id"]: i for i in r["itens"]}, r["grupos"]


def test_faixa_de_comprimento_le_o_menor_e_o_maior():
    from app.domain.medidas import faixa_comprimento
    assert faixa_comprimento("A8 MOD 9,5x300x2000-6000", "RETANGULAR") == (2000, 6000)
    assert faixa_comprimento("S-600 4,50X800X2000~2500MM", "RETANGULAR") == (2000, 2500)
    assert faixa_comprimento("H13 21X203X2810-4035/3070-4330", "RETANGULAR") == (2810, 4330)
    assert faixa_comprimento("CR12MoV Ø140x4545-4621", "REDONDO") == (4545, 4621)
    assert faixa_comprimento("H13 50X410-460X2210-5505", "RETANGULAR") == (2210, 5505)   # faixa na largura não conta
    assert faixa_comprimento("H13 70x610x3905", "RETANGULAR") is None
    assert faixa_comprimento("H13 70x610", "RETANGULAR") is None


def test_lote_com_faixa_aparece_para_peca_mais_comprida_que_o_menor(amb):
    client, u, ids = amb
    entrar(client, u["itu"])
    achou, grupos = _busca(client, 3100)
    assert set(achou) == {ids["faixa"], ids["multiplo"]}      # curto (2000) e faixa até 3100 (igual) ficam fora
    assert achou[ids["faixa"]]["aviso_medida"] == AVISO and achou[ids["faixa"]]["variacao_mod"] is True
    assert "A8MOD" in {g["liga"] for g in grupos}
    # peça que cabe em qualquer barra: sem aviso; peça maior que todas: não aparece
    assert _busca(client, 1900)[0][ids["faixa"]]["aviso_medida"] is None
    assert ids["faixa"] not in _busca(client, 6000)[0]


def test_pedido_com_lote_em_faixa_so_avisa(amb):
    client, u, ids = amb
    h = entrar(client, u["itu"])

    def ocorrencias(comprimento):
        c = corpo_solicitacao(ids["faixa"], liga="A8")
        c["medida"] = {"formato": "RETANGULAR", "espessura": 6.35, "largura": 95, "comprimento": comprimento}
        r = client.post("/api/solicitacoes/validar", headers=h, json=c)
        return {o["codigo"]: (o["nivel"], o["mensagem"]) for o in r.json()["ocorrencias"]}
    oc = ocorrencias(3100)
    assert "COMPRIMENTO_MENOR_QUE_PECA" not in oc and oc["COMPRIMENTO_EM_FAIXA"] == ("ALERTA", AVISO)
    assert "COMPRIMENTO_EM_FAIXA" not in ocorrencias(1900)
    oc = ocorrencias(6000)
    assert oc["COMPRIMENTO_MENOR_QUE_PECA"][0] == "ERRO" and "COMPRIMENTO_EM_FAIXA" not in oc
