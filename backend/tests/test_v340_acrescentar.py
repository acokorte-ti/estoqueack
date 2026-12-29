"""Atualização diária pelas planilhas (spec v3.38 §10.10): só acrescenta. Planilhas sintéticas da `test_carga`."""
import json
from datetime import date, datetime

import pytest

pytest.importorskip("openpyxl")
pytest.importorskip("fastapi")

from tests.test_carga import _planilhas, _rodar, base  # noqa: E402, F401 — `base` é fixture


def _plano(db, pasta):
    from app.carga import planilhas, plano
    from app.models import Liga
    ligas = {l.codigo: float(l.densidade) for l in db.query(Liga)}
    ctx = plano.Contexto(ligas, {78290: {"saldo_kg": 5198.0, "descricao": "IMP-H13 24X62MM"},
                                 1698: {"saldo_kg": 2240.042, "descricao": "IMP-H13 RETO"}},
                         "2026-11-03", lambda op: True, date(2026, 11, 20))
    e, h = planilhas.ler_estoque_2026(pasta)
    pl = plano.montar(ctx, e, h, planilhas.ler_geral(pasta), planilhas.ler_corte(pasta), planilhas.ler_sa(pasta))
    # a linha da 100700 (CH99ZZ) já nasce sem lote na planilha sintética: o aviso dela tem teste próprio
    pl.linhas_sem_pedido = [x for x in pl.linhas_sem_pedido if x[1].op != 100700]
    return pl


def _atualizar(pasta, *, liberados=(), importar=True, limite=60):
    from app.carga import acrescentar
    from app.core.db import SessionLocal
    with SessionLocal() as db:
        pl = _plano(db, pasta)
        d = acrescentar.comparar(db, pl, set(liberados))
        rel = acrescentar.relatorio(pl, d)
        json.dumps(rel)                       # o relatório é sempre dado simples
        if importar:
            acrescentar.gravar(db, pl, d, usuario_id=None, limite=limite)
            db.commit()
        return rel


def _editar(pasta, arquivo, aba, fazer):
    import openpyxl
    wb = openpyxl.load_workbook(pasta / arquivo)
    fazer(wb[aba])
    wb.save(pasta / arquivo)


def _baixar(ws, op, kg, total):
    """Mais uma baixa na linha do CH33K (coluna nova antes do TOTAL EM ESTOQUE da direita)."""
    from openpyxl.comments import Comment
    ws.insert_cols(9)
    ws["I2"] = kg
    ws["I2"].comment = Comment(f"Autor:\nOP {op}\n12/11", "x")
    ws["F2"], ws["J2"] = total, total


def _novidades(pasta):
    """O que chega depois da carga: baixa e corte novos no CH33K, contêiner CH50ZZ com um corte e item novo."""
    from openpyxl.comments import Comment

    from app.carga import planilhas as P

    def estoque(ws):
        _baixar(ws, 100800, 40, 780)
        ws.append(["CH50ZZ", "D2 40X200", 12.5, 6, 2000, 1900, 100, None, None, 1900])
        ws["G4"].comment = Comment("Autor:\nOP 100900\n14/11", "x")

    def historico(ws):
        ws.append([datetime(2026, 11, 10), "CH50ZZ", "D2 40X200", 6, 2000, None, None, None, None])

    def corte(ws):
        ws.append([datetime(2026, 11, 10), 100800, 19919, "32X99,5X60", None, 4, "H13 33X105", "CH33K",
                   "INFORMAR APÓS CORTE", "CLIENTE A", "04 PEÇAS COM 65MM COMPRIMENTO", datetime(2026, 12, 3), 4,
                   datetime(2026, 11, 12), "COP 620", 40, True, True, "Recebido em Itu"])
        ws.append([datetime(2026, 11, 12), 100900, 19920, "38X195X300", None, 2, "D2 40X200", "CH50ZZ",
                   "INFORMAR APÓS CORTE", "CLIENTE B", "02 PEÇAS COM 305MM COMPRIMENTO", datetime(2026, 12, 9), 2,
                   datetime(2026, 11, 14), "COP 620", 100, True, True, "Recebido em Itu"])

    def sa(ws):
        ws.append([datetime(2026, 11, 13), 100800, "CLIENTE A", 19919, "H13", "33X105", "CH33K", 4, 40, 12.5, 40001,
                   "SA PECA - CÓD.19919", 84669490, 0.12, 0, None, 3300])
        ws.append([datetime(2026, 11, 15), 100900, "CLIENTE B", 19920, "D2", "40X200", "CH50ZZ", 2, 100, 15, 40002,
                   "SA PECA - CÓD.19920", 84669490, 0.12, 0, None, 3300])

    def geral(ws):
        ws.append([95001, "IMP-H13 50X200MM", None, 0, "KG", 0, None, 0, None, None, None])
    _editar(pasta, P.ARQ_ESTOQUE, "ESTOQUE 2026", estoque)
    _editar(pasta, P.ARQ_ESTOQUE, "HISTORICO", historico)
    _editar(pasta, P.ARQ_CORTE, "CONTROLE - CORTE RJ", corte)
    _editar(pasta, P.ARQ_SA, P.ABAS_SA[-1], sa)
    _editar(pasta, P.ARQ_GERAL, "Estoque Geral", geral)


def _contar():
    from app.core.db import SessionLocal
    from app.models import CadastroSa, Cop, ItemMP, LiberacaoCorte, Lote, Movimento, SolicitacaoCorte
    with SessionLocal() as db:
        return {m.__tablename__: db.query(m).count()
                for m in (Lote, Movimento, SolicitacaoCorte, LiberacaoCorte, Cop, CadastroSa, ItemMP)}


def _lote(db, ct, trecho):
    from sqlalchemy import select

    from app.models import Conteiner, ItemMP, Lote
    return db.scalar(select(Lote).join(Conteiner, Lote.conteiner_id == Conteiner.id).join(ItemMP)
                     .where(Conteiner.codigo == ct, ItemMP.descricao.contains(trecho)))


def test_sem_novidade_nao_grava_nada(base, tmp_path):  # noqa: F811
    _planilhas(tmp_path)
    _rodar(tmp_path)
    antes = _contar()
    rel = _atualizar(tmp_path)
    assert _contar() == antes
    assert not (rel["lotes"] or rel["baixas"] or rel["solicitacoes"] or rel["sas"] or rel["itens"]), rel
    assert rel["conferir"] == [] and rel["aguardando_conferencia"] == {}


def test_conteiner_novo_espera_a_conferencia(base, tmp_path):  # noqa: F811
    from app.core.db import SessionLocal
    from app.models import SolicitacaoCorte
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _novidades(tmp_path)
    rel = _atualizar(tmp_path)
    assert [x["kg"] for x in rel["aguardando_conferencia"]["CH50ZZ"]] == [1900]
    assert [(b["op"], b["kg"]) for b in rel["baixas"]] == [(100800, 40)]
    assert [s["op"] for s in rel["solicitacoes"]] == [100800] and [s["op"] for s in rel["sas"]] == [100800]
    with SessionLocal() as db:
        assert _lote(db, "CH50ZZ", "40X200") is None
        assert db.query(SolicitacaoCorte).filter_by(op=100900).count() == 0
        assert float(_lote(db, "CH33K", "33X105").saldo_kg) == 780


def test_conteiner_liberado_entra_com_corte_cop_e_sa(base, tmp_path):  # noqa: F811
    from sqlalchemy import select

    from app.core.db import SessionLocal
    from app.models import CadastroSa, Cop, ItemMP, Movimento, SolicitacaoCorte
    _planilhas(tmp_path)
    _rodar(tmp_path)
    antes = _contar()
    _novidades(tmp_path)
    previa = _atualizar(tmp_path, liberados=["CH50ZZ"], importar=False)
    assert _contar() == antes and previa["lotes"][0]["kg"] == 1900
    _atualizar(tmp_path, liberados=["CH50ZZ"])
    depois = _contar()
    with SessionLocal() as db:
        novo = _lote(db, "CH50ZZ", "40X200")
        assert (float(novo.saldo_kg), float(novo.peso_inicial_kg), novo.pecas_iniciais) == (1900, 2000, 6)
        assert float(novo.custo_kg) == 12.5 and novo.conteiner.data_entrada == date(2026, 11, 10)
        movs = db.scalars(select(Movimento).where(Movimento.lote_id == novo.id).order_by(Movimento.id)).all()
        assert [(m.tipo, float(m.kg)) for m in movs] == [("ENTRADA", 2000), ("SAIDA_CORTE_RJ", -100)]
        # a baixa fica ligada ao corte, e os dois cortes ao mesmo COP
        s = db.scalar(select(SolicitacaoCorte).where(SolicitacaoCorte.op == 100900))
        assert movs[1].solicitacao_id == s.id and movs[1].liberacao_id == s.liberacoes[0].id
        cop = db.scalar(select(Cop).where(Cop.numero == 620))
        assert len(cop.itens) == 2 and cop.situacao == "RECEBIDO"
        sa = db.scalar(select(CadastroSa).where(CadastroSa.op == 100900))
        assert (sa.sa_codigo, sa.lote_id, sa.solicitacao_id, sa.nf.numero) == (40002, novo.id, s.id, "3300")
        assert db.scalar(select(ItemMP).where(ItemMP.codigo_mega == 95001)) is not None
    # a segunda rodada não duplica nada
    rel = _atualizar(tmp_path, liberados=["CH50ZZ"])
    assert _contar() == depois and rel["conferir"] == []


def test_nao_mexe_no_que_foi_lancado_no_sistema(base, tmp_path):  # noqa: F811
    """Corte lançado no sistema com peso diferente do da planilha: o sistema fica como está e a diferença é avisada."""
    from app.core.db import SessionLocal
    from app.services import movimentos
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with SessionLocal() as db:
        lote = _lote(db, "CH33K", "33X105")
        movimentos.lancar(db, lote, "SAIDA_CORTE_RJ", -55, usuario_id=None, op=100800)
        movimentos.lancar(db, lote, "SAIDA_CORTE_RJ", -20, usuario_id=None, op=100999)     # ainda não está na planilha
        db.commit()
    _novidades(tmp_path)
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == []
    assert [(c["tipo"], c["op"], c["kg_planilha"], c["kg_sistema"]) for c in rel["conferir"]
            if c["tipo"] == "PESO_DIFERENTE"] == [("PESO_DIFERENTE", 100800, 40.0, 55.0)]
    with SessionLocal() as db:
        assert float(_lote(db, "CH33K", "33X105").saldo_kg) == 820 - 55 - 20


def test_corte_aberto_no_sistema_nao_e_baixado_pela_planilha(base, tmp_path):  # noqa: F811
    """A OP 100664 está na Fila RJ do sistema; a planilha já traz a baixa: quem baixa é o registro do corte."""
    from app.carga import planilhas as P
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _editar(tmp_path, P.ARQ_ESTOQUE, "ESTOQUE 2026", lambda ws: _baixar(ws, 100664, 30, 790))
    antes = _contar()
    rel = _atualizar(tmp_path)
    assert _contar() == antes
    assert [c["tipo"] for c in rel["em_andamento"]] == ["CORTE_ABERTO_NO_SISTEMA"] and rel["conferir"] == []


def test_baixa_maior_que_o_saldo_e_peso_inicial_mudado(base, tmp_path):  # noqa: F811
    from app.carga import planilhas as P
    from app.core.db import SessionLocal
    from app.services import movimentos
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with SessionLocal() as db:
        movimentos.lancar(db, _lote(db, "CH33K", "33X105"), "SAIDA_CORTE_RJ", -800, usuario_id=None, op=100999)
        db.commit()

    def estoque(ws):
        _baixar(ws, 100800, 40, 780)
        ws["E3"], ws["F3"], ws["J3"] = 600, 600, 600
    _editar(tmp_path, P.ARQ_ESTOQUE, "ESTOQUE 2026", estoque)
    antes = _contar()
    rel = _atualizar(tmp_path)
    assert _contar() == antes
    assert {c["tipo"] for c in rel["conferir"]} == {"SALDO_NAO_COMPORTA", "SALDO_DIFERENTE"}


