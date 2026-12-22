"""Matriz de todos os caminhos de corte (Eduardo, 2026-12-02: "testes sobre todas as possibilidades de cortes, com
diferentes lotes, mesmos lotes, corte de RJ em Itu, RJ no RJ, trazendo a peça inteira, Itu").

Cada teste percorre o caminho pela API, como as telas fazem, e termina conferindo os invariantes do estoque:
nenhum saldo negativo, saldo de todo lote = soma dos movimentos, nenhum lote do RJ com código do Mega (§1.4),
reserva nunca maior que o saldo e solicitação encerrada sem reserva.

  A   RJ no Rio, cortado no RJ (T07 → T10 → COP → SA → PREÇO/KG → NF → envio → recebimento)
      um lote; tolerância de 5 %; dois lotes no mesmo pedido (bitolas iguais e diferentes, balanceamento das peças);
      mesmo lote para duas OPs; mesmo lote com saldo já reservado; RJ troca/divide o lote no corte; parcial em dois
      COPs; fim de lote (consumir o lote inteiro); estorno do corte e novo corte; entrada por NF (D) e corte
  B   peça inteira trazida para Itu: dentro de 8 %, acima de 8 %, consumo em branco (vale o previsto), abaixo de 20 %;
      sobra na bitola, RETO e lote novo; barra mais leve que a peça; barra maior que o saldo; depois, novo corte
      da mesma barra para a mesma OP e para outra OP (SA normal, P27)
  B2  lote RJ em Itu: sem sobra, sobra na bitola, RETO (E ≤ 50 e E > 50), lote novo, 7 % e 9 % (limite de 8 %),
      consumo em branco; redondo; RETO RJ em Itu cortado para outra OP; mesmo lote para duas OPs com a mesma NF
  C   Estoque Mega: sem sobra, sobra na bitola, RETO (transferência para o código RETO), lote novo (sem
      transferência), 4 % e 6 % (limite de 5 %), consumo em branco; perda acima de 6 %, soma maior que o material,
      material maior que o saldo, medida da sobra, "Conferi a regra do RETO", lote no RJ, data, OP encerrada, reserva
  Misto  parte em Itu (RJ em Itu ou Estoque Mega) + parte no RJ da mesma OP, com e sem a marca de consumo misto

Dados fictícios: OPs 1005xx/1006xx, contêineres CHxxK, códigos 78xxx/5xxxx.
"""
from __future__ import annotations

import io
from datetime import date, timedelta

import pytest

from tests.fluxo_util import catalogo_e_lotes, corpo_solicitacao, criar_usuarios, entrar, mega_falso

pytest.importorskip("fastapi")

JUST = "Teste da matriz de cortes"
PRECO_KG = 42.5


# ================================================================ ambiente

def _lote(db, item, pf, lf, ct, kg):
    from app.services import movimentos as mov
    lote = mov.criar_lote(db, item=item, planta_fiscal=pf, local_fisico=lf, conteiner_id=ct.id if ct else None,
                          peso_inicial_kg=kg)
    mov.lancar(db, lote, "SALDO_INICIAL", kg, usuario_id=None)
    return lote.id


def _mais_lotes(ids: dict) -> dict:
    """Além do fluxo_util: RJ em Itu (33×105, 70×610 e Ø120), RJ no Rio 35×120 e fim de lote, Estoque Mega 60×400."""
    from app.core.db import SessionLocal
    from app.models import Conteiner, ItemMP, Liga, Lote
    with SessionLocal() as db:
        h13 = db.query(Liga).filter_by(codigo="H13").one()
        b33 = db.get(Lote, ids["l33"]).item
        b70 = db.get(Lote, ids["l70"]).item
        c33 = db.query(Conteiner).filter_by(codigo="CH33K").one()
        c25 = db.query(Conteiner).filter_by(codigo="CH25K").one()
        c40 = db.query(Conteiner).filter_by(codigo="CH40SH").one()
        c41, c42 = Conteiner(codigo="CH41K"), Conteiner(codigo="CH42K")
        red = ItemMP(descricao="H13 Ø120", liga_id=h13.id, formato="REDONDO", diametro=120)
        b35 = ItemMP(descricao="H13 35x120", liga_id=h13.id, formato="RETANGULAR", espessura=35, largura=120)
        m60 = ItemMP(descricao="IMP-H13 60X400MM", liga_id=h13.id, formato="RETANGULAR", espessura=60, largura=400,
                     codigo_mega=78300)
        db.add_all([c41, c42, red, b35, m60])
        db.flush()
        ids.update(
            litu=_lote(db, b33, "RJ", "ITU", c33, 200),        # sobra RJ em Itu 33×105
            litu70=_lote(db, b70, "RJ", "ITU", c25, 1500),     # sobra RJ em Itu 70×610 (RETO acima de 50 mm)
            lred=_lote(db, red, "RJ", "ITU", c40, 300),        # redondo RJ em Itu
            l35=_lote(db, b35, "RJ", "RJ", c41, 600),          # outra bitola no RJ
            lfim=_lote(db, b33, "RJ", "RJ", c42, 75),          # fim de lote no RJ
            lmega60=_lote(db, m60, "ITU", "ITU", None, 2000),  # Estoque Mega 60×400 (código 78300)
        )
        db.commit()
    return ids


@pytest.fixture()
def amb(client):
    from app.integrations.mega.gateway import OrdemProducao
    u = criar_usuarios(client)
    ids = _mais_lotes(catalogo_e_lotes())
    d = date(2026, 10, 1)
    fab = mega_falso(
        OrdemProducao(100601, 777, "PECA 30X100X250MM", "CLIENTE FICTICIO A", "AB", d, 42, date(2026, 12, 20)),
        OrdemProducao(100602, 901, "BLOCO 50X200X300MM", "CLIENTE FICTICIO B", "AB", d, 2, date(2026, 12, 20)),
        OrdemProducao(100603, 902, "DISCO Ø100X50MM", "CLIENTE FICTICIO C", "AB", d, 4, date(2026, 12, 20)),
        OrdemProducao(100604, 903, "PECA 30X100X250MM", "CLIENTE FICTICIO D", "AB", d, 12, date(2026, 12, 20)),
        OrdemProducao(100605, 904, "BLOCO 65X600X200MM", "CLIENTE FICTICIO E", "AB", d, 1, date(2026, 12, 20)),
        OrdemProducao(100699, 905, "PECA 30X100X250MM", "CLIENTE FICTICIO F", "EN", d, 12, date(2026, 12, 20)),
    )
    yield client, u, ids, fab
    _invariantes()
    fab.definir(None)


def _invariantes() -> None:
    """Saldo nunca negativo; saldo = soma dos movimentos; lote do RJ sem código do Mega; todo item de COP fechado tem
    uma linha de SA; todo corte em Itu de lote fiscal RJ fora da peça inteira tem a sua linha de SA (B2) e o corte
    de lote do Estoque Mega não tem SA; peso do SA sempre maior que zero."""
    from sqlalchemy import func, select

    from app.core.db import SessionLocal
    from app.jobs.e2e_caminhos import conferir_saldos
    from app.models import CadastroSa, Cop, CopItem, CorteItu
    with SessionLocal() as db:
        c = conferir_saldos(db)
        assert c["negativos"] == 0 and c["qtd_diferentes"] == 0, c
        assert c["lotes_rj_com_codigo_mega"] == 0, c
        for ci in db.scalars(select(CopItem).join(Cop).where(Cop.situacao != "ABERTO")):
            n = db.scalar(select(func.count()).select_from(CadastroSa).where(CadastroSa.cop_item_id == ci.id))
            assert n == 1, ("item de COP sem SA", ci.id)
        for corte in db.scalars(select(CorteItu)):
            n = db.scalar(select(func.count()).select_from(CadastroSa).where(CadastroSa.corte_itu_id == corte.id))
            deve = 1 if corte.lote.planta_fiscal == "RJ" and corte.solicitacao_id is None else 0
            assert n == deve, ("corte em Itu", corte.id, corte.lote.planta_fiscal, n)
        assert not db.scalar(select(func.count()).select_from(CadastroSa).where(
            (CadastroSa.peso_kg.is_(None)) | (CadastroSa.peso_kg <= 0)))