def test_mesma_baixa_com_outra_op_nao_duplica(base, tmp_path):  # noqa: F811
    from app.carga import planilhas as P
    from app.core.db import SessionLocal
    from app.services import movimentos
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with SessionLocal() as db:
        movimentos.lancar(db, _lote(db, "CH33K", "33X105"), "SAIDA_CORTE_RJ", -40, usuario_id=None, op=100808)
        db.commit()
    _editar(tmp_path, P.ARQ_ESTOQUE, "ESTOQUE 2026", lambda ws: _baixar(ws, 100800, 40, 780))
    antes = _contar()
    rel = _atualizar(tmp_path)
    assert _contar() == antes and [c["tipo"] for c in rel["conferir"]] == ["OP_DIFERENTE"]


def test_op_errada_na_planilha_vale_a_do_corte_sem_baixa(base, tmp_path):  # noqa: F811
    """Corte registrado no lote e sem a baixa; a planilha traz a baixa de mesmo peso com outra OP: é a do corte."""
    from sqlalchemy import select

    from app.carga import planilhas as P
    from app.core.db import SessionLocal
    from app.models import LiberacaoCorte, Movimento, SolicitacaoCorte
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with SessionLocal() as db:
        lote = _lote(db, "CH33K", "33X105")
        s = SolicitacaoCorte(op=100801, lote_id=lote.id, modo="TRAZER_INTEIRA", quantidade=1, formato="RETANGULAR",
                             peso_previsto_kg=40, situacao="CONCLUIDA")
        db.add(s)
        db.flush()
        db.add(LiberacaoCorte(solicitacao_id=s.id, lote_id=lote.id, pecas=1, peso_real_kg=40,
                              data_corte=date(2026, 11, 12)))
        db.commit()
    _editar(tmp_path, P.ARQ_ESTOQUE, "ESTOQUE 2026", lambda ws: _baixar(ws, 199892, 40, 780))
    rel = _atualizar(tmp_path)
    assert [(b["op"], b["op_na_planilha"], b["kg"]) for b in rel["baixas"]] == [(100801, 199892, 40)]
    with SessionLocal() as db:
        m = db.scalars(select(Movimento).order_by(Movimento.id.desc())).first()
        assert (m.op, float(m.kg)) == (100801, -40) and m.liberacao_id and "OP 199892" in m.justificativa
        assert float(_lote(db, "CH33K", "33X105").saldo_kg) == 780
    antes = _contar()
    segunda = _atualizar(tmp_path)
    assert _contar() == antes and segunda["baixas"] == [] and segunda["conferir"] == []


def test_sa_so_entra_com_corte_da_planilha(base, tmp_path):  # noqa: F811
    """SA de sobra RETO cortada em Itu sem lançamento no sistema: entra na lista, não no cadastro. SA de OP ainda na
    Fila RJ: o sistema gera quando o COP fechar."""
    from app.carga import planilhas as P
    _planilhas(tmp_path)
    _rodar(tmp_path)

    def sa(ws):
        for op, cod, mat in ((100950, 40010, "RETO"), (100664, 40011, "33X105")):
            ws.append([datetime(2026, 11, 13), op, "CLIENTE", 1, "H13", mat, "CH33K", 4, 40, 12.5, cod, "SA PECA",
                       84669490, 0.12, 0, None, None])
    _editar(tmp_path, P.ARQ_SA, P.ABAS_SA[-1], sa)
    antes = _contar()
    rel = _atualizar(tmp_path)
    assert _contar() == antes and rel["sas"] == []
    assert [(c["tipo"], c["op"], c["kg"]) for c in rel["conferir"]] == [("SA_SEM_CORTE", 100950, 40.0)]
    assert [(c["tipo"], c["op"]) for c in rel["em_andamento"]] == [("SA_A_FAZER_NO_SISTEMA", 100664)]


# ---- v3.36: o que a revisão de 2026-12-28 achou para as rodadas seguintes


def _db():
    from app.core.db import SessionLocal
    return SessionLocal()


def _usuario(db):
    from app.models import Usuario
    return db.query(Usuario).first()


def _saldo(ct="CH33K", trecho="33X105"):
    with _db() as db:
        return float(_lote(db, ct, trecho).saldo_kg)


def _tipos(rel):
    return [c["tipo"] for c in rel["conferir"] + rel["em_andamento"]]


def _registrar(op, kg):
    """O RJ registra o corte pela regra do sistema (T10)."""
    from app.core.config import get_config
    from app.models import SolicitacaoCorte
    from app.services import solicitacoes as svc
    with _db() as db:
        s = db.query(SolicitacaoCorte).filter_by(op=op).one()
        e = svc.CorteEntrada([svc.LinhaCorte(s.lote_id, s.quantidade, kg)])
        e.confirmacoes = {o.codigo: "ciente" for o in svc.validar_corte(db, get_config(), s, e).resultado.ocorrencias}
        s = svc.registrar_corte(db, get_config(), s.id, e, usuario=_usuario(db), ip=None)
        return s.id, s.liberacoes[0].id


def _corte_sem_baixa(op, kg):
    from app.models import LiberacaoCorte, SolicitacaoCorte
    with _db() as db:
        lote = _lote(db, "CH33K", "33X105")
        s = SolicitacaoCorte(op=op, lote_id=lote.id, modo="TRAZER_INTEIRA", quantidade=1, formato="RETANGULAR",
                             peso_previsto_kg=kg, situacao="CONCLUIDA")
        db.add(s)
        db.flush()
        db.add(LiberacaoCorte(solicitacao_id=s.id, lote_id=lote.id, pecas=1, peso_real_kg=kg,
                              data_corte=date(2026, 11, 12)))
        db.commit()


def _estoque(pasta, fazer):
    from app.carga import planilhas as P
    _editar(pasta, P.ARQ_ESTOQUE, "ESTOQUE 2026", fazer)


def _linha_aberta(ws, op=100800):
    ws.append([datetime(2026, 11, 10), op, 19919, "32X99,5X60", None, 4, "H13 33X105", "CH33K", "INFORMAR APÓS CORTE",
               "CLIENTE A", "04 PEÇAS COM 65MM COMPRIMENTO", datetime(2026, 12, 3), None, None, "EM PROCESSO", None,
               False, False, "Normal"])


@pytest.mark.parametrize("caso", ["planilha", "medida", "local", "conteiner"])
def test_conteiner_ja_gravado_nao_entra_de_novo(base, tmp_path, caso):  # noqa: F811
    """O contêiner continua na lista de liberados e o material é corrigido na planilha ou na T27."""
    from app.services import correcao_estoque
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _novidades(tmp_path)
    _atualizar(tmp_path, liberados=["CH50ZZ"])
    if caso == "planilha":
        _estoque(tmp_path, lambda ws: ws.__setitem__("B4", "D2 42X200"))
    else:
        dados = {"medida": {"largura": 203, "descricao": "D2 40X203"}, "local": {"local_fisico": "ITU"},
                 "conteiner": {"conteiner": "CH51ZZ"}}[caso]
        with _db() as db:
            lote = _lote(db, "CH50ZZ", "40X200")
            p = correcao_estoque.validar(db, lote, dados)
            correcao_estoque.gravar(db, lote.id, dados, observacao="x", usuario=_usuario(db), ip=None,
                                    confirmacoes={o.codigo: "ok" for o in p.resultado.ocorrencias})
    antes = _contar()
    rel = _atualizar(tmp_path, liberados=["CH50ZZ"])
    assert _contar() == antes and "MATERIAL_NOVO_NO_CONTEINER" in _tipos(rel)


def test_linhas_da_mesma_familia_trocadas_de_ordem(base, tmp_path):  # noqa: F811
    """H13 e 1.2344 da mesma bitola no contêiner: cada linha é do lote da própria liga, em qualquer ordem."""
    from openpyxl.comments import Comment

    from app.carga import planilhas as P
    from app.models import SolicitacaoCorte
    a, b = "H13 55x610x3880-5025", "1.2344 55x610x4995-5404"
    _planilhas(tmp_path)
    _rodar(tmp_path)

    def novas(ws):
        ws.append(["CH60ZZ", a, 15, 2, 2390, 2390, None, None, 2390])
        ws.append(["CH60ZZ", b, 15, 2, 2864, 2864, None, None, 2864])
    _estoque(tmp_path, novas)
    _atualizar(tmp_path, liberados=["CH60ZZ"])

    def trocar(ws):
        for col, x, y in zip("ABCDEFGHI", ["CH60ZZ", b, 15, 2, 2864, 2764, 100, None, 2764],
                             ["CH60ZZ", a, 15, 2, 2390, 2390, None, None, 2390], strict=True):
            ws[f"{col}4"], ws[f"{col}5"] = x, y
        ws["G4"].comment = Comment("Autor:\nOP 100950\n14/11", "x")
    _estoque(tmp_path, trocar)

    def pedido(ws):
        _linha_aberta(ws, 100951)
        ws.cell(ws.max_row, 7).value, ws.cell(ws.max_row, 8).value = "1.2344 55X610", "CH60ZZ"
        _cortada(ws, 100950, 100, ct="CH60ZZ", mp="1.2344 55X610")
    _editar(tmp_path, P.ARQ_CORTE, "CONTROLE - CORTE RJ", pedido)
    rel = _atualizar(tmp_path)
    assert (_saldo("CH60ZZ", "4995"), _saldo("CH60ZZ", "3880")) == (2764, 2390) and _tipos(rel) == []
    with _db() as db:
        s = db.query(SolicitacaoCorte).filter_by(op=100951).one()
        assert "4995" in _lote(db, "CH60ZZ", "4995").item.descricao and s.lote_id == _lote(db, "CH60ZZ", "4995").id


def test_pedido_aberto_e_baixado_na_mesma_rodada(base, tmp_path):  # noqa: F811
    from app.carga import planilhas as P
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _estoque(tmp_path, lambda ws: _baixar(ws, 100800, 40, 780))
    _editar(tmp_path, P.ARQ_CORTE, "CONTROLE - CORTE RJ", _linha_aberta)
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and [s["op"] for s in rel["solicitacoes"]] == [100800]
    assert _tipos(rel) == ["CORTE_ABERTO_NO_SISTEMA"]
    _registrar(100800, 40)
    assert _saldo() == 780 and _atualizar(tmp_path)["baixas"] == [] and _saldo() == 780


def test_conteiner_novo_com_baixa_de_op_aberta(base, tmp_path):  # noqa: F811
    from openpyxl.comments import Comment
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _novidades(tmp_path)
    _estoque(tmp_path, lambda ws: setattr(ws["G4"], "comment", Comment("Autor:\nOP 100664\n14/11", "x")))
    rel = _atualizar(tmp_path, liberados=["CH50ZZ"])
    assert "CORTE_ABERTO_NO_SISTEMA" in _tipos(rel) and _saldo("CH50ZZ", "40X200") == 2000


@pytest.mark.parametrize("registrado_antes", [True, False])
def test_op_desconhecida_em_lote_com_corte_de_outra_op(base, tmp_path, registrado_antes):  # noqa: F811
    """OP digitada errada na planilha, com peso um pouco diferente: a baixa espera, senão sai duas vezes do lote."""
    _planilhas(tmp_path)
    _rodar(tmp_path)
    if registrado_antes:
        _registrar(100664, 42)
    _estoque(tmp_path, lambda ws: _baixar(ws, 100646, 40, 780))
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and _tipos(rel) == ["OP_SEM_CORTE"]
    if not registrado_antes:
        _registrar(100664, 42)
    assert _atualizar(tmp_path)["baixas"] == [] and _saldo() == 778


@pytest.mark.parametrize("caso", ["peso mudou", "outro corte da OP certa", "duas baixas para um corte"])
def test_baixa_com_op_corrigida_nao_entra_de_novo(base, tmp_path, caso):  # noqa: F811
    from openpyxl.comments import Comment

    from app.services import movimentos
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _corte_sem_baixa(100801, 40)
    if caso == "duas baixas para um corte":
        def duas(ws):
            ws.insert_cols(9, 2)
            for c, op in (("I2", 199892), ("J2", 100893)):
                ws[c] = 40
                ws[c].comment = Comment(f"Autor:\nOP {op}\n12/11", "x")
            ws["F2"], ws["K2"] = 740, 740
        _estoque(tmp_path, duas)
        _atualizar(tmp_path)
        antes = _saldo()
        assert _atualizar(tmp_path)["baixas"] == [] and _saldo() == antes
        return
    _estoque(tmp_path, lambda ws: _baixar(ws, 199892, 40, 780))
    _atualizar(tmp_path)
    if caso == "peso mudou":
        def mudar(ws):
            ws["I2"], ws["F2"], ws["J2"] = 42, 778, 778
        _estoque(tmp_path, mudar)
        rel = _atualizar(tmp_path)
        assert rel["baixas"] == [] and _tipos(rel) == ["PESO_DIFERENTE"] and _saldo() == 780
    else:
        with _db() as db:
            movimentos.lancar(db, _lote(db, "CH33K", "33X105"), "SAIDA_CORTE_RJ", -10, usuario_id=None, op=100801)
            db.commit()
        rel = _atualizar(tmp_path)
        assert rel["baixas"] == [] and _tipos(rel) == [] and _saldo() == 770


def test_saldo_ja_ajustado_segura_a_baixa(base, tmp_path):  # noqa: F811
    from app.models import SolicitacaoCorte
    from app.services import operacoes, solicitacoes
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with _db() as db:
        s = db.query(SolicitacaoCorte).filter_by(op=100664).one()
        solicitacoes.cancelar(db, s.id, "x", usuario=_usuario(db), ip=None)
        operacoes.ajustar(db, _lote(db, "CH33K", "33X105").id, 780, "contagem", usuario=_usuario(db), ip=None)
    _estoque(tmp_path, lambda ws: _baixar(ws, 100800, 40, 780))
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and _tipos(rel) == ["BAIXA_JA_AJUSTADA"] and _saldo() == 780


@pytest.mark.parametrize("na_planilha", [100664, 100670])
def test_op_trocada_no_sistema(base, tmp_path, na_planilha):  # noqa: F811
    """OP e peso corrigidos no COP (T11): a planilha pode estar com a OP antiga ou com a nova."""
    from app.models import LiberacaoCorte, SolicitacaoCorte
    from app.services import movimentos
    _planilhas(tmp_path)
    _rodar(tmp_path)
    sid, lib_id = _registrar(100664, 30)
    with _db() as db:                         # o que `cops.editar_item` grava
        db.get(SolicitacaoCorte, sid).op = 100670
        db.get(LiberacaoCorte, lib_id).peso_real_kg = 35
        movimentos.lancar(db, _lote(db, "CH33K", "33X105"), "AJUSTE_INVENTARIO", -5, usuario_id=None, op=100670,
                          solicitacao_id=sid, liberacao_id=lib_id)
        db.commit()
    _estoque(tmp_path, lambda ws: _baixar(ws, na_planilha, 35, 785))
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and _saldo() == 785
    assert ("OP_DIFERENTE" in _tipos(rel)) == (na_planilha == 100664)


def test_corte_estornado_no_sistema_nao_volta_pela_planilha(base, tmp_path):  # noqa: F811
    from app.models import Movimento
    from app.services import operacoes, solicitacoes
    _planilhas(tmp_path)
    _rodar(tmp_path)
    sid, _ = _registrar(100664, 30)
    with _db() as db:
        m = db.query(Movimento).filter_by(op=100664, tipo="SAIDA_CORTE_RJ").one()
        operacoes.estornar(db, m.id, "corte errado", usuario=_usuario(db), ip=None)
        solicitacoes.cancelar(db, sid, "não cortar", usuario=_usuario(db), ip=None)
    _estoque(tmp_path, lambda ws: _baixar(ws, 100664, 30, 790))
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and "CORTE_ESTORNADO" in _tipos(rel) and _saldo() == 820


def test_op_corrigida_no_controle_nao_duplica_o_pedido(base, tmp_path):  # noqa: F811
    from app.carga import planilhas as P
    _planilhas(tmp_path)
    _rodar(tmp_path)

    def trocar(ws):
        for r in range(1, ws.max_row + 1):
            if ws.cell(r, 2).value == 100664:
                ws.cell(r, 2).value = 100665
    _editar(tmp_path, P.ARQ_CORTE, "CONTROLE - CORTE RJ", trocar)
    antes = _contar()
    rel = _atualizar(tmp_path)
    assert _contar() == antes and "OP_TROCADA" in _tipos(rel)


def test_cop_com_parte_em_transito_e_sa_com_codigo_depois(base, tmp_path):  # noqa: F811
    """COP com um item recebido e outro a caminho continua recebível; o SA que ganha o código no dia seguinte fica
    ligado ao corte e ao item do COP."""
    from app.carga import planilhas as P
    from app.models import CadastroSa, Cop, SolicitacaoCorte
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _novidades(tmp_path)
    codigos = {}

    def a_caminho(ws):
        ws.cell(ws.max_row, 18).value = False

    def sem_codigo(ws):
        for r in range(1, ws.max_row + 1):
            if ws.cell(r, 2).value == 100900:
                codigos[r] = ws.cell(r, 11).value
                ws.cell(r, 11).value = None
    _editar(tmp_path, P.ARQ_CORTE, "CONTROLE - CORTE RJ", a_caminho)
    _editar(tmp_path, P.ARQ_SA, P.ABAS_SA[-1], sem_codigo)
    _atualizar(tmp_path, liberados=["CH50ZZ"])
    with _db() as db:
        cop = db.query(Cop).filter_by(numero=620).one()
        assert cop.situacao == "RECEBIDO_PARCIAL" and cop.recebido_em is None
        assert {i.situacao for i in cop.itens} == {"RECEBIDO", "EM_TRANSITO"}

    def com_codigo(ws):
        for r, cod in codigos.items():
            ws.cell(r, 11).value = cod
    _editar(tmp_path, P.ARQ_SA, P.ABAS_SA[-1], com_codigo)
    assert [s["op"] for s in _atualizar(tmp_path)["sas"]] == [100900]
    with _db() as db:
        s = db.query(SolicitacaoCorte).filter_by(op=100900).one()
        sa = db.query(CadastroSa).filter_by(op=100900).one()
        assert sa.solicitacao_id == s.id and sa.cop_item.liberacao_id == s.liberacoes[0].id
        assert sa.cop_item.nf_id == sa.nf_id is not None


def _cortada(ws, op, kg, *, ct="CH33K", mp="H13 33X105", item=19919, pecas=4, cop=620):
    ws.append([datetime(2026, 11, 10), op, item, "32X99,5X60", None, pecas, mp, ct, "INFORMAR APÓS CORTE", "CLIENTE A",
               "04 PEÇAS COM 65MM COMPRIMENTO", datetime(2026, 12, 3), pecas, datetime(2026, 11, 12), f"COP {cop}", kg,
               True, True, "Recebido em Itu"])


def _sa(ws, op, kg, codigo, *, ct="CH33K", pecas=4, nf=3300):
    ws.append([datetime(2026, 11, 13), op, "CLIENTE A", 19919, "H13", "33X105", ct, pecas, kg, 12.5, codigo,
               "SA PECA - CÓD.19919", 84669490, 0.12, 0, None, nf])


def _baixas(ws, *itens, saldo):
    """Mais baixas (OP ou lista de OPs, kg) na linha do CH33K, em colunas novas."""
    from openpyxl.comments import Comment
    if itens:
        ws.insert_cols(9, len(itens))
    for n, (op, kg) in enumerate(itens):
        c = ws.cell(2, 9 + n)
        c.value = kg
        c.comment = Comment("Autor:\n" + " / ".join(f"OP {o}" for o in (op if isinstance(op, list) else [op])) +
                            "\n12/11", "x")
    total = max(c.column for c in ws[1] if "TOTAL" in str(c.value))
    ws["F2"], ws.cell(2, total).value = saldo, saldo


def _corte(pasta, fazer):
    from app.carga import planilhas as P
    _editar(pasta, P.ARQ_CORTE, "CONTROLE - CORTE RJ", fazer)


def _sas(pasta, fazer):
    from app.carga import planilhas as P
    _editar(pasta, P.ARQ_SA, P.ABAS_SA[-1], fazer)


@pytest.mark.parametrize("aberta", [True, False])
def test_op_trocada_na_t08_nao_volta_pela_planilha(base, tmp_path, aberta):  # noqa: F811
    """Trocar OP no sistema com a planilha igual: pedido, corte, item do COP e SA não entram de novo."""
    from app.models import SolicitacaoCorte
    from app.services import auditoria
    _planilhas(tmp_path)
    _rodar(tmp_path)
    velha = 100664 if aberta else 100592
    with _db() as db:                         # o que `solicitacoes.trocar_op` grava
        s = db.query(SolicitacaoCorte).filter_by(op=velha).one()
        s.op, s.item_codigo = 100670, 777
        auditoria.registrar(db, "SOLICITACAO_OP_TROCADA", usuario_id=None, entidade="solicitacao", entidade_id=s.id,
                            antes={"op": velha}, depois={"op": 100670})
        db.commit()
    antes = _contar()
    rel = _atualizar(tmp_path)
    assert _contar() == antes and rel["solicitacoes"] == [] and "OP_TROCADA" in _tipos(rel)


@pytest.mark.parametrize("kg", [40, 42])
def test_op_corrigida_nas_planilhas_depois_do_lancamento(base, tmp_path, kg):  # noqa: F811
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _estoque(tmp_path, lambda ws: _baixar(ws, 100646, 40, 780))
    _corte(tmp_path, lambda ws: _cortada(ws, 100646, 40))
    _sas(tmp_path, lambda ws: _sa(ws, 100646, 40, 40001))
    rel = _atualizar(tmp_path)
    assert len(rel["baixas"]) == len(rel["solicitacoes"]) == len(rel["sas"]) == 1

    def estoque(ws):
        from openpyxl.comments import Comment
        ws["I2"], ws["F2"], ws["J2"] = kg, 820 - kg, 820 - kg
        ws["I2"].comment = Comment("Autor:\nOP 100647\n12/11", "x")

    def corte(ws):
        ws.cell(ws.max_row, 2).value, ws.cell(ws.max_row, 16).value = 100647, kg

    def sa(ws):
        ws.cell(ws.max_row, 2).value = 100647
    _estoque(tmp_path, estoque)
    _corte(tmp_path, corte)
    _sas(tmp_path, sa)
    antes = _contar()
    rel = _atualizar(tmp_path)
    assert _contar() == antes and {"OP_TROCADA", "OP_DIFERENTE"} <= set(_tipos(rel)) and _saldo() == 780