# ================================================================ apoio

def _cods(v: dict) -> list[str]:
    return [o["codigo"] for o in v["ocorrencias"]]


def _gravar(client, h, url: str, corpo: dict, *, esperado: set[str] = frozenset(), status: int = 201) -> dict:
    """Prévia → confere as ocorrências esperadas → confirma as de "estou ciente" → grava (como as telas)."""
    v = client.post(f"{url}/validar", json=corpo, headers=h)
    assert v.status_code == 200, v.text
    v = v.json()
    assert set(esperado) <= set(_cods(v)), _cods(v)
    erros = [o for o in v["ocorrencias"] if o["nivel"] == "ERRO"]
    assert not erros, erros
    conf = {o["codigo"]: JUST for o in v["ocorrencias"] if o["nivel"] == "CIENCIA"}
    r = client.post(url, json={**corpo, "confirmacoes": {**corpo.get("confirmacoes", {}), **conf}}, headers=h)
    assert r.status_code == status, r.text
    return r.json()


def _saldo(client, lote_id: int) -> float:
    return client.get(f"/api/lotes/{lote_id}").json()["saldo_kg"]


def _situacao(client, u, sid: int) -> str:
    entrar(client, u["itu"])
    return client.get(f"/api/solicitacoes/{sid}").json()["situacao"]


def _previsto(client, u, lote_id: int, medida: dict, quantidade: int, liga: str = "H13") -> float | None:
    """Peso previsto do lote em Itu como a T07 mostra (GET /lotes/compativeis), que a tela manda ao corte em Itu."""
    entrar(client, u["itu"])
    r = client.get("/api/lotes/compativeis", params={"liga": liga, "quantidade": quantidade, **medida}).json()
    x = [i for i in r["itens"] if i["id"] == lote_id]
    assert x, f"lote {lote_id} fora dos compatíveis"
    return x[0]["peso_previsto_kg"]


def _pedir(client, u, corpo: dict, *, esperado: set[str] = frozenset()) -> list[dict]:
    h = entrar(client, u["itu"])
    return _gravar(client, h, "/api/solicitacoes", corpo, esperado=esperado)["solicitacoes"]


def _cortar_rj(client, u, sid: int, linhas: list[dict], *, esperado: set[str] = frozenset()) -> dict:
    h = entrar(client, u["rj"])
    return _gravar(client, h, f"/api/solicitacoes/{sid}/corte", {"linhas": linhas}, esperado=esperado)


def _cop_fechado(client, u, liberacoes: list[int] | None = None) -> dict:
    h = entrar(client, u["rj"])
    if liberacoes is None:
        liberacoes = [p["liberacao_id"] for p in client.get("/api/cops/cortes-prontos").json()]
    cop = client.post("/api/cops", json={}, headers=h).json()
    r = client.post(f"/api/cops/{cop['id']}/itens", json={"liberacao_ids": liberacoes}, headers=h)
    assert r.status_code == 200, r.text
    cop = client.post(f"/api/cops/{cop['id']}/fechar", headers=h).json()
    assert cop["situacao"] == "FECHADO" and len(cop["itens"]) == len(liberacoes)
    return cop


def _sas(client, u, **filtro) -> list[dict]:
    entrar(client, u["itu"])
    todas = ["PENDENTE", "PREPARADO", "AGUARDANDO_MEGA", "CONFIRMADO"]     # sem filtro a T14 mostra só as abertas
    itens = client.get("/api/sas", params={"situacao": todas, "por_pagina": 500}).json()["itens"]
    return [s for s in itens if all(s.get(k) == v for k, v in filtro.items())]


def _fechar_sa(client, u, fab, sa_id: int, codigo: int) -> dict:
    """Amanda grava o código (existe no Mega) e a Bruna, depois, o PREÇO/KG → SA confirmado."""
    from app.integrations.mega.gateway import SituacaoSa
    fab.obter().situacoes_sa[codigo] = SituacaoSa(codigo, True, f"SA FICTICIO {codigo}", True, date.today(), 10)
    hf = entrar(client, u["financeiro"])
    antes = client.patch(f"/api/sas/{sa_id}", json={"rs_kg": PRECO_KG}, headers=hf)
    assert antes.status_code == 400                     # PREÇO/KG só depois do código (Eduardo, 2026-12-02)
    h = entrar(client, u["sa"])
    v = client.post(f"/api/sas/{sa_id}/codigo/validar", json={"sa_codigo": codigo}, headers=h).json()
    conf = {o["codigo"]: JUST for o in v["ocorrencias"] if o["nivel"] == "CIENCIA"}
    r = client.post(f"/api/sas/{sa_id}/codigo", json={"sa_codigo": codigo, "confirmacoes": conf}, headers=h)
    assert r.status_code == 200, r.text
    assert r.json()["situacao"] == "AGUARDANDO_MEGA"
    hf = entrar(client, u["financeiro"])
    r = client.patch(f"/api/sas/{sa_id}", json={"rs_kg": PRECO_KG}, headers=hf)
    assert r.status_code == 200, r.text
    assert r.json()["situacao"] == "CONFIRMADO"
    return r.json()


def _enviar_e_receber(client, u, cop_id: int) -> dict:
    h = entrar(client, u["rj"])
    assert client.get(f"/api/cops/{cop_id}").json()["situacao"] == "AGUARDANDO_NF"
    assert client.post(f"/api/cops/{cop_id}/nf", json={"numero": "556", "emitente": "FIO_CERTO"},
                       headers=h).status_code == 200
    r = client.post(f"/api/cops/{cop_id}/enviar", headers=h)
    assert r.status_code == 200 and r.json()["situacao"] == "ENVIADO", r.text
    h = entrar(client, u["itu"])
    itens = client.get(f"/api/cops/{cop_id}").json()["itens"]
    r = client.post(f"/api/cops/{cop_id}/receber", json={"itens": [{"cop_item_id": i["id"]} for i in itens]},
                    headers=h)
    assert r.status_code == 200 and r.json()["situacao"] == "RECEBIDO", r.text
    return r.json()


def _listagem(client, u, sa_id: int) -> list[tuple]:
    """Linhas de dados (A–I) da listagem para faturamento, sem o cabeçalho e o rodapé."""
    import openpyxl
    entrar(client, u["financeiro"])
    r = client.get("/api/exportar/listagem-faturamento.xlsx", params={"sa": sa_id})
    assert r.status_code == 200, r.text
    ws = openpyxl.load_workbook(io.BytesIO(r.content)).active
    linhas = [tuple(c.value for c in row[:9]) for row in ws.iter_rows(min_row=2)]
    return [x for x in linhas if isinstance(x[0], int)]


def _corte_itu(op: int, lote_id: int, *, consumo: float | None, previsto: float | None, sobra: float = 0,
               perda: float = 1.0, pecas: int = 1, fora: tuple[float, float] | None = None, **kw) -> dict:
    """Corpo do lançamento do corte em Itu como o LancamentoCorteItu.tsx monta. `fora` = (E, L) da sobra fora da
    bitola; perda pequena (abaixo dos 6 %) somada ao material usado."""
    base = consumo if consumo is not None else (previsto or 0)
    corpo = {"op": op, "lote_id": lote_id, "consumo_kg": consumo, "sobra_kg": sobra, "sobra_na_bitola": fora is None,
             "pecas": pecas, "peso_usado_kg": round(base + sobra + perda, 3), "previsto_kg": previsto,
             "conferi_regra_reto": None, "confirmacoes": {}}
    if fora:
        corpo.update(sobra_espessura_mm=fora[0], sobra_largura_mm=fora[1], conferi_regra_reto=True)
    corpo.update(kw)
    return corpo


def _cortar_itu(client, u, corpo: dict, *, esperado: set[str] = frozenset()) -> dict:
    h = entrar(client, u["itu"])
    c = _gravar(client, h, "/api/cortes-itu", corpo, esperado=esperado)
    return c