def test_ajuste_segura_so_a_baixa_que_ele_ja_descontou(base, tmp_path):  # noqa: F811
    """Contagem de 820 para 780 (os 40 kg da OP 100800); no dia seguinte chega outra baixa, maior."""
    from app.services import operacoes
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with _db() as db:
        operacoes.ajustar(db, _lote(db, "CH33K", "33X105").id, 780, "contagem", usuario=_usuario(db), ip=None)
    _corte(tmp_path, lambda ws: (_cortada(ws, 100800, 40), _cortada(ws, 100801, 90)))
    _estoque(tmp_path, lambda ws: _baixas(ws, (100800, 40), (100801, 90), saldo=690))
    for _ in range(2):
        rel = _atualizar(tmp_path)
        assert _saldo() == 690 and "BAIXA_JA_AJUSTADA" in _tipos(rel)
        assert 100800 not in [s["op"] for s in rel["solicitacoes"]]


@pytest.mark.parametrize("caso", ["perda na contagem", "peso diferente"])
def test_diferenca_antiga_no_lote_nao_trava_as_baixas(base, tmp_path, caso):  # noqa: F811
    from app.services import operacoes
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _corte(tmp_path, lambda ws: _cortada(ws, 100800, 40))
    if caso == "peso diferente":
        _registrar(100664, 60)
        _estoque(tmp_path, lambda ws: _baixas(ws, (100664, 45), (100800, 40), saldo=735))
        esperado = 720
    else:
        with _db() as db:
            operacoes.ajustar(db, _lote(db, "CH33K", "33X105").id, 790, "contagem", usuario=_usuario(db), ip=None)
        _estoque(tmp_path, lambda ws: _baixas(ws, (100800, 40), saldo=780))
        esperado = 750
    rel = _atualizar(tmp_path)
    assert [b["op"] for b in rel["baixas"]] == [100800] and _saldo() == esperado
    assert _tipos(rel) == ["PESO_DIFERENTE" if caso == "peso diferente" else "SALDO_DIFERENTE"]


def test_mesma_baixa_com_op_refeita_no_sistema(base, tmp_path):  # noqa: F811
    """A 100664 foi cancelada e refeita como 100670 no sistema (42 kg); a planilha segue com a 100664 (40 kg)."""
    from app.models import SolicitacaoCorte
    from app.services import movimentos, solicitacoes
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with _db() as db:
        s = db.query(SolicitacaoCorte).filter_by(op=100664).one()
        solicitacoes.cancelar(db, s.id, "x", usuario=_usuario(db), ip=None)
        movimentos.lancar(db, _lote(db, "CH33K", "33X105"), "SAIDA_CORTE_RJ", -42, usuario_id=None, op=100670)
        db.commit()
    _estoque(tmp_path, lambda ws: _baixar(ws, 100664, 40, 780))
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and _tipos(rel) == ["OP_DIFERENTE"] and _saldo() == 778


def test_celula_com_duas_ops_e_uma_ja_no_sistema(base, tmp_path):  # noqa: F811
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _registrar(100664, 15)
    _corte(tmp_path, lambda ws: _cortada(ws, 100801, 25))
    _estoque(tmp_path, lambda ws: _baixas(ws, ([100801, 100664], 40), saldo=780))
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and _tipos(rel) == ["VARIAS_OPS"] and _saldo() == 805


def test_op_certa_nao_e_trocada_pela_de_outro_corte_de_mesmo_peso(base, tmp_path):  # noqa: F811
    from app.models import Movimento
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _corte(tmp_path, lambda ws: _cortada(ws, 100801, 40))
    assert _tipos(_atualizar(tmp_path)) == ["CORTE_SEM_BAIXA"]
    _corte(tmp_path, lambda ws: _cortada(ws, 100800, 40, pecas=5))
    _estoque(tmp_path, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    rel = _atualizar(tmp_path)
    assert [(b["op"], b["op_na_planilha"]) for b in rel["baixas"]] == [(100800, 100800)]
    _estoque(tmp_path, lambda ws: _baixas(ws, (100801, 40), saldo=740))       # a baixa da outra chega depois
    rel = _atualizar(tmp_path)
    assert [b["op"] for b in rel["baixas"]] == [100801] and _tipos(rel) == [] and _saldo() == 740
    with _db() as db:
        for m in db.query(Movimento).filter(Movimento.op.in_((100800, 100801))):
            assert m.liberacao_id and m.solicitacao_id


def test_pedido_aberto_depois_da_baixa(base, tmp_path):  # noqa: F811
    from app.models import SolicitacaoCorte
    from app.services import solicitacoes
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with _db() as db:
        s = db.query(SolicitacaoCorte).filter_by(op=100664).one()
        solicitacoes.cancelar(db, s.id, "x", usuario=_usuario(db), ip=None)
    _estoque(tmp_path, lambda ws: _baixar(ws, 100800, 40, 780))
    assert [b["op"] for b in _atualizar(tmp_path)["baixas"]] == [100800]
    _corte(tmp_path, _linha_aberta)
    rel = _atualizar(tmp_path)
    assert rel["solicitacoes"] == [] and _tipos(rel) == ["PEDIDO_JA_BAIXADO"]


def test_op_antiga_cortada_de_verdade_depois_da_troca(base, tmp_path):  # noqa: F811
    from app.models import SolicitacaoCorte
    from app.services import auditoria
    _planilhas(tmp_path)
    _rodar(tmp_path)
    sid, _ = _registrar(100664, 30)
    with _db() as db:
        db.get(SolicitacaoCorte, sid).op = 100670
        auditoria.registrar(db, "SOLICITACAO_OP_TROCADA", usuario_id=None, entidade="solicitacao", entidade_id=sid,
                            antes={"op": 100664}, depois={"op": 100670})
        db.commit()

    def corte(ws):
        for r in range(1, ws.max_row + 1):
            if ws.cell(r, 2).value == 100664:
                ws.cell(r, 2).value = 100670
        _cortada(ws, 100664, 50, pecas=7, item=555)
    _corte(tmp_path, corte)
    _estoque(tmp_path, lambda ws: _baixas(ws, (100670, 30), (100664, 50), saldo=740))
    rel = _atualizar(tmp_path)
    assert [b["op"] for b in rel["baixas"]] == [100664] == [s["op"] for s in rel["solicitacoes"]] and _saldo() == 740


def test_op_errada_ja_corrigida_vira_corte_de_verdade(base, tmp_path):  # noqa: F811
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _corte_sem_baixa(100801, 40)
    _estoque(tmp_path, lambda ws: _baixar(ws, 199892, 40, 780))
    _atualizar(tmp_path)

    def corrigir(ws):
        from openpyxl.comments import Comment
        ws["I2"].comment = Comment("Autor:\nOP 100801\n12/11", "x")
        _baixas(ws, (199892, 60), saldo=720)
    _estoque(tmp_path, corrigir)
    _corte(tmp_path, lambda ws: _cortada(ws, 199892, 60))
    rel = _atualizar(tmp_path)
    assert [b["op"] for b in rel["baixas"]] == [199892] and _saldo() == 720


def test_op_so_com_sa_na_planilha_e_corte_parcial(base, tmp_path):  # noqa: F811
    """OP sem linha no Controle de Corte, mas com SA no contêiner, está confirmada. Corte parcial que veio da planilha
    sem a baixa: a baixa de mesmo peso que chega depois é dele, com o pedido ainda aberto."""
    from app.models import SolicitacaoCorte
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _corte_sem_baixa(100801, 25)
    with _db() as db:
        db.query(SolicitacaoCorte).filter_by(op=100801).one().situacao = "CORTADA_PARCIAL"
        db.commit()
    _sas(tmp_path, lambda ws: _sa(ws, 199891, 70, 40001))
    _estoque(tmp_path, lambda ws: _baixas(ws, (199891, 70), (100801, 25), saldo=725))
    rel = _atualizar(tmp_path)
    assert {b["op"] for b in rel["baixas"]} == {199891, 100801} and _saldo() == 725


def test_sa_de_cada_corte_no_seu_item_do_cop(base, tmp_path):  # noqa: F811
    """Mesma OP e contêiner em dois cortes: o SA vai para o de mesmas peças e peso, em qualquer ordem; o que ganha o
    código depois também entra."""
    from app.models import CadastroSa
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _corte(tmp_path, lambda ws: (_cortada(ws, 100800, 100, pecas=2), _cortada(ws, 100800, 60, pecas=1, cop=621)))
    _estoque(tmp_path, lambda ws: _baixas(ws, (100800, 100), (100800, 60), saldo=660))
    _sas(tmp_path, lambda ws: (_sa(ws, 100800, 60, 40001, pecas=1, nf=3301), _sa(ws, 100800, 100, None, pecas=2)))
    assert [s["op"] for s in _atualizar(tmp_path)["sas"]] == [100800]

    def codigo(ws):
        ws.cell(ws.max_row, 11).value = 40001
    _sas(tmp_path, codigo)
    rel = _atualizar(tmp_path)
    assert [s["op"] for s in rel["sas"]] == [100800] and _tipos(rel) == []
    with _db() as db:
        sas = db.query(CadastroSa).filter_by(op=100800).all()
        assert sorted((float(s.peso_kg), s.cop_item.cop.numero, s.nf.numero) for s in sas) == [
            (60, 621, "3301"), (100, 620, "3300")]
        assert all(s.solicitacao_id == s.cop_item.liberacao.solicitacao_id and s.cop_item.nf_id == s.nf_id for s in sas)
    assert _atualizar(tmp_path)["sas"] == []


def test_conteiner_com_lote_so_em_itu_pode_ser_liberado(base, tmp_path):  # noqa: F811
    from app.models import Conteiner, Lote
    _planilhas(tmp_path)
    _rodar(tmp_path)
    with _db() as db:
        ct = Conteiner(codigo="CH50ZZ")
        db.add(ct)
        db.flush()
        db.add(Lote(codigo="L-900001", conteiner_id=ct.id, item_mp_id=_lote(db, "CH33K", "33X105").item_mp_id,
                    planta_fiscal="ITU", local_fisico="ITU", peso_inicial_kg=10, saldo_kg=0))
        db.commit()
    _novidades(tmp_path)
    assert [x["kg"] for x in _atualizar(tmp_path, liberados=["CH50ZZ"])["lotes"]] == [1900]


def _celula(ws, celula, op, kg, dia="12/11"):
    """Troca uma baixa já digitada (OP None = sem comentário; kg None = apagada)."""
    from openpyxl.comments import Comment
    ws[celula] = kg
    ws[celula].comment = Comment(f"Autor:\nOP {op}\n{dia}", "x") if op else None


def _trocar_op(velha, nova):
    """O que `solicitacoes.trocar_op` grava."""
    from app.models import SolicitacaoCorte
    from app.services import auditoria
    with _db() as db:
        s = db.query(SolicitacaoCorte).filter_by(op=velha).one()
        s.op = nova
        auditoria.registrar(db, "SOLICITACAO_OP_TROCADA", usuario_id=None, entidade="solicitacao", entidade_id=s.id,
                            antes={"op": velha}, depois={"op": nova})
        db.commit()


def _sem_pedido_aberto():
    from app.models import SolicitacaoCorte
    from app.services import solicitacoes
    with _db() as db:
        s = db.query(SolicitacaoCorte).filter_by(op=100664).one()
        solicitacoes.cancelar(db, s.id, "x", usuario=_usuario(db), ip=None)


@pytest.fixture()
def carga(base, tmp_path):  # noqa: F811
    """Planilhas carregadas e o CH33K 33X105 (820 kg) sem pedido aberto."""
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _sem_pedido_aberto()
    return tmp_path


@pytest.mark.parametrize("antes", [100810, None])
def test_op_corrigida_na_celula_nao_baixa_de_novo(carga, antes):
    _corte(carga, lambda ws: _cortada(ws, 100801, 40))
    _estoque(carga, lambda ws: (_baixas(ws, (100810, 40), saldo=780), _celula(ws, "I2", antes, 40)))
    if antes is None:                          # consumo sem OP só entra pela carga
        from app.services import movimentos
        with _db() as db:
            movimentos.lancar(db, _lote(db, "CH33K", "33X105"), "SAIDA_CORTE_RJ", -40, usuario_id=None,
                              origem_ref={"arquivo": "ESTOQUE 2026.xlsx"})
            db.commit()
    _atualizar(carga)
    assert _saldo() == 780
    _estoque(carga, lambda ws: _celula(ws, "I2", 100801, 40))
    for _ in range(2):
        rel = _atualizar(carga)
        assert rel["baixas"] == [] and _saldo() == 780 and "OP_DIFERENTE" in _tipos(rel)


@pytest.mark.parametrize("kg, partes", [(40, (25, 15)), (100, (60, 40))])
def test_celula_dividida_em_duas_ops(carga, kg, partes):
    _corte(carga, lambda ws: (_cortada(ws, 100801, partes[0]), _cortada(ws, 100802, partes[1])))
    _estoque(carga, lambda ws: _baixas(ws, (100801, kg), saldo=820 - kg))
    _atualizar(carga)
    _estoque(carga, lambda ws: (_celula(ws, "I2", 100801, partes[0]), _baixas(ws, (100802, partes[1]),
                                                                             saldo=820 - kg)))
    rel = _atualizar(carga)
    assert rel["baixas"] == [] and _saldo() == 820 - kg and set(_tipos(rel)) >= {"PESO_DIFERENTE", "OP_DIFERENTE"}


def test_baixa_movida_para_outra_linha(carga):
    """Digitada no CH33K e depois levada para o CH50ZZ, onde o corte está registrado."""
    _novidades(carga)
    _atualizar(carga, liberados=["CH50ZZ"])
    antes = _saldo()
    _corte(carga, lambda ws: _cortada(ws, 100805, 30, ct="CH50ZZ", mp="D2 40X200"))
    _estoque(carga, lambda ws: _baixas(ws, (100805, 30), saldo=antes - 30))
    assert len(_atualizar(carga)["baixas"]) == 1 and _saldo() == antes - 30

    def mover(ws):
        _celula(ws, "I2", None, None)
        total = max(c.column for c in ws[1] if "TOTAL" in str(c.value))
        ws["F2"], ws.cell(2, total).value = antes, antes
        _celula(ws, "I4", 100805, 30)
        ws["F4"], ws.cell(4, total).value = 1870, 1870
    _estoque(carga, mover)
    rel = _atualizar(carga)
    assert rel["baixas"] == [] and {"BAIXA_EM_OUTRO_LOTE", "BAIXA_SAIU_DA_PLANILHA"} <= set(_tipos(rel))


def test_corte_que_chega_depois_da_baixa(carga):
    _estoque(carga, lambda ws: _baixas(ws, (100801, 40), saldo=780))
    _atualizar(carga)
    _corte(carga, lambda ws: _cortada(ws, 100801, 40))
    assert [s["op"] for s in _atualizar(carga)["solicitacoes"]] == [100801]
    _estoque(carga, lambda ws: _celula(ws, "I2", 100811, 40))
    rel = _atualizar(carga)
    assert rel["baixas"] == [] and _saldo() == 780 and _tipos(rel) == ["OP_DIFERENTE"]


@pytest.mark.parametrize("com_sa", [True, False])
def test_baixa_nao_vai_para_corte_antigo_ou_com_sa_proprio(carga, com_sa):
    from app.models import LiberacaoCorte, SolicitacaoCorte
    sid = _corte_sem_baixa(95123, 40)
    with _db() as db:
        lib = db.query(LiberacaoCorte).join(SolicitacaoCorte).filter(SolicitacaoCorte.op == 95123).one()
        lib.data_corte = date(2026, 11, 12) if com_sa else date(2025, 3, 10)
        db.commit()
    if com_sa:
        _sas(carga, lambda ws: _sa(ws, 199950, 40, 40001))
    _estoque(carga, lambda ws: _baixas(ws, (199950, 40), saldo=780))
    assert [b["op"] for b in _atualizar(carga)["baixas"]] == [199950], sid


def test_op_antiga_segue_segura_quando_a_nova_ganha_outro_corte(base, tmp_path):  # noqa: F811
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _registrar(100664, 40)
    _trocar_op(100664, 100811)
    _corte(tmp_path, lambda ws: _cortada(ws, 100811, 30))
    _estoque(tmp_path, lambda ws: _baixas(ws, (100664, 40), (100811, 30), saldo=750))
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and _saldo() == 780 and set(_tipos(rel)) >= {"OP_DIFERENTE", "PESO_DIFERENTE"}


def test_op_trocada_com_so_o_controle_atualizado(base, tmp_path):  # noqa: F811
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _registrar(100664, 42)
    _trocar_op(100664, 100811)

    def corte(ws):
        for r in range(1, ws.max_row + 1):
            if ws.cell(r, 2).value == 100664:
                ws.cell(r, 2).value = 100811
    _corte(tmp_path, corte)
    _sas(tmp_path, lambda ws: _sa(ws, 100664, 40, 40001))
    _estoque(tmp_path, lambda ws: _baixas(ws, (100664, 40), saldo=780))
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == rel["sas"] == [] and _saldo() == 778 and "OP_DIFERENTE" in _tipos(rel)


def test_op_de_outro_conteiner_em_lote_com_corte_aberto(base, tmp_path):  # noqa: F811
    _planilhas(tmp_path)
    _rodar(tmp_path)                           # a 100664 está aberta no CH33K; a 100592 foi cortada em outro material
    _corte(tmp_path, lambda ws: _cortada(ws, 100820, 40, ct="CH34SH", mp="1.2746 300X400"))
    _estoque(tmp_path, lambda ws: _baixas(ws, (100820, 40), saldo=780))
    from app.models import Conteiner, Lote, SolicitacaoCorte
    with _db() as db:                          # corte antigo da mesma OP, de outro contêiner
        ct = Conteiner(codigo="CH60ZZ")
        db.add(ct)
        db.flush()
        l = Lote(codigo="L-900002", conteiner_id=ct.id, item_mp_id=_lote(db, "CH33K", "33X105").item_mp_id,
                 planta_fiscal="RJ", local_fisico="RJ", peso_inicial_kg=10, saldo_kg=0)
        db.add(l)
        db.flush()
        db.add(SolicitacaoCorte(op=100820, lote_id=l.id, modo="CORTAR_RJ", quantidade=1, formato="CHATO",
                                acabada_comprimento=10, situacao="CONCLUIDA", op_confirmada_mega=True,
                                peso_previsto_kg=10))
        db.commit()
    rel = _atualizar(tmp_path)
    assert rel["baixas"] == [] and "OP_SEM_CORTE" in _tipos(rel) and _saldo() == 820


def _contagem(kg, dia):
    """Ajuste de inventário do CH33K num dia passado: já nasce com a data, porque movimento gravado não muda."""
    from app.services import movimentos
    with _db() as db:
        l = movimentos.lote_ou_404(db, _lote(db, "CH33K", "33X105").id, travar=True)
        movimentos.lancar(db, l, "AJUSTE_INVENTARIO", kg - float(l.saldo_kg), usuario_id=_usuario(db).id,
                          justificativa="contagem", data_referencia=dia)
        db.commit()


def test_baixa_digitada_dias_depois_da_contagem(carga):
    _contagem(780, date(2026, 11, 11))
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    rel = _atualizar(carga)
    assert rel["baixas"] == [] and "BAIXA_JA_AJUSTADA" in _tipos(rel) and _saldo() == 780


@pytest.mark.parametrize("falta", ["cop", "peso"])
def test_corte_so_entra_com_peso_e_cop(carga, falta):
    """Cortado sem o peso ou sem a liberação no COP: espera. A baixa já entra, e o SA vem com o corte, uma vez só."""
    from app.models import CadastroSa, LiberacaoCorte, SolicitacaoCorte

    def cortar(ws):
        _cortada(ws, 100800, 40)
        r = ws.max_row
        if falta == "peso":
            ws.cell(r, 16).value = None
        else:
            ws.cell(r, 14).value, ws.cell(r, 15).value = None, None
            ws.cell(r, 17).value, ws.cell(r, 18).value = False, False
    _corte(carga, cortar)
    _sas(carga, lambda ws: _sa(ws, 100800, 40, 40001))
    if falta == "cop":
        _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    rel = _atualizar(carga)
    assert rel["solicitacoes"] == rel["sas"] == [] and [x["tipo"] for x in rel["conferir"]] == []
    assert [x["tipo"] for x in rel["em_andamento"]] == ["CORTE_SEM_COP" if falta == "cop" else "CORTE_SEM_PESO"]
    if falta == "peso":
        _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))

    def liberar(ws):
        r = ws.max_row
        ws.cell(r, 14).value, ws.cell(r, 15).value, ws.cell(r, 16).value = datetime(2026, 11, 12), "COP 620", 40
        ws.cell(r, 17).value, ws.cell(r, 18).value = True, True
    _corte(carga, liberar)
    rel = _atualizar(carga)
    assert [s["op"] for s in rel["solicitacoes"]] == [s["op"] for s in rel["sas"]] == [100800] and _saldo() == 780
    with _db() as db:
        assert db.query(LiberacaoCorte).join(SolicitacaoCorte).filter(SolicitacaoCorte.op == 100800).one().cop_item
        assert db.query(CadastroSa).filter_by(op=100800).one().cop_item_id
    assert _atualizar(carga)["em_andamento"] == []


def test_conteiner_renomeado_nao_entra_como_novo(carga):
    from app.carga import planilhas as P
    _novidades(carga)
    _atualizar(carga, liberados=["CH50ZZ"])

    def renomear(ws):
        for linha in ws.iter_rows():
            for c in linha:
                if c.value == "CH50ZZ":
                    c.value = "CH05ZZ"
    for aba in ("ESTOQUE 2026", "HISTORICO"):
        _editar(carga, P.ARQ_ESTOQUE, aba, renomear)
    rel = _atualizar(carga, liberados=["CH05ZZ"])
    assert rel["lotes"] == [] and "CH05ZZ" in rel["aguardando_conferencia"] and "CONTEINER_RENOMEADO" in _tipos(rel)


def test_consumo_sem_op_em_conteiner_novo(carga):
    _novidades(carga)
    _estoque(carga, lambda ws: _celula(ws, "G4", None, 100))
    rel = _atualizar(carga, liberados=["CH50ZZ"])
    assert "CONSUMO_SEM_OP" in _tipos(rel) and _saldo("CH50ZZ", "40X200") == 2000


def test_baixa_apagada_da_planilha_avisa(carga):
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _atualizar(carga)
    _estoque(carga, lambda ws: (_celula(ws, "I2", None, None), _baixas(ws, saldo=820)))
    rel = _atualizar(carga)
    assert _tipos(rel) == ["BAIXA_SAIU_DA_PLANILHA"] and rel["conferir"][0]["kg_sistema"] == 40


def test_pedido_cancelado_na_planilha_avisa(carga):
    _corte(carga, _linha_aberta)
    assert len(_atualizar(carga)["solicitacoes"]) == 1

    def cancelar(ws):
        ws.cell(ws.max_row, 15).value = "CANCELADA"
    _corte(carga, cancelar)
    assert _tipos(_atualizar(carga)) == ["CANCELADO_NA_PLANILHA"]

    def outro_material(ws):
        ws.cell(ws.max_row, 7).value = "H13 34X106"
    _corte(carga, outro_material)              # a linha nem casa mais com um lote
    assert _tipos(_atualizar(carga)) == ["CANCELADO_NA_PLANILHA"]