M_PECA = {"formato": "RETANGULAR", "espessura": 30, "largura": 100, "comprimento": 250}   # OPs 100592/601/604
M_BLOCO = {"formato": "RETANGULAR", "espessura": 50, "largura": 200, "comprimento": 300}  # OP 100602
M_BLOCO65 = {"formato": "RETANGULAR", "espessura": 65, "largura": 600, "comprimento": 200}  # OPs 100092/605
M_DISCO = {"formato": "REDONDO", "diametro": 100, "comprimento": 50}                     # OP 100603


# ================================================================ A: RJ no Rio, cortado no RJ

def test_a1_um_lote_ponta_a_ponta(amb):
    client, u, ids, fab = amb
    s = _pedir(client, u, corpo_solicitacao(ids["l33"]))[0]
    assert s["situacao"] == "ENVIADA" and client.get(f"/api/lotes/{ids['l33']}").json()["reservado_kg"] > 0
    real = round(s["peso_previsto_kg"] * 1.02, 1)
    _cortar_rj(client, u, s["id"], [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": real}])
    assert _situacao(client, u, s["id"]) == "CORTADA"
    assert _saldo(client, ids["l33"]) == pytest.approx(1000 - real)
    cop = _cop_fechado(client, u)
    assert _situacao(client, u, s["id"]) == "EM_COP"
    sa = _sas(client, u, solicitacao_id=s["id"])[0]
    assert sa["peso_kg"] == pytest.approx(real) and sa["sa_novo"] is True and sa["origem"] == "COP"
    _fechar_sa(client, u, fab, sa["id"], 50101)
    assert _situacao(client, u, s["id"]) == "SA_PRONTO"
    linhas = _listagem(client, u, sa["id"])
    assert len(linhas) == 1 and linhas[0][1] == 50101 and linhas[0][3] == 100592 and linhas[0][4] == 12
    assert linhas[0][7] == pytest.approx(PRECO_KG * 1.4 * real / 12)
    _enviar_e_receber(client, u, cop["id"])
    assert _situacao(client, u, s["id"]) == "CONCLUIDA"
    assert _saldo(client, ids["l33"]) == pytest.approx(1000 - real)   # o recebimento não mexe no lote do RJ


@pytest.mark.parametrize("fator,esperado", [(1.04, set()), (1.06, {"EXCESSO_TOLERANCIA"}),
                                            (0.75, {"ABAIXO_PREVISTO"})],
                         ids=["4pct_passa", "6pct_justifica", "25pct_abaixo_avisa"])
def test_a2_tolerancia_de_5pct_no_corte_do_rj(amb, fator, esperado):
    client, u, ids, _ = amb
    s = _pedir(client, u, corpo_solicitacao(ids["l33"]))[0]
    real = round(s["peso_previsto_kg"] * fator, 1)
    h = entrar(client, u["rj"])
    v = client.post(f"/api/solicitacoes/{s['id']}/corte/validar", headers=h,
                    json={"linhas": [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": real}]}).json()
    assert set(_cods(v)) == esperado
    if "EXCESSO_TOLERANCIA" in esperado:      # sem justificativa não grava
        r = client.post(f"/api/solicitacoes/{s['id']}/corte", headers=h,
                        json={"linhas": [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": real}]})
        assert r.status_code == 409
        assert "5 %" in [o for o in v["ocorrencias"] if o["codigo"] == "EXCESSO_TOLERANCIA"][0]["mensagem"]
    _cortar_rj(client, u, s["id"], [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": real}])
    assert _saldo(client, ids["l33"]) == pytest.approx(1000 - real)


def test_a3_dois_lotes_no_mesmo_pedido_bitolas_diferentes(amb):
    """OP de 42 peças: 30 do 33×105/CH33K + 12 do 35×120/CH41K. Cada parte com a bitola do seu lote."""
    client, u, ids, fab = amb
    h = entrar(client, u["itu"])

    def corpo(p1, p2):
        return corpo_solicitacao(ids["l33"], op=100601, itens=[
            {"lote_id": ids["l33"], "modo": "CORTAR_RJ", "quantidade": p1},
            {"lote_id": ids["l35"], "modo": "CORTAR_RJ", "quantidade": p2}])
    assert "PECAS_ACIMA_OP" in _cods(client.post("/api/solicitacoes/validar", json=corpo(30, 13), headers=h).json())
    assert "PECAS_ABAIXO_OP" in _cods(client.post("/api/solicitacoes/validar", json=corpo(30, 10), headers=h).json())
    sols = _pedir(client, u, corpo(30, 12))
    assert len(sols) == 2
    s33, s35 = sorted(sols, key=lambda s: s["quantidade"], reverse=True)
    assert s35["peso_previsto_kg"] / 12 > s33["peso_previsto_kg"] / 30      # bitola maior, peça bruta mais pesada
    lotes = {x: client.get(f"/api/lotes/{ids[x]}").json() for x in ("l33", "l35")}
    assert lotes["l33"]["reservado_kg"] == pytest.approx(s33["peso_previsto_kg"], abs=0.01)
    assert lotes["l35"]["reservado_kg"] == pytest.approx(s35["peso_previsto_kg"], abs=0.01)
    r33, r35 = round(s33["peso_previsto_kg"], 1), round(s35["peso_previsto_kg"], 1)
    _cortar_rj(client, u, s33["id"], [{"lote_id": ids["l33"], "pecas": 30, "peso_real_kg": r33}])
    _cortar_rj(client, u, s35["id"], [{"lote_id": ids["l35"], "pecas": 12, "peso_real_kg": r35}])
    cop = _cop_fechado(client, u)
    sas = _sas(client, u, op=100601)
    assert len(sas) == 2 and {s["dimensao"] for s in sas} == {"33X105", "35X120"}
    for sa in sas:
        _fechar_sa(client, u, fab, sa["id"], 50201)        # um código só: o do item da peça acabada (T14)
    linhas = _listagem(client, u, sas[0]["id"])
    assert len(linhas) == 2 and {x[3] for x in linhas} == {100601} and sorted(x[4] for x in linhas) == [12, 30]
    _enviar_e_receber(client, u, cop["id"])
    assert {_situacao(client, u, s["id"]) for s in sols} == {"CONCLUIDA"}
    assert _saldo(client, ids["l33"]) == pytest.approx(1000 - r33) and _saldo(client, ids["l35"]) == pytest.approx(
        600 - r35)


def test_a4_mesmo_lote_para_duas_ops_no_mesmo_cop(amb):
    client, u, ids, fab = amb
    s1 = _pedir(client, u, corpo_solicitacao(ids["l33"]))[0]
    s2 = _pedir(client, u, corpo_solicitacao(ids["l33"], op=100604))[0]
    lote = client.get(f"/api/lotes/{ids['l33']}").json()
    assert lote["reservado_kg"] == pytest.approx(s1["peso_previsto_kg"] + s2["peso_previsto_kg"], abs=0.01)
    r1, r2 = round(s1["peso_previsto_kg"], 1), round(s2["peso_previsto_kg"] * 1.01, 1)
    _cortar_rj(client, u, s1["id"], [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": r1}])
    _cortar_rj(client, u, s2["id"], [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": r2}])
    cop = _cop_fechado(client, u)
    sa1, sa2 = _sas(client, u, op=100592)[0], _sas(client, u, op=100604)[0]
    _fechar_sa(client, u, fab, sa1["id"], 50301)
    _fechar_sa(client, u, fab, sa2["id"], 50302)            # outro item, outro código
    assert {x[3] for x in _listagem(client, u, sa1["id"])} == {100592, 100604}
    _enviar_e_receber(client, u, cop["id"])
    assert _situacao(client, u, s1["id"]) == _situacao(client, u, s2["id"]) == "CONCLUIDA"
    assert _saldo(client, ids["l33"]) == pytest.approx(1000 - r1 - r2)


def test_a5_mesmo_lote_com_saldo_ja_reservado_pede_ciencia(amb):
    """1.2344 33×105 (300 kg): a OP de 42 peças reserva quase tudo; a próxima OP no mesmo lote invade a reserva."""
    client, u, ids, _ = amb
    itens = [{"lote_id": ids["l2344"], "modo": "CORTAR_RJ", "quantidade": 42}]
    s1 = _pedir(client, u, corpo_solicitacao(ids["l2344"], op=100601, itens=itens))[0]
    assert s1["peso_previsto_kg"] < 300
    s2 = _pedir(client, u, corpo_solicitacao(ids["l2344"]), esperado={"USA_SALDO_RESERVADO"})[0]
    assert s2["situacao"] == "ENVIADA"
    # o RJ corta as duas; o saldo nunca fica negativo (a reserva da segunda é só o que sobrou)
    _cortar_rj(client, u, s1["id"], [{"lote_id": ids["l2344"], "pecas": 42, "peso_real_kg": s1["peso_previsto_kg"]}])
    resto = _saldo(client, ids["l2344"])
    h = entrar(client, u["rj"])
    v = client.post(f"/api/solicitacoes/{s2['id']}/corte/validar", headers=h, json={
        "linhas": [{"lote_id": ids["l2344"], "pecas": 12, "peso_real_kg": resto + 5}]}).json()
    assert "SALDO_INSUFICIENTE" in _cods(v)                 # não corta mais do que o lote tem
    h = entrar(client, u["rj"])
    r = client.post(f"/api/solicitacoes/{s2['id']}/material-insuficiente", headers=h,
                    json={"observacao": "Lote acabou na OP anterior"})
    assert r.json()["situacao"] == "MATERIAL_INSUFICIENTE"
    h = entrar(client, u["itu"])                            # Itu troca para outro lote e o RJ corta
    r = client.post(f"/api/solicitacoes/{s2['id']}/trocar-lote", json={"lote_id": ids["l33b"]}, headers=h)
    assert r.status_code == 200 and r.json()["situacao"] == "ENVIADA", r.text
    _cortar_rj(client, u, s2["id"], [{"lote_id": ids["l33b"], "pecas": 12, "peso_real_kg": s2["peso_previsto_kg"]}])
    assert _saldo(client, ids["l33b"]) == pytest.approx(400 - s2["peso_previsto_kg"])


def test_a6_rj_corta_de_outro_lote_e_divide_entre_dois(amb):
    client, u, ids, fab = amb
    s = _pedir(client, u, corpo_solicitacao(ids["l33"]))[0]
    por_peca = s["peso_previsto_kg"] / 12
    linhas = [{"lote_id": ids["l33"], "pecas": 8, "peso_real_kg": round(por_peca * 8, 1)},
              {"lote_id": ids["l33b"], "pecas": 4, "peso_real_kg": round(por_peca * 4, 1)}]
    c = _cortar_rj(client, u, s["id"], linhas, esperado={"LOTE_TROCADO#2"})
    assert c["situacao"] == "CORTADA" and len(c["cortes"]) == 2
    cop = _cop_fechado(client, u)
    sas = _sas(client, u, solicitacao_id=s["id"])
    assert len(sas) == 2 and {x["conteiner"] for x in sas} == {"CH33K", "CH40SH"}
    for sa in sas:
        _fechar_sa(client, u, fab, sa["id"], 50401)
    assert sorted(x[4] for x in _listagem(client, u, sas[0]["id"])) == [4, 8]
    _enviar_e_receber(client, u, cop["id"])
    assert _situacao(client, u, s["id"]) == "CONCLUIDA"
    assert _saldo(client, ids["l33"]) == pytest.approx(1000 - linhas[0]["peso_real_kg"])
    assert _saldo(client, ids["l33b"]) == pytest.approx(400 - linhas[1]["peso_real_kg"])


def test_a7_parcial_em_dois_cops(amb):
    client, u, ids, fab = amb
    s = _pedir(client, u, corpo_solicitacao(ids["l33"]))[0]
    por_peca = s["peso_previsto_kg"] / 12
    c = _cortar_rj(client, u, s["id"], [{"lote_id": ids["l33"], "pecas": 4, "peso_real_kg": round(por_peca * 4, 1)}])
    assert c["situacao"] == "CORTADA_PARCIAL"
    assert c["reserva_kg"] == pytest.approx(s["peso_previsto_kg"] * 8 / 12, abs=0.01)
    cop1 = _cop_fechado(client, u)
    sa1 = _sas(client, u, solicitacao_id=s["id"])[0]
    _fechar_sa(client, u, fab, sa1["id"], 50501)
    _enviar_e_receber(client, u, cop1["id"])
    assert _situacao(client, u, s["id"]) == "CORTADA_PARCIAL"      # faltam 8 peças: continua na fila do RJ
    _cortar_rj(client, u, s["id"], [{"lote_id": ids["l33"], "pecas": 8, "peso_real_kg": round(por_peca * 8, 1)}])
    cop2 = _cop_fechado(client, u)
    sa2 = [x for x in _sas(client, u, solicitacao_id=s["id"]) if x["id"] != sa1["id"]][0]
    assert sa2["sa_codigo"] == 50501 and sa2["sa_novo"] is False   # mesma peça acabada: o código já vem
    _fechar_sa(client, u, fab, sa2["id"], 50501)
    _enviar_e_receber(client, u, cop2["id"])
    assert _situacao(client, u, s["id"]) == "CONCLUIDA"
    assert _saldo(client, ids["l33"]) == pytest.approx(1000 - round(por_peca * 4, 1) - round(por_peca * 8, 1))


def test_a8_fim_de_lote_atende_so_as_pecas_que_cabem(amb):
    client, u, ids, fab = amb
    h = entrar(client, u["itu"])
    grande = corpo_solicitacao(ids["lfim"], op=100601,
                               itens=[{"lote_id": ids["lfim"], "modo": "CORTAR_RJ", "quantidade": 42}])
    assert "SALDO_INSUFICIENTE" in _cods(client.post("/api/solicitacoes/validar", json=grande, headers=h).json())
    # 75 kg ÷ 6,9 kg por peça: 10 das 12 (Eduardo, 2026-12-22; antes as 12 passavam com aviso de lote inteiro)
    v = client.post("/api/solicitacoes/validar", json=corpo_solicitacao(ids["lfim"]), headers=h).json()
    falta = next(o for o in v["ocorrencias"] if o["codigo"] == "SALDO_INSUFICIENTE")
    assert falta["nivel"] == "ERRO" and falta["dados"]["pecas_cabem"] == 10 and falta["dados"]["faltam"] == 2
    s = _pedir(client, u, corpo_solicitacao(ids["lfim"], itens=[
        {"lote_id": ids["lfim"], "modo": "CORTAR_RJ", "quantidade": 10}]), esperado={"PECAS_ABAIXO_OP"})[0]
    assert s["peso_previsto_kg"] == pytest.approx(68.92, abs=0.05)
    _cortar_rj(client, u, s["id"], [{"lote_id": ids["lfim"], "pecas": 10, "peso_real_kg": 71}])
    assert _saldo(client, ids["lfim"]) == pytest.approx(4)
    cop = _cop_fechado(client, u)
    _fechar_sa(client, u, fab, _sas(client, u, solicitacao_id=s["id"])[0]["id"], 50601)
    _enviar_e_receber(client, u, cop["id"])
    assert _situacao(client, u, s["id"]) == "CONCLUIDA"


def test_a9_estorno_do_corte_e_novo_corte(amb):
    client, u, ids, fab = amb
    s = _pedir(client, u, corpo_solicitacao(ids["l33"]))[0]
    errado = round(s["peso_previsto_kg"] * 1.03, 1)
    _cortar_rj(client, u, s["id"], [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": errado}])
    h = entrar(client, u["rj"])
    mov = [m for m in client.get(f"/api/lotes/{ids['l33']}/movimentos").json()["itens"]
           if m["tipo"] == "SAIDA_CORTE_RJ"][-1]
    r = client.post(f"/api/movimentos/{mov['id']}/estorno", json={"justificativa": "Peso digitado errado"}, headers=h)
    assert r.status_code == 201, r.text
    assert _situacao(client, u, s["id"]) == "ENVIADA" and _saldo(client, ids["l33"]) == pytest.approx(1000)
    assert client.get(f"/api/lotes/{ids['l33']}").json()["reservado_kg"] == pytest.approx(s["peso_previsto_kg"],
                                                                                         abs=0.01)
    certo = round(s["peso_previsto_kg"], 1)
    _cortar_rj(client, u, s["id"], [{"lote_id": ids["l33"], "pecas": 12, "peso_real_kg": certo}])
    cop = _cop_fechado(client, u)
    sa = _sas(client, u, solicitacao_id=s["id"])
    assert len(sa) == 1 and sa[0]["peso_kg"] == pytest.approx(certo)     # o corte estornado não vira SA
    _fechar_sa(client, u, fab, sa[0]["id"], 50701)
    _enviar_e_receber(client, u, cop["id"])
    assert _saldo(client, ids["l33"]) == pytest.approx(1000 - certo)


def test_a10_entrada_por_nf_no_rj_e_corte_do_lote_novo(amb):
    """Caminho D seguido do A: a NF cria o lote RJ no Rio, sem código do Mega, e ele é cortado no RJ."""
    client, u, ids, fab = amb
    h = entrar(client, u["rj"])
    nf = {"numero": "91001", "data": date.today().isoformat(), "data_emissao": date.today().isoformat(),
          "fornecedor": "FORNECEDOR FICTICIO", "conteiner": "ch77zz",
          "itens": [{"liga": "H13", "formato": "RETANGULAR", "espessura": 33, "largura": 105, "pecas": 5,
                     "peso_kg": 800}]}
    r = client.post("/api/entradas-nf", json=nf, headers=h)
    assert r.status_code == 201, r.text
    novo = r.json()["itens"][0]["lote_id"]
    lote = client.get(f"/api/lotes/{novo}").json()
    assert lote["estoque"] == "RJ_NO_RIO" and lote["codigo_mega"] is None and lote["saldo_kg"] == 800
    s = _pedir(client, u, corpo_solicitacao(novo))[0]
    real = round(s["peso_previsto_kg"], 1)
    _cortar_rj(client, u, s["id"], [{"lote_id": novo, "pecas": 12, "peso_real_kg": real}])
    cop = _cop_fechado(client, u)
    _fechar_sa(client, u, fab, _sas(client, u, solicitacao_id=s["id"])[0]["id"], 50801)
    _enviar_e_receber(client, u, cop["id"])
    assert _situacao(client, u, s["id"]) == "CONCLUIDA" and _saldo(client, novo) == pytest.approx(800 - real)


# ================================================================ B: peça inteira trazida para Itu

def _peca_inteira_recebida(client, u, ids, fab, *, barra: float = 400, op: int = 100092) -> tuple[dict, int]:
    corpo = corpo_solicitacao(ids["l70"], op=op, medida=M_BLOCO65,
                              itens=[{"lote_id": ids["l70"], "modo": "TRAZER_INTEIRA", "quantidade": 1}])
    s = _pedir(client, u, corpo)[0]
    assert s["modo"] == "TRAZER_INTEIRA"
    _cortar_rj(client, u, s["id"], [{"lote_id": ids["l70"], "pecas": 1, "peso_real_kg": barra}])
    assert _saldo(client, ids["l70"]) == pytest.approx(5000 - barra)
    cop = _cop_fechado(client, u)
    sa = _sas(client, u, solicitacao_id=s["id"])[0]
    assert sa["peso_kg"] == pytest.approx(s["peso_previsto_kg"])     # SA e NF com o previsto da peça [P03]
    _fechar_sa(client, u, fab, sa["id"], 60001)
    rec = _enviar_e_receber(client, u, cop["id"])
    lote_itu = rec["itens"][0]["lote_itu_id"]
    lote = client.get(f"/api/lotes/{lote_itu}").json()
    assert lote["estoque"] == "RJ_EM_ITU" and lote["saldo_kg"] == pytest.approx(barra)
    assert lote["codigo_mega"] is None and lote["origem"]["conteiner"] == "CH25K"
    assert _situacao(client, u, s["id"]) == "AGUARDANDO_CORTE_ITU"
    return s, lote_itu


def _pendencias_peso_real() -> list[int]:
    from app.core.db import SessionLocal
    from app.services import peso_real
    with SessionLocal() as db:
        return [x["solicitacao_id"] for x in peso_real.itens(db)]


@pytest.mark.parametrize("caso", ["dentro_8pct_sobra_na_bitola", "acima_8pct_sobra_reto",
                                  "em_branco_sobra_lote_novo", "abaixo_20pct_sem_sobra"])
def test_b1_peca_inteira_pesada_em_itu(amb, caso):
    client, u, ids, fab = amb
    s, lote_itu = _peca_inteira_recebida(client, u, ids, fab)
    prev = s["peso_previsto_kg"]
    assert s["id"] in _pendencias_peso_real()
    entrar(client, u["itu"])
    assert client.get("/api/cortes-itu/sugestao", params={"op": 100092}).json()["lote_id"] == lote_itu
    consumo, fora, esperado = {
        "dentro_8pct_sobra_na_bitola": (round(prev * 1.07, 1), None, set()),
        "acima_8pct_sobra_reto": (round(prev * 1.10, 1), (70, 200), {"EXCESSO_TOLERANCIA", "REGRA_RETO"}),
        "em_branco_sobra_lote_novo": (None, (70, 300), {"REGRA_RETO"}),
        "abaixo_20pct_sem_sobra": (round(prev * 0.7, 1), None, {"ABAIXO_PREVISTO"}),
    }[caso]
    vale = consumo if consumo is not None else prev
    perda = 5.0
    sobra = 0.0 if caso.endswith("sem_sobra") else round(400 - vale - perda, 3)
    usado = 400.0 if sobra else round(vale + perda, 3)
    corpo = _corte_itu(100092, lote_itu, consumo=consumo, previsto=None, sobra=sobra, fora=fora,
                       peso_usado_kg=usado)
    h = entrar(client, u["itu"])
    v = client.post("/api/cortes-itu/validar", json=corpo, headers=h).json()
    assert v["resultado"]["gera_sa"] is False and v["resultado"]["previsto_kg"] == pytest.approx(prev)
    if "EXCESSO_TOLERANCIA" in esperado:
        assert "8 %" in [o for o in v["ocorrencias"] if o["codigo"] == "EXCESSO_TOLERANCIA"][0]["mensagem"]
    if consumo is None:
        assert v["resultado"]["frase"].startswith("Consumo da OP sem pesagem: vale o peso previsto")
    qtd_sas = len(_sas(client, u))
    c = _cortar_itu(client, u, corpo, esperado=esperado)
    assert c["sa_id"] is None and c["consumo_kg"] == pytest.approx(vale) and c["pendencia_peso_real_resolvida"]
    assert len(_sas(client, u)) == qtd_sas                              # não nasce SA novo
    sa = _sas(client, u, solicitacao_id=s["id"])[0]
    assert sa["peso_kg"] == pytest.approx(prev) and sa["sa_codigo"] == 60001   # o SA não muda (P32)
    assert _situacao(client, u, s["id"]) == "CONCLUIDA" and s["id"] not in _pendencias_peso_real()
    resto = 400 - usado + (sobra if fora is None else 0)
    assert _saldo(client, lote_itu) == pytest.approx(resto)
    if fora:
        novo = c["lote_reto"] or c["lote_sobra"]
        x = client.get(f"/api/lotes/{novo['id']}").json()
        assert x["estoque"] == "RJ_EM_ITU" and x["codigo_mega"] is None and x["saldo_kg"] == pytest.approx(sobra)
        assert x["tipo"] == ("RETO" if caso == "acima_8pct_sobra_reto" else "SOBRA")
        if x["tipo"] == "SOBRA":
            assert x["bitola"] == "70X300"
    assert c["instrucao_mega"] is None                                  # RJ em Itu: nada a fazer no Mega


def test_b2_barra_mais_leve_avisa_e_barra_maior_que_o_lote_bloqueia(amb):
    client, u, ids, _ = amb
    corpo = corpo_solicitacao(ids["l70"], op=100092, medida=M_BLOCO65,
                              itens=[{"lote_id": ids["l70"], "modo": "TRAZER_INTEIRA", "quantidade": 1}])
    s = _pedir(client, u, corpo)[0]
    h = entrar(client, u["rj"])
    url = f"/api/solicitacoes/{s['id']}/corte/validar"
    leve = client.post(url, headers=h, json={"linhas": [{"lote_id": ids["l70"], "pecas": 1,
                                                         "peso_real_kg": round(s["peso_previsto_kg"] * 0.5, 1)}]})
    assert "BARRA_MAIS_LEVE_QUE_PECA" in _cods(leve.json())
    pesada = client.post(url, headers=h, json={"linhas": [{"lote_id": ids["l70"], "pecas": 1, "peso_real_kg": 6000}]})
    assert "SALDO_INSUFICIENTE" in _cods(pesada.json())
    barra = client.post(url, headers=h, json={"linhas": [{"lote_id": ids["l70"], "pecas": 1, "peso_real_kg": 1288}]})
    assert "EXCESSO_TOLERANCIA" not in _cods(barra.json())      # a barra não passa pela faixa de 5 %


def test_b3_sobra_da_peca_inteira_novo_corte_mesma_op_e_outra_op_geram_sa_normal(amb):
    """P27(a) e (b): depois do 1º corte (que liga ao SA do COP), a sobra da barra gera SA normal."""
    client, u, ids, fab = amb
    s, lote_itu = _peca_inteira_recebida(client, u, ids, fab)
    prev = s["peso_previsto_kg"]
    _cortar_itu(client, u, _corte_itu(100092, lote_itu, consumo=round(prev, 1), previsto=None,
                                      sobra=round(400 - prev - 3, 1), peso_usado_kg=400))
    saldo = _saldo(client, lote_itu)
    # (b) novo corte da mesma barra para a mesma OP: agora é SA normal, com o consumo pesado
    c1 = _cortar_itu(client, u, _corte_itu(100092, lote_itu, consumo=40, previsto=None, sobra=0, perda=1))
    assert c1["sa_id"] and c1["solicitacao_id"] is None
    # (a) sobra para outra OP
    c2 = _cortar_itu(client, u, _corte_itu(100605, lote_itu, consumo=30, previsto=None, sobra=0, perda=1))
    assert c2["sa_id"]
    assert _saldo(client, lote_itu) == pytest.approx(saldo - 41 - 31)
    sas = {x["id"]: x for x in _sas(client, u, origem="CORTE_ITU")}
    assert sas[c1["sa_id"]]["op"] == 100092 and sas[c1["sa_id"]]["peso_kg"] == 40
    assert sas[c2["sa_id"]]["op"] == 100605 and sas[c2["sa_id"]]["peso_kg"] == 30
    assert sas[c1["sa_id"]]["conteiner"] == "CH25K" and sas[c1["sa_id"]]["dimensao"] == "70X610"
    _fechar_sa(client, u, fab, c1["sa_id"], 60001)
    _fechar_sa(client, u, fab, c2["sa_id"], 60002)
    hrj = entrar(client, u["rj"])                                 # NF só fiscal, uma para os dois SAs
    r = client.post("/api/sas/nf", json={"ids": [c1["sa_id"], c2["sa_id"]], "numero": "558", "emitente": "FIO_CERTO"},
                    headers=hrj)
    assert r.status_code == 200 and {x["nf"]["numero"] for x in r.json()} == {"558"}, r.text


def test_b4_mesmo_lote_duas_pecas_inteiras_para_ops_diferentes_no_mesmo_cop(amb):
    """Duas barras do mesmo 70×610 para OPs diferentes, no mesmo COP: cada uma vira o seu lote RJ em Itu e o corte em
    Itu de cada OP resolve só a sua pendência; cortar a barra de uma OP para a outra é SA normal (P27(a))."""
    client, u, ids, fab = amb
    sols = {}
    for op in (100092, 100605):
        corpo = corpo_solicitacao(ids["l70"], op=op, medida=M_BLOCO65,
                                  confirmacoes={"OP_DUPLICADA": JUST},
                                  itens=[{"lote_id": ids["l70"], "modo": "TRAZER_INTEIRA", "quantidade": 1}])
        sols[op] = _pedir(client, u, corpo)[0]
        _cortar_rj(client, u, sols[op]["id"], [{"lote_id": ids["l70"], "pecas": 1, "peso_real_kg": 300}])
    assert _saldo(client, ids["l70"]) == pytest.approx(5000 - 600)
    cop = _cop_fechado(client, u)
    for i, op in enumerate((100092, 100605)):
        _fechar_sa(client, u, fab, _sas(client, u, solicitacao_id=sols[op]["id"])[0]["id"], 60101 + i)
    rec = _enviar_e_receber(client, u, cop["id"])
    lotes = {i["op"]: i["lote_itu_id"] for i in rec["itens"]}
    assert len(set(lotes.values())) == 2
    assert set(_pendencias_peso_real()) == {sols[100092]["id"], sols[100605]["id"]}
    # a barra da OP 100092 cortada para a 100605 não resolve a pendência de ninguém e gera SA normal
    c = _cortar_itu(client, u, _corte_itu(100605, lotes[100092], consumo=20, previsto=None, perda=1))
    assert c["sa_id"] and c["solicitacao_id"] is None
    assert set(_pendencias_peso_real()) == {sols[100092]["id"], sols[100605]["id"]}
    # cada OP na sua barra: liga ao SA do COP e conclui
    for op in (100092, 100605):
        prev = sols[op]["peso_previsto_kg"]
        c = _cortar_itu(client, u, _corte_itu(op, lotes[op], consumo=round(prev * 1.02, 1), previsto=None, perda=2))
        assert c["sa_id"] is None and c["solicitacao_id"] == sols[op]["id"]
        assert _situacao(client, u, sols[op]["id"]) == "CONCLUIDA"
    assert _pendencias_peso_real() == []


# ================================================================ B2: lote RJ em Itu

@pytest.mark.parametrize("caso", ["sem_sobra", "sobra_na_bitola", "reto_acima_50mm", "reto_ate_50mm",
                                  "lote_novo_acima_50mm", "lote_novo_ate_50mm", "consumo_7pct",
                                  "consumo_9pct_justifica", "consumo_em_branco"])
def test_b2_1_corte_de_lote_rj_em_itu(amb, caso):
    client, u, ids, fab = amb
    prev = _previsto(client, u, ids["litu70"], M_BLOCO, 2)
    assert prev and prev > 0
    consumo, sobra, fora, esperado, destino = {
        "sem_sobra": (prev, 0, None, set(), None),
        "sobra_na_bitola": (prev, 50, None, set(), None),
        "reto_acima_50mm": (prev, 40, (70, 240), {"REGRA_RETO"}, "RETO"),
        "reto_ate_50mm": (prev, 40, (40, 180), {"REGRA_RETO"}, "RETO"),
        "lote_novo_acima_50mm": (prev, 40, (70, 250), {"REGRA_RETO"}, "LOTE_NOVO"),
        "lote_novo_ate_50mm": (prev, 40, (40, 200), {"REGRA_RETO"}, "LOTE_NOVO"),
        "consumo_7pct": (round(prev * 1.07, 1), 0, None, set(), None),
        "consumo_9pct_justifica": (round(prev * 1.09, 1), 0, None, {"EXCESSO_TOLERANCIA"}, None),
        "consumo_em_branco": (None, 0, None, set(), None),
    }[caso]
    corpo = _corte_itu(100602, ids["litu70"], consumo=consumo, previsto=prev, sobra=sobra, fora=fora, pecas=2)
    h = entrar(client, u["itu"])
    v = client.post("/api/cortes-itu/validar", json=corpo, headers=h).json()
    assert v["resultado"]["gera_sa"] is True and v["resultado"]["instrucao_mega"] is None
    assert v["resultado"]["tolerancia_excesso_pct"] == 8
    if caso == "consumo_7pct":
        assert "EXCESSO_TOLERANCIA" not in _cods(v)
    if caso == "consumo_9pct_justifica":
        assert "8 %" in [o for o in v["ocorrencias"] if o["codigo"] == "EXCESSO_TOLERANCIA"][0]["mensagem"]
    c = _cortar_itu(client, u, corpo, esperado=esperado)
    vale = consumo if consumo is not None else prev
    assert c["consumo_kg"] == pytest.approx(vale) and c["sobra_destino"] == destino
    sa = _sas(client, u, id=c["sa_id"])[0]
    assert sa["origem"] == "CORTE_ITU" and sa["op"] == 100602 and sa["peso_kg"] == pytest.approx(vale)
    assert sa["dimensao"] == "70X610" and sa["conteiner"] == "CH25K" and sa["quantidade"] == 2
    saida = vale + 1.0 + (sobra if fora else 0)
    assert _saldo(client, ids["litu70"]) == pytest.approx(1500 - saida)
    if fora:
        novo = c["lote_reto"] or c["lote_sobra"]
        x = client.get(f"/api/lotes/{novo['id']}").json()
        assert x["estoque"] == "RJ_EM_ITU" and x["codigo_mega"] is None and x["saldo_kg"] == pytest.approx(sobra)
        assert x["tipo"] == ("RETO" if destino == "RETO" else "SOBRA") and x["origem"]["conteiner"] == "CH25K"
    # SA do B2 até a NF só fiscal (Marcelo informa)
    _fechar_sa(client, u, fab, c["sa_id"], 70001)
    linhas = _listagem(client, u, c["sa_id"])
    assert len(linhas) == 1 and linhas[0][3] == 100602 and linhas[0][6] == pytest.approx(vale)
    hrj = entrar(client, u["rj"])
    r = client.post("/api/sas/nf", json={"ids": [c["sa_id"]], "numero": "559", "emitente": "FIO_CERTO"}, headers=hrj)
    assert r.status_code == 200, r.text


def test_b2_2_redondo_rj_em_itu_sobra_fica_no_lote(amb):
    client, u, ids, _ = amb
    prev = _previsto(client, u, ids["lred"], M_DISCO, 4)
    h = entrar(client, u["itu"])
    fora = _corte_itu(100603, ids["lred"], consumo=prev, previsto=prev, sobra=20, pecas=4,
                      sobra_na_bitola=False, sobra_diametro_mm=110, conferi_regra_reto=True)
    v = client.post("/api/cortes-itu/validar", json=fora, headers=h).json()
    assert "SOBRA_REDONDO_NA_BITOLA" in _cods(v)
    assert client.post("/api/cortes-itu", json=fora, headers=h).status_code == 409
    c = _cortar_itu(client, u, _corte_itu(100603, ids["lred"], consumo=prev, previsto=prev, sobra=20, pecas=4))
    assert c["sa_id"] and c["lote_reto"] is None and c["lote_sobra"] is None
    assert _saldo(client, ids["lred"]) == pytest.approx(300 - prev - 1)
    assert _sas(client, u, id=c["sa_id"])[0]["dimensao"].startswith("Ø")


def test_b2_3_reto_rj_em_itu_cortado_para_outra_op(amb):
    client, u, ids, fab = amb
    prev = _previsto(client, u, ids["litu70"], M_BLOCO, 2)
    c = _cortar_itu(client, u, _corte_itu(100602, ids["litu70"], consumo=prev, previsto=prev, sobra=60,
                                          fora=(40, 180), pecas=2), esperado={"REGRA_RETO"})
    reto = c["lote_reto"]["id"]
    assert client.get(f"/api/lotes/{reto}").json()["tipo"] == "RETO"
    # o RETO aparece na T07 com o aviso "sem medida" e é cortado para outra OP (sem previsto: consumo pesado)
    entrar(client, u["itu"])
    comp = client.get("/api/lotes/compativeis", params={"liga": "H13", "quantidade": 12, **M_PECA}).json()
    assert [i["aviso_medida"] for i in comp["itens"] if i["id"] == reto] == ["RETO sem medida: confira se é maior "
                                                                             "que a peça."]
    h = entrar(client, u["itu"])
    sem = _corte_itu(100592, reto, consumo=None, previsto=None, sobra=0, pecas=12)
    assert "CONSUMO_OBRIGATORIO" in _cods(client.post("/api/cortes-itu/validar", json=sem, headers=h).json())
    c2 = _cortar_itu(client, u, _corte_itu(100592, reto, consumo=45, previsto=None, sobra=10, pecas=12))
    assert c2["sa_id"]
    sa = _sas(client, u, id=c2["sa_id"])[0]
    assert sa["op"] == 100592 and sa["peso_kg"] == 45 and sa["dimensao"] == "RETO"
    assert _saldo(client, reto) == pytest.approx(60 - 45 - 1)
    _fechar_sa(client, u, fab, c2["sa_id"], 70101)


def test_b2_4_mesmo_lote_rj_em_itu_para_duas_ops_com_a_mesma_nf(amb):
    client, u, ids, fab = amb
    p1 = _previsto(client, u, ids["litu"], M_PECA, 12)
    c1 = _cortar_itu(client, u, _corte_itu(100592, ids["litu"], consumo=p1, previsto=p1, pecas=12))
    p2 = _previsto(client, u, ids["litu"], M_PECA, 12)
    c2 = _cortar_itu(client, u, _corte_itu(100604, ids["litu"], consumo=round(p2 * 1.03, 1), previsto=p2, pecas=12))
    assert _saldo(client, ids["litu"]) == pytest.approx(200 - p1 - 1 - round(p2 * 1.03, 1) - 1)
    assert {x["op"] for x in _sas(client, u, origem="CORTE_ITU")} == {100592, 100604}
    _fechar_sa(client, u, fab, c1["sa_id"], 70201)
    _fechar_sa(client, u, fab, c2["sa_id"], 70202)
    hrj = entrar(client, u["rj"])
    r = client.post("/api/sas/nf", json={"ids": [c1["sa_id"], c2["sa_id"]], "numero": "560", "emitente": "FIO_CERTO"},
                    headers=hrj)
    assert r.status_code == 200 and len(r.json()) == 2, r.text
    # o terceiro corte não cabe no que sobrou do lote
    h = entrar(client, u["itu"])
    v = client.post("/api/cortes-itu/validar", headers=h, json=_corte_itu(
        100601, ids["litu"], consumo=500, previsto=None, pecas=42, peso_usado_kg=501)).json()
    assert "SALDO_INSUFICIENTE" in _cods(v)


# ================================================================ C: Estoque Mega

@pytest.mark.parametrize("caso", ["sem_sobra", "sobra_na_bitola", "reto", "lote_novo", "consumo_4pct",
                                  "consumo_6pct_justifica", "consumo_em_branco"])
def test_c1_corte_de_lote_do_estoque_mega(amb, caso):
    client, u, ids, _ = amb
    prev = _previsto(client, u, ids["lmega60"], M_BLOCO, 2)
    consumo, sobra, fora, esperado, destino = {
        "sem_sobra": (prev, 0, None, set(), None),
        "sobra_na_bitola": (prev, 80, None, set(), None),
        "reto": (prev, 30, (60, 240), {"REGRA_RETO"}, "RETO"),
        "lote_novo": (prev, 30, (60, 250), {"REGRA_RETO"}, "LOTE_NOVO"),
        "consumo_4pct": (round(prev * 1.04, 1), 0, None, set(), None),
        "consumo_6pct_justifica": (round(prev * 1.06, 1), 0, None, {"EXCESSO_TOLERANCIA"}, None),
        "consumo_em_branco": (None, 0, None, set(), None),
    }[caso]
    corpo = _corte_itu(100602, ids["lmega60"], consumo=consumo, previsto=prev, sobra=sobra, fora=fora, pecas=2)
    h = entrar(client, u["itu"])
    v = client.post("/api/cortes-itu/validar", json=corpo, headers=h).json()
    assert v["resultado"]["gera_sa"] is False and v["resultado"]["tolerancia_excesso_pct"] == 5
    if caso == "consumo_4pct":
        assert "EXCESSO_TOLERANCIA" not in _cods(v)
    if caso == "consumo_6pct_justifica":
        assert "5 %" in [o for o in v["ocorrencias"] if o["codigo"] == "EXCESSO_TOLERANCIA"][0]["mensagem"]
    qtd_sas = len(_sas(client, u))
    c = _cortar_itu(client, u, corpo, esperado=esperado)
    vale = consumo if consumo is not None else prev
    assert c["sa_id"] is None and len(_sas(client, u)) == qtd_sas       # Estoque Mega não tem SA
    assert c["sobra_destino"] == destino
    from app.domain.formato import numero_br
    baixa = f"Baixar {numero_br(c['consumo_kg'] + c['perda_kg'], 1)} kg do código 78300 na OP 100602."
    assert c["instrucao_mega"].startswith(baixa), c["instrucao_mega"]
    if destino == "RETO":
        assert "Transferir 30,0 kg do código 78300 para o código 1698 (IMP-H13 RETO)." in c["instrucao_mega"]
        x = client.get(f"/api/lotes/{c['lote_reto']['id']}").json()
        assert x["estoque"] == "ESTOQUE_MEGA" and x["codigo_mega"] == 1698 and x["tipo"] == "RETO"
    else:
        assert "Transferir" not in c["instrucao_mega"]
    if destino == "LOTE_NOVO":
        x = client.get(f"/api/lotes/{c['lote_sobra']['id']}").json()
        assert x["estoque"] == "ESTOQUE_MEGA" and x["bitola"] == "60X250" and x["tipo"] == "SOBRA"
        assert x["codigo_mega"] == 78300            # o kg continua no código do lote de origem (P35(c))
    saida = vale + 1.0 + (sobra if fora else 0)
    assert _saldo(client, ids["lmega60"]) == pytest.approx(2000 - saida)


def test_c2_validacoes_do_corte_em_itu(amb):
    client, u, ids, _ = amb
    prev = _previsto(client, u, ids["lmega60"], M_BLOCO, 2)
    h = entrar(client, u["itu"])

    def cods(**kw):
        corpo = {**_corte_itu(100602, ids["lmega60"], consumo=prev, previsto=prev, pecas=2), **kw}
        return _cods(client.post("/api/cortes-itu/validar", json=corpo, headers=h).json())
    assert "PERDA_CORTE_ALTA" in cods(peso_usado_kg=round(prev * 1.2, 1))             # perda de ~17 % do usado
    assert "SOMA_MAIOR_QUE_LOTE" in cods(sobra_kg=50, peso_usado_kg=prev + 10)
    assert "SALDO_INSUFICIENTE" in cods(peso_usado_kg=2500)
    assert "MEDIDA_SOBRA_OBRIGATORIA" in cods(sobra_kg=10, sobra_na_bitola=False, peso_usado_kg=prev + 11,
                                              conferi_regra_reto=True)
    assert "REGRA_RETO_NAO_CONFERIDA" in cods(sobra_kg=10, sobra_na_bitola=False, peso_usado_kg=prev + 11,
                                              sobra_espessura_mm=60, sobra_largura_mm=240)
    assert "LOTE_FORA_DE_ITU" in cods(lote_id=ids["l33"])
    assert "DATA_CORTE_INVALIDA" in cods(data_corte=(date.today() + timedelta(days=1)).isoformat())
    assert "OP_ENCERRADA" in cods(op=100699)
    # erro não grava; ciência sem justificativa → 409
    r = client.post("/api/cortes-itu", headers=h, json={**_corte_itu(100602, ids["lmega60"], consumo=prev,
                                                                       previsto=prev, pecas=2), "peso_usado_kg": 2500})
    assert r.status_code == 409
    assert _saldo(client, ids["lmega60"]) == 2000


def test_c3_lote_com_reserva_pede_ciencia(amb):
    client, u, ids, _ = amb
    h = entrar(client, u["analise"])
    r = client.post(f"/api/lotes/{ids['lmega60']}/destinacoes", headers=h,
                    json={"tipo": "RESERVA", "descricao": "Reservado para pedido fictício", "kg": 1990})
    assert r.status_code == 201, r.text
    prev = _previsto(client, u, ids["lmega60"], M_BLOCO, 2)
    c = _cortar_itu(client, u, _corte_itu(100602, ids["lmega60"], consumo=prev, previsto=prev, pecas=2),
                    esperado={"USA_SALDO_RESERVADO", "DESTINACAO_0"})
    assert c["id"] and _saldo(client, ids["lmega60"]) == pytest.approx(2000 - prev - 1)


def test_c4_corte_do_estoque_mega_conta_como_op_ja_atendida_no_pedido_ao_rj(amb):
    """Eduardo, 2026-12-02: depois de um corte do Estoque Mega para a OP, o pedido ao RJ da mesma OP pede a
    justificativa do OP_DUPLICADA (antes só solicitação e SA contavam). Com o consumo do corte estornado, não conta."""
    client, u, ids, _ = amb
    h = entrar(client, u["itu"])
    corpo = corpo_solicitacao(ids["l33"], op=100604)
    assert "OP_DUPLICADA" not in _cods(client.post("/api/solicitacoes/validar", json=corpo, headers=h).json())
    prev = _previsto(client, u, ids["lmega60"], M_PECA, 12)
    c = _cortar_itu(client, u, _corte_itu(100604, ids["lmega60"], consumo=prev, previsto=prev, pecas=12))
    h = entrar(client, u["itu"])
    v = client.post("/api/solicitacoes/validar", json=corpo, headers=h).json()
    oc = [o for o in v["ocorrencias"] if o["codigo"] == "OP_DUPLICADA"]
    assert oc and oc[0]["nivel"] == "CIENCIA" and "corte em Itu" in oc[0]["mensagem"]
    assert client.post("/api/solicitacoes", json=corpo, headers=h).status_code == 409
    # estornado o consumo do corte, a OP volta a não ter nada
    mov = [m for m in client.get(f"/api/lotes/{ids['lmega60']}/movimentos").json()["itens"]
           if m["tipo"] == "CONSUMO_OP" and m["op"] == 100604][-1]
    r = client.post(f"/api/movimentos/{mov['id']}/estorno", json={"justificativa": "Lançado na OP errada"},
                    headers=h)
    assert r.status_code == 201, r.text
    assert "OP_DUPLICADA" not in _cods(client.post("/api/solicitacoes/validar", json=corpo, headers=h).json())
    assert c["id"]


# ================================================================ consumo misto (Itu + RJ na mesma OP)

@pytest.mark.parametrize("parte_itu", ["litu", "lmega60"])
def test_m1_consumo_misto_parte_em_itu_e_parte_no_rj(amb, parte_itu):
    """OP 100601 de 42 peças: 10 de um lote em Itu (RJ em Itu → SA do B2; Estoque Mega → "Fazer no Mega") e 32 do
    RJ no Rio, marcadas como consumo misto (sem OP_DUPLICADA)."""
    client, u, ids, fab = amb
    lote_itu = ids[parte_itu]
    medida = M_PECA
    prev = _previsto(client, u, lote_itu, medida, 10)
    c = _cortar_itu(client, u, _corte_itu(100601, lote_itu, consumo=prev, previsto=prev, pecas=10, consumo_misto=True))
    assert c["consumo_misto"] is True
    assert bool(c["sa_id"]) is (parte_itu == "litu")
    assert (c["instrucao_mega"] is None) is (parte_itu == "litu")
    h = entrar(client, u["itu"])
    corpo = corpo_solicitacao(ids["l33"], op=100601,
                              itens=[{"lote_id": ids["l33"], "modo": "CORTAR_RJ", "quantidade": 32}])
    sem_marca = _cods(client.post("/api/solicitacoes/validar", json=corpo, headers=h).json())
    # Eduardo, 2026-12-02: o corte em Itu conta para o OP_DUPLICADA, também o do Estoque Mega (que não tem SA)
    assert "OP_DUPLICADA" in sem_marca
    com_marca = _cods(client.post("/api/solicitacoes/validar", json={**corpo, "consumo_misto": True},
                                  headers=h).json())
    assert "OP_DUPLICADA" not in com_marca
    s = _pedir(client, u, {**corpo, "consumo_misto": True})[0]
    assert s["consumo_misto"]["itu_kg"] == pytest.approx(prev)
    assert s["consumo_misto"]["texto"].startswith("OP com consumo misto: Itu ")
    _cortar_rj(client, u, s["id"], [{"lote_id": ids["l33"], "pecas": 32, "peso_real_kg": round(s["peso_previsto_kg"],
                                                                                                1)}])
    cop = _cop_fechado(client, u)
    sas = _sas(client, u, op=100601)
    assert {x["origem"] for x in sas} == ({"CORTE_ITU", "COP"} if parte_itu == "litu" else {"COP"})
    for sa in sas:
        _fechar_sa(client, u, fab, sa["id"], 50901)
    _enviar_e_receber(client, u, cop["id"])
    assert _situacao(client, u, s["id"]) == "CONCLUIDA"