def test_segundo_sa_do_mesmo_corte_em_outro_dia(carga):
    from app.models import CadastroSa
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _sas(carga, lambda ws: _sa(ws, 100800, 20, 40001, pecas=2))
    _atualizar(carga)
    _sas(carga, lambda ws: _sa(ws, 100800, 20, 40002, pecas=2))
    assert [s["sa"] for s in _atualizar(carga)["sas"]] == [40002]
    with _db() as db:
        assert sorted(bool(s.cop_item_id) for s in db.query(CadastroSa).filter_by(op=100800)) == [False, True]


def test_codigo_do_sa_corrigido_na_planilha_avisa(carga):
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _sas(carga, lambda ws: _sa(ws, 100800, 40, 40001))
    _atualizar(carga)

    def corrigir(ws):
        ws.cell(ws.max_row, 11).value = 40010
    _sas(carga, corrigir)
    assert _tipos(_atualizar(carga)) == ["SA_CODIGO_DIFERENTE"]


@pytest.mark.parametrize("caso", ["cop do sistema", "cancelado no sistema"])
def test_corte_que_a_pessoa_resolve_segura_a_baixa(carga, caso):
    """Registrar o corte no sistema já faz a baixa: a da planilha espera, senão o saldo sai em dobro."""
    from app.models import Cop
    op = 100800
    if caso == "cop do sistema":
        with _db() as db:
            db.add(Cop(numero=690, situacao="ABERTO"))
            db.commit()
    else:
        op = 100664

    def cortar(ws):
        velha = next((r for r in range(2, ws.max_row + 1) if ws.cell(r, 2).value == op), None)
        _cortada(ws, op, 40, cop=690)
        if velha:                              # a mesma linha, agora cortada
            for c in range(1, ws.max_column + 1):
                ws.cell(velha, c).value = ws.cell(ws.max_row, c).value
            ws.delete_rows(ws.max_row)
    _corte(carga, cortar)
    _estoque(carga, lambda ws: _baixas(ws, (op, 40), saldo=780))
    _sas(carga, lambda ws: _sa(ws, op, 40, 40001))
    rel = _atualizar(carga)
    assert rel["baixas"] == rel["solicitacoes"] == rel["sas"] == [] and _saldo() == 820
    assert _tipos(rel) == ["COP_DO_SISTEMA" if op == 100800 else "PEDIDO_CANCELADO"]


def test_pedidos_iguais_depois_de_uma_troca_de_op(carga):
    """Pedido novo do mesmo lote, item e quantidade não é a OP que foi trocada no sistema."""
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _atualizar(carga)
    _trocar_op(100800, 100810)
    _corte(carga, lambda ws: (_cortada(ws, 100901, 50), _cortada(ws, 100902, 60)))
    _estoque(carga, lambda ws: _baixas(ws, (100901, 50), (100902, 60), saldo=670))
    rel = _atualizar(carga)
    assert {b["op"] for b in rel["baixas"]} == {s["op"] for s in rel["solicitacoes"]} == {100901, 100902}
    assert _saldo() == 670


def test_linha_do_controle_sem_lote_avisa(carga):
    _corte(carga, lambda ws: (_cortada(ws, 100800, 40, mp="H13 33X106"), _cortada(ws, 100801, 30, ct="CH 33K")))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), (100801, 30), saldo=750))
    rel = _atualizar(carga)
    assert [s["op"] for s in rel["solicitacoes"]] == [100801] and _saldo() == 750      # "CH 33K" é o CH33K
    assert [(x["tipo"], x["op"]) for x in rel["conferir"]] == [("LINHA_SEM_LOTE", 100800)]
    assert "não registrar o corte de novo" in rel["conferir"][0]["texto"]


def test_consumo_misto_nao_prende_o_corte_do_rj(carga):
    from app.models import CorteItu, Lote
    with _db() as db:
        itu = db.query(Lote).filter_by(planta_fiscal="ITU").first()
        db.add(CorteItu(op=100800, lote_id=itu.id, peso_usado_kg=10, consumo_kg=10, consumo_misto=True,
                        data_corte=date(2026, 11, 12)))
        db.commit()
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _sas(carga, lambda ws: _sa(ws, 100800, 40, 40001))
    rel = _atualizar(carga)
    assert len(rel["baixas"]) == len(rel["solicitacoes"]) == len(rel["sas"]) == 1 and _tipos(rel) == []


def test_aviso_de_saldo_diferente_nao_muda_com_as_baixas(carga):
    from app.services import operacoes
    with _db() as db:
        operacoes.ajustar(db, _lote(db, "CH33K", "33X105").id, 790, "contagem", usuario=_usuario(db), ip=None)
    um = _atualizar(carga)["conferir"]
    _corte(carga, lambda ws: _cortada(ws, 100800, 140))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 140), saldo=680))
    dois = _atualizar(carga)["conferir"]
    assert _saldo() == 650 and [x["texto"] for x in um] == [x["texto"] for x in dois]
    assert "30.0 kg a menos" in um[0]["texto"]


def test_aba_do_ano_novo_na_planilha_de_sa(carga):
    import openpyxl

    from app.carga import planilhas as P
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    wb = openpyxl.load_workbook(carga / P.ARQ_SA)
    nova = wb.copy_worksheet(wb[P.ABAS_SA[-1]])
    nova.title = "2027"
    nova.delete_rows(2, nova.max_row)
    _sa(nova, 100800, 40, 40001)
    wb.save(carga / P.ARQ_SA)
    assert [s["sa"] for s in _atualizar(carga)["sas"]] == [40001]


def test_baixa_de_um_quilo_entra(carga):
    _corte(carga, lambda ws: _cortada(ws, 100800, 1))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 1), saldo=819))
    assert len(_atualizar(carga)["baixas"]) == 1 and _saldo() == 819


# ---- última revisão antes de ligar a rotina (2026-12-28)

def test_op_errada_junto_com_o_pedido_aberto_da_certa(carga):
    """O pedido e a baixa com a OP errada chegam na mesma rodada: quem baixa é o registro do corte."""
    _corte(carga, lambda ws: _linha_aberta(ws, 100801))
    _estoque(carga, lambda ws: _baixas(ws, (100810, 40), saldo=780))
    rel = _atualizar(carga)
    assert [s["op"] for s in rel["solicitacoes"]] == [100801] and rel["baixas"] == [] and "OP_SEM_CORTE" in _tipos(rel)
    _registrar(100801, 40)
    rel = _atualizar(carga)
    assert _saldo() == 780 and rel["baixas"] == [] and "OP_DIFERENTE" in _tipos(rel)


def test_pedido_aberto_de_baixa_que_ja_entrou_com_outra_op(carga):
    _estoque(carga, lambda ws: _baixas(ws, (100810, 40), saldo=780))
    _atualizar(carga)
    _corte(carga, lambda ws: _linha_aberta(ws, 100801))
    _estoque(carga, lambda ws: _celula(ws, "I2", 100801, 40))
    rel = _atualizar(carga)
    assert rel["solicitacoes"] == rel["baixas"] == [] and {"OP_DIFERENTE", "PEDIDO_JA_BAIXADO"} <= set(_tipos(rel))


def test_op_errada_em_conteiner_novo(carga):
    _novidades(carga)

    def aberta(ws):
        ws.delete_rows(ws.max_row - 1, 2)
        _linha_aberta(ws, 100901)
        ws.cell(ws.max_row, 7).value, ws.cell(ws.max_row, 8).value = "D2 40X200", "CH50ZZ"
    _corte(carga, aberta)
    _estoque(carga, lambda ws: _celula(ws, "G4", 100910, 100))
    rel = _atualizar(carga, liberados=["CH50ZZ"])
    assert "OP_SEM_CORTE" in _tipos(rel) and _saldo("CH50ZZ", "40X200") == 2000


@pytest.mark.parametrize("contado, segura", [(779, True), (781.5, True), (783, True), (790, False)])
def test_contagem_que_nao_fecha_no_quilo(carga, contado, segura):
    _contagem(contado, date(2026, 11, 14))
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    rel = _atualizar(carga)
    assert (rel["baixas"] == []) is segura and ("BAIXA_JA_AJUSTADA" in _tipos(rel)) is segura
    assert _saldo() == (contado if segura else contado - 40)


def test_duas_baixas_no_ajuste_saem_em_dois_avisos(carga):
    from app.services import operacoes
    with _db() as db:
        operacoes.ajustar(db, _lote(db, "CH33K", "33X105").id, 720, "contagem", usuario=_usuario(db), ip=None)
    _corte(carga, lambda ws: (_cortada(ws, 100800, 30), _cortada(ws, 100801, 50)))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 30), (100801, 50), saldo=740))
    rel = _atualizar(carga)
    assert [(x["tipo"], x["op"]) for x in rel["conferir"]] == [("BAIXA_JA_AJUSTADA", 100800),
                                                               ("BAIXA_JA_AJUSTADA", 100801)]


@pytest.mark.parametrize("kg", [45, 60])
def test_op_e_peso_corrigidos_na_mesma_celula(carga, kg):
    _estoque(carga, lambda ws: _baixas(ws, (100810, 40), saldo=780))
    _atualizar(carga)
    _corte(carga, lambda ws: _cortada(ws, 100801, kg))
    _estoque(carga, lambda ws: _celula(ws, "I2", 100801, kg))
    rel = _atualizar(carga)
    assert rel["baixas"] == [] and _saldo() == 780 and "OP_DIFERENTE" in _tipos(rel)


def test_op_e_linha_corrigidas_ao_mesmo_tempo(carga):
    _novidades(carga)
    _atualizar(carga, liberados=["CH50ZZ"])
    antes, outro = _saldo(), _saldo("CH50ZZ", "40X200")
    _estoque(carga, lambda ws: _baixas(ws, (100810, 30), saldo=antes - 30))
    _atualizar(carga)
    _corte(carga, lambda ws: _cortada(ws, 100805, 30, ct="CH50ZZ", mp="D2 40X200"))

    def mover(ws):
        total = max(c.column for c in ws[1] if "TOTAL" in str(c.value))
        _celula(ws, "I2", None, None)
        ws["F2"], ws.cell(2, total).value = antes, antes
        _celula(ws, "I4", 100805, 30)
        ws["F4"], ws.cell(4, total).value = outro - 30, outro - 30
    _estoque(carga, mover)
    rel = _atualizar(carga)
    assert rel["baixas"] == [] and _saldo("CH50ZZ", "40X200") == outro and "BAIXA_EM_OUTRO_LOTE" in _tipos(rel)


@pytest.mark.parametrize("kg", [42, 37])
def test_baixa_apagada_e_devolvida_por_ajuste_nao_prende_a_proxima(carga, kg):
    from app.services import operacoes
    _estoque(carga, lambda ws: _baixas(ws, (100810, 40), saldo=780))
    _atualizar(carga)
    _estoque(carga, lambda ws: (_celula(ws, "I2", None, None), _baixas(ws, saldo=820)))
    assert _tipos(_atualizar(carga)) == ["BAIXA_SAIU_DA_PLANILHA"]
    with _db() as db:
        operacoes.ajustar(db, _lote(db, "CH33K", "33X105").id, 820, "baixa errada", usuario=_usuario(db), ip=None)
    assert _tipos(_atualizar(carga)) == []
    _corte(carga, lambda ws: _cortada(ws, 100950, kg))
    _estoque(carga, lambda ws: _baixas(ws, (100950, kg), saldo=820 - kg))
    rel = _atualizar(carga)
    assert [b["op"] for b in rel["baixas"]] == [100950] and _tipos(rel) == [] and _saldo() == 820 - kg


def test_duas_linhas_da_op_uma_esperando_o_cop(carga):
    from app.models import CadastroSa, CopItem, LiberacaoCorte
    _corte(carga, lambda ws: (_cortada(ws, 100800, 100, pecas=2), _cortada(ws, 100800, 60, pecas=1)))

    def cop(ws, numero):
        r = ws.max_row
        ws.cell(r, 14).value, ws.cell(r, 15).value = (datetime(2026, 11, 13), "COP 621") if numero else (None, None)
        ws.cell(r, 17).value, ws.cell(r, 18).value = bool(numero), bool(numero)
    _corte(carga, lambda ws: cop(ws, None))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 100), (100800, 60), saldo=660))
    rel = _atualizar(carga)
    assert rel["solicitacoes"] == [] and _tipos(rel) == ["CORTE_SEM_COP"] and _saldo() == 660
    _corte(carga, lambda ws: cop(ws, 621))
    _sas(carga, lambda ws: (_sa(ws, 100800, 60, 40001, pecas=1), _sa(ws, 100800, 100, 40002, pecas=2)))
    rel = _atualizar(carga)
    assert len(rel["solicitacoes"]) == len(rel["sas"]) == 2 and _saldo() == 660
    with _db() as db:
        for sa in db.query(CadastroSa).filter_by(op=100800):         # cada SA no corte de mesmo peso
            corte = db.get(LiberacaoCorte, db.get(CopItem, sa.cop_item_id).liberacao_id)
            assert corte.peso_real_kg == sa.peso_kg


def test_segundo_pedido_da_mesma_op_avisa(carga):
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _atualizar(carga)
    _corte(carga, lambda ws: _linha_aberta(ws, 100800))
    rel = _atualizar(carga)
    assert rel["solicitacoes"] == [] and _tipos(rel) == ["LINHA_NOVA_DA_OP"]


def test_op_cancelada_na_planilha_e_pedida_de_novo(carga):
    _corte(carga, lambda ws: (_linha_aberta(ws, 100800), ws.cell(ws.max_row, 15, "CANCELADA")))
    assert [s["situacao"] for s in _atualizar(carga)["solicitacoes"]] == ["CANCELADA"]
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    rel = _atualizar(carga)
    assert len(rel["solicitacoes"]) == len(rel["baixas"]) == 1 and _tipos(rel) == [] and _saldo() == 780
    assert _atualizar(carga)["solicitacoes"] == []


def test_linha_copiada_com_a_op_repetida_e_corrigida(carga):
    _corte(carga, lambda ws: (_linha_aberta(ws, 100801), _linha_aberta(ws, 100801), ws.cell(ws.max_row, 6, 7)))
    assert len(_atualizar(carga)["solicitacoes"]) == 2
    _corte(carga, lambda ws: ws.cell(ws.max_row, 2, 100802))
    rel = _atualizar(carga)
    assert rel["solicitacoes"] == [] and _tipos(rel) == ["OP_TROCADA"]


def test_op_do_sa_corrigida_na_planilha(carga):
    from app.models import CadastroSa
    _corte(carga, lambda ws: (_cortada(ws, 100801, 40), _cortada(ws, 100802, 40)))
    _estoque(carga, lambda ws: _baixas(ws, (100801, 40), (100802, 40), saldo=740))
    _sas(carga, lambda ws: _sa(ws, 100801, 40, 40001))
    _atualizar(carga)
    _sas(carga, lambda ws: ws.cell(ws.max_row, 2, 100802))
    rel = _atualizar(carga)
    assert rel["sas"] == [] and _tipos(rel) == ["SA_MUDOU_DE_OP"]
    with _db() as db:
        assert db.query(CadastroSa).filter_by(sa_codigo=40001).count() == 1


def _parcial(ws, op=100800, kg=40):
    _cortada(ws, op, kg)
    r = ws.max_row
    ws.cell(r, 13).value, ws.cell(r, 14).value, ws.cell(r, 15).value = 2, None, None
    ws.cell(r, 17).value, ws.cell(r, 18).value = False, False


def test_sa_nao_entra_em_cop_aberto_no_sistema(carga):
    from app.models import Cop, CopItem, LiberacaoCorte, SolicitacaoCorte
    from app.services import cops
    _corte(carga, _parcial)
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    assert len(_atualizar(carga)["solicitacoes"]) == 1
    with _db() as db:
        lib = db.query(LiberacaoCorte).join(SolicitacaoCorte).filter(SolicitacaoCorte.op == 100800).one()
        c = Cop(numero=690, situacao="ABERTO")
        db.add(c)
        db.flush()
        db.add(CopItem(cop_id=c.id, liberacao_id=lib.id))
        db.commit()
        cid = c.id
    _sas(carga, lambda ws: _sa(ws, 100800, 40, 40001))
    rel = _atualizar(carga)
    assert rel["sas"] == [] and "SA_A_FAZER_NO_SISTEMA" in _tipos(rel)
    with _db() as db:
        assert cops.fechar(db, cid, usuario=_usuario(db), ip=None).situacao == "FECHADO"


def test_parcial_encerrado_no_cop_da_planilha_avisa(carga):
    _corte(carga, _parcial)
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _atualizar(carga)

    def encerrar(ws):
        r = ws.max_row
        ws.cell(r, 14).value, ws.cell(r, 15).value = datetime(2026, 11, 14), "COP 620"
        ws.cell(r, 17).value, ws.cell(r, 18).value = True, True
    _corte(carga, encerrar)
    assert "COP_SO_NA_PLANILHA" in [x["tipo"] for x in _atualizar(carga)["conferir"]]


@pytest.mark.parametrize("caso", ["peso previsto", "sem numero"])
def test_liberada_sem_peso_real_ou_sem_numero_do_cop_espera(carga, caso):
    from app.models import LiberacaoCorte, SolicitacaoCorte

    def cortar(ws):
        _cortada(ws, 100800, 40)
        r = ws.max_row
        if caso == "peso previsto":
            ws.cell(r, 9).value, ws.cell(r, 16).value = 55, None
        else:
            ws.cell(r, 15).value = None
    _corte(carga, cortar)
    rel = _atualizar(carga)
    assert rel["solicitacoes"] == []
    assert _tipos(rel) == ["CORTE_SEM_PESO" if caso == "peso previsto" else "CORTE_SEM_COP"]
    _corte(carga, lambda ws: (ws.cell(ws.max_row, 15, "COP 621"), ws.cell(ws.max_row, 16, 40)))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    assert len(_atualizar(carga)["solicitacoes"]) == 1 and _saldo() == 780
    with _db() as db:
        lib = db.query(LiberacaoCorte).join(SolicitacaoCorte).filter(SolicitacaoCorte.op == 100800).one()
        assert float(lib.peso_real_kg) == 40 and lib.cop_item


def test_aba_nova_de_sa_vazia_ou_copiada(carga):
    import openpyxl

    from app.carga import planilhas as P
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _sas(carga, lambda ws: _sa(ws, 100800, 40, 40001))
    _atualizar(carga)
    for copiada in (False, True):
        wb = openpyxl.load_workbook(carga / P.ARQ_SA)
        if copiada:
            del wb["2027"]
            wb.copy_worksheet(wb[P.ABAS_SA[-1]]).title = "2027"
        else:
            wb.create_sheet("2027")
        wb.save(carga / P.ARQ_SA)
        rel = _atualizar(carga)
        assert rel["sas"] == [] and _tipos(rel) == []


def test_baixa_maior_que_o_conteiner_novo_nao_derruba_a_rodada(carga):
    _novidades(carga)
    _estoque(carga, lambda ws: _celula(ws, "G4", 100900, 2100))
    rel = _atualizar(carga, liberados=["CH50ZZ"])
    assert "SALDO_NAO_COMPORTA" in _tipos(rel) and _saldo() == 780 and _saldo("CH50ZZ", "40X200") == 2000


def _pedidos(*ops):
    from app.models import SolicitacaoCorte
    with _db() as db:
        return sorted((s.op, s.quantidade, s.situacao) for s in db.query(SolicitacaoCorte) if s.op in ops)


def _pesos_dos_cortes(op):
    from app.models import LiberacaoCorte, SolicitacaoCorte
    with _db() as db:
        return sorted(float(x.peso_real_kg) for x in db.query(LiberacaoCorte).join(SolicitacaoCorte)
                      .filter(SolicitacaoCorte.op == op))


def _sas_no_sistema(*ops):
    """(OP, SA, peças, kg, ligado ao item do COP?) de cada SA gravado."""
    from app.models import CadastroSa
    with _db() as db:
        return sorted((s.op, s.sa_codigo, s.quantidade, float(s.peso_kg), bool(s.cop_item_id))
                      for s in db.query(CadastroSa).filter(CadastroSa.op.in_(ops)))


def _resumo(rel):
    return _saldo(), [(b["op"], b["kg"]) for b in rel["baixas"]], _tipos(rel)


def _nota(ws, celula, op, dia):
    from openpyxl.comments import Comment
    ws[celula].comment = Comment(f"Autor:\nOP {op}\n{dia}", "x")


@pytest.mark.parametrize("contado", [781.5, 778])
def test_contagem_que_nao_fecha_e_baixa_digitada_no_dia_seguinte(carga, contado):
    """Contagem de 11/11 já sem os 40 kg da OP 100800, que só é digitada em 12/11."""
    _contagem(contado, date(2026, 11, 11))
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    assert _resumo(_atualizar(carga)) == (contado, [], ["BAIXA_JA_AJUSTADA"])


def test_contagem_com_dois_cortes_e_o_segundo_digitado_depois(carga):
    _contagem(730, date(2026, 11, 12))
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    assert _resumo(_atualizar(carga)) == (730, [], ["BAIXA_JA_AJUSTADA"])
    _corte(carga, lambda ws: _cortada(ws, 100801, 50, cop=621))
    _estoque(carga, lambda ws: (_baixas(ws, (100801, 50), saldo=730), _nota(ws, "I2", 100801, "14/11")))
    assert _resumo(_atualizar(carga)) == (730, [], ["BAIXA_JA_AJUSTADA", "BAIXA_JA_AJUSTADA"])


def test_ajuste_a_mais_anterior_nao_esconde_a_contagem(carga):
    """05/11: a contagem acha 30 kg a mais. 14/11: contagem já sem os 40 kg da OP 100800, digitada depois com 12/11."""
    _contagem(850, date(2026, 11, 5))
    _contagem(810, date(2026, 11, 14))
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    rel = _atualizar(carga)
    assert _resumo(rel) == (810, [], ["BAIXA_JA_AJUSTADA"]) and rel["conferir"][0]["kg_ajuste"] == 40


def test_perda_ja_acertada_na_planilha_nao_prende_a_baixa(carga):
    """A contagem tirou 40 kg e o peso inicial da planilha foi corrigido junto: a baixa nova é outra."""
    _contagem(780, date(2026, 11, 11))
    _corte(carga, lambda ws: _cortada(ws, 100800, 35))

    def estoque(ws):
        _baixas(ws, (100800, 35), saldo=745)
        ws["E2"] = ws["E2"].value - 40
    _estoque(carga, estoque)
    assert _resumo(_atualizar(carga)) == (745, [(100800, 35)], [])


@pytest.mark.parametrize("op, partes", [(100801, (95, 5)), (100801, (62, 40)), (100810, (60, 45)), (100801, (60, 40)),
                                        (100801, (95, 3, 2))])
def test_celula_dividida_com_o_peso_de_cada_parte(carga, op, partes):
    """100 kg entraram na OP 100810; a planilha passa a ter uma OP em cada parte, com o peso próprio."""
    _estoque(carga, lambda ws: _baixas(ws, (100810, 100), saldo=720))
    _atualizar(carga)
    ops = [op, 100802, 100803][:len(partes)]
    _corte(carga, lambda ws: [_cortada(ws, o, kg) for o, kg in zip(ops, partes, strict=True)])

    def dividir(ws):
        _celula(ws, "I2", op, partes[0])
        for o, kg in zip(ops[1:], partes[1:], strict=True):
            ws.insert_cols(10)
            ws["J2"] = kg
            _nota(ws, "J2", o, "12/11")
        ws["F2"] = ws.cell(2, 9 + len(partes)).value = 820 - sum(partes)
    _estoque(carga, dividir)
    assert _resumo(_atualizar(carga))[:2] == (720, [])


@pytest.mark.parametrize("pesos, saldo", [((-40,), 860), ((40, -40), 820)])
def test_peso_com_sinal_de_menos_avisa_e_nao_entra(carga, pesos, saldo):
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, *((100800, kg) for kg in pesos), saldo=saldo))
    antes = _contar()["movimento"]
    for _ in range(2):
        rel = _atualizar(carga)
        assert (_saldo(), rel["baixas"], _contar()["movimento"]) == (820, [], antes)
        assert "BAIXA_NEGATIVA" in _tipos(rel)


def test_peso_com_sinal_de_menos_em_conteiner_novo(base, tmp_path):  # noqa: F811
    from app.carga import planilhas as P
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _novidades(tmp_path)

    def negativo(ws):
        ws["G4"], ws["F4"], ws["K4"] = -100, 2100, 2100
    _editar(tmp_path, P.ARQ_ESTOQUE, "ESTOQUE 2026", negativo)
    for _ in range(2):
        rel = _atualizar(tmp_path, liberados=["CH50ZZ"])
        with _db() as db:
            assert float(_lote(db, "CH50ZZ", "40X200").saldo_kg) == 2000
        assert "BAIXA_NEGATIVA" in _tipos(rel)


def test_cancelada_com_liberacao_marcada_nao_vira_corte(carga):
    """A linha cancelada tem o peso previsto e a liberação marcada. A baixa de mesmo peso de outra OP não é dela."""
    from app.models import Movimento

    def cancelada(ws):
        _cortada(ws, 100800, None)
        r = ws.max_row
        ws.cell(r, 9).value, ws.cell(r, 13).value, ws.cell(r, 15).value = 92, None, "CANCELADA"
    _corte(carga, cancelada)
    _atualizar(carga)
    assert _pesos_dos_cortes(100800) == [] and _pedidos(100800) == [(100800, 4, "CANCELADA")]
    _estoque(carga, lambda ws: _baixas(ws, (100950, 92), saldo=728))
    _atualizar(carga)
    with _db() as db:
        assert db.query(Movimento).order_by(Movimento.id.desc()).first().op == 100950


def test_parcial_nao_entra_com_o_peso_previsto(carga):
    def parcial(ws):
        _parcial(ws)
        ws.cell(ws.max_row, 9).value, ws.cell(ws.max_row, 16).value = 55, None
    _corte(carga, parcial)
    assert _tipos(_atualizar(carga)) == ["CORTE_SEM_PESO"] and _pedidos(100800) == []


@pytest.mark.parametrize("kgs", [(100, 60), (100,)])
def test_duas_linhas_da_op_sem_peso2_esperam(carga, kgs):
    """O consumo da OP é das duas linhas: sem o PESO2, não se sabe o peso de cada corte."""
    _corte(carga, lambda ws: (_cortada(ws, 100800, None, pecas=2), _cortada(ws, 100800, None, pecas=1)))
    _estoque(carga, lambda ws: _baixas(ws, *((100800, k) for k in kgs), saldo=820 - sum(kgs)))
    rel = _atualizar(carga)
    assert _pesos_dos_cortes(100800) == [] and set(_tipos(rel)) == {"CORTE_SEM_PESO"}


def test_duas_linhas_da_op_cada_baixa_no_seu_corte(carga):
    from app.models import LiberacaoCorte, Movimento
    _corte(carga, lambda ws: (_cortada(ws, 100800, 60, pecas=1), _cortada(ws, 100800, 100, pecas=2)))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 100), (100800, 60), saldo=660))
    assert _tipos(_atualizar(carga)) == [] and _saldo() == 660
    with _db() as db:
        assert sorted((-float(m.kg), float(db.get(LiberacaoCorte, m.liberacao_id).peso_real_kg))
                      for m in db.query(Movimento).filter_by(op=100800)) == [(60, 60), (100, 100)]


def test_linha_cancelada_nao_fica_com_a_baixa_da_outra_linha(carga):
    def duas(ws):
        _cortada(ws, 100800, None)
        ws.cell(ws.max_row, 15).value = "CANCELADA"
        _cortada(ws, 100800, 40)
    _corte(carga, duas)
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    assert _tipos(_atualizar(carga)) == [] and (_saldo(), _pesos_dos_cortes(100800)) == (780, [40])


def test_op_digitada_com_o_numero_de_outra(carga):
    """A linha entrou como 100900 e era da 100801; no dia da correção entra também a linha certa da 100900."""
    _corte(carga, lambda ws: _linha_aberta(ws, 100900))
    _atualizar(carga)

    def corrigir(ws):
        ws.cell(ws.max_row, 2).value = 100801
        _linha_aberta(ws, 100900)
        ws.cell(ws.max_row, 3).value, ws.cell(ws.max_row, 6).value = 19950, 9
    _corte(carga, corrigir)
    rel = _atualizar(carga)
    assert rel["solicitacoes"] == [] and sorted(_tipos(rel)) == ["LINHA_NOVA_DA_OP", "OP_TROCADA"]
    _trocar_op(100900, 100801)
    assert [s["op"] for s in _atualizar(carga)["solicitacoes"]] == [100900]
    assert [p[:2] for p in _pedidos(100801, 100900)] == [(100801, 4), (100900, 9)]


def test_op_trocada_no_sistema_com_a_linha_velha_e_a_nova(carga):
    _corte(carga, lambda ws: _linha_aberta(ws, 100800))
    _atualizar(carga)
    _trocar_op(100800, 100810)
    _corte(carga, lambda ws: _linha_aberta(ws, 100810))
    rel = _atualizar(carga)
    assert rel["solicitacoes"] == [] and "OP_TROCADA" in _tipos(rel)


def test_pedido_cancelado_e_reativado_na_mesma_linha(carga):
    _corte(carga, lambda ws: (_linha_aberta(ws, 100800), ws.cell(ws.max_row, 15, "CANCELADA")))
    _atualizar(carga)
    _corte(carga, lambda ws: ws.cell(ws.max_row, 15, "EM PROCESSO"))
    assert [s["op"] for s in _atualizar(carga)["solicitacoes"]] == [100800]
    assert _atualizar(carga)["solicitacoes"] == []
    _corte(carga, lambda ws: ws.cell(ws.max_row, 15, "CANCELADA"))
    assert _tipos(_atualizar(carga)) == ["CANCELADO_NA_PLANILHA"]


def test_pedido_cancelado_no_sistema_nao_volta(carga):
    from app.models import SolicitacaoCorte
    _corte(carga, lambda ws: _linha_aberta(ws, 100800))
    _atualizar(carga)
    with _db() as db:
        db.query(SolicitacaoCorte).filter_by(op=100800).one().situacao = "CANCELADA"
        db.commit()
    assert _atualizar(carga)["solicitacoes"] == [] and len(_pedidos(100800)) == 1


def test_pedido_cancelado_e_refeito_em_outra_linha(carga):
    from app.models import SolicitacaoCorte
    _corte(carga, lambda ws: _linha_aberta(ws, 100800))
    _atualizar(carga)
    _corte(carga, lambda ws: (ws.cell(ws.max_row, 15, "CANCELADA"), _linha_aberta(ws, 100800),
                              ws.cell(ws.max_row, 6, 6)))
    rel = _atualizar(carga)
    assert sorted(_tipos(rel)) == ["CANCELADO_NA_PLANILHA", "LINHA_NOVA_DA_OP"]
    assert "Entra sozinho" in next(x["texto"] for x in rel["conferir"] if x["tipo"] == "LINHA_NOVA_DA_OP")
    with _db() as db:                                 # a pessoa cancela o pedido antigo
        db.query(SolicitacaoCorte).filter_by(op=100800).one().situacao = "CANCELADA"
        db.commit()
    rel = _atualizar(carga)
    assert [(s["op"], s["pecas"]) for s in rel["solicitacoes"]] == [(100800, 6)] and _tipos(_atualizar(carga)) == []


def test_uma_das_duas_linhas_da_op_cancelada(carga):
    _corte(carga, lambda ws: (_linha_aberta(ws, 100800), _linha_aberta(ws, 100800), ws.cell(ws.max_row, 6, 6)))
    _atualizar(carga)
    _corte(carga, lambda ws: ws.cell(ws.max_row, 15, "CANCELADA"))
    assert _tipos(_atualizar(carga)) == ["CANCELADO_NA_PLANILHA"]


@pytest.mark.parametrize("linhas", [1, 2])
def test_linha_do_pedido_apagada_avisa(carga, linhas):
    _corte(carga, lambda ws: [_linha_aberta(ws, 100800) for _ in range(linhas)])
    _atualizar(carga)
    _corte(carga, lambda ws: ws.delete_rows(ws.max_row))
    assert _tipos(_atualizar(carga)) == ["PEDIDO_SAIU_DA_PLANILHA"]


@pytest.mark.parametrize("caso", ["linha copiada", "outra remessa"])
def test_sa_a_mais_que_o_corte_da_op(carga, caso):
    """Um corte de 4 peças, que já tem o SA: o segundo SA não tem corte."""
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _sas(carga, lambda ws: _sa(ws, 100800, 40, 40001))
    _atualizar(carga)
    _sas(carga, lambda ws: _sa(ws, 100800, 40 if caso == "linha copiada" else 42, 40001))
    rel = _atualizar(carga)
    assert (_sas_no_sistema(100800), _tipos(rel)) == ([(100800, 40001, 4, 40.0, True)], ["SA_A_MAIS_NA_PLANILHA"])


def test_op_do_sa_corrigida_com_outro_sa_de_mesmo_codigo_na_op_antiga(carga):
    """O SA da 100802 foi digitado na 100801; no dia seguinte a OP é corrigida e entra a linha certa da 100801."""
    _corte(carga, lambda ws: (_cortada(ws, 100801, 55), _cortada(ws, 100802, 40)))
    _estoque(carga, lambda ws: _baixas(ws, (100801, 55), (100802, 40), saldo=725))
    _sas(carga, lambda ws: _sa(ws, 100801, 40, 40001))
    _atualizar(carga)
    _sas(carga, lambda ws: (ws.cell(ws.max_row, 2, 100802), _sa(ws, 100801, 55, 40001)))
    rel = _atualizar(carga)
    assert (_sas_no_sistema(100801, 100802), _tipos(rel)) == ([(100801, 40001, 4, 40.0, True)], ["SA_MUDOU_DE_OP"])


def test_conteiner_do_sa_digitado_com_espaco(carga):
    _corte(carga, lambda ws: _cortada(ws, 100800, 40))
    _estoque(carga, lambda ws: _baixas(ws, (100800, 40), saldo=780))
    _sas(carga, lambda ws: _sa(ws, 100800, 40, 40001, ct="CH 33K"))
    _atualizar(carga)
    assert _sas_no_sistema(100800) == [(100800, 40001, 4, 40.0, True)]


def test_limite_recusa_a_planilha_errada(base, tmp_path):  # noqa: F811
    from app.carga.gravar import CargaRecusada
    _planilhas(tmp_path)
    _rodar(tmp_path)
    _novidades(tmp_path)
    antes = _contar()
    with pytest.raises(CargaRecusada):
        _atualizar(tmp_path, limite=1)
    assert _contar() == antes


def test_acrescentar_nao_combina_com_limpar(tmp_path):
    from app.carga.__main__ import main
    with pytest.raises(SystemExit):
        main(["--pasta", str(tmp_path), "--saida", str(tmp_path), "--acrescentar", "--limpar"])
