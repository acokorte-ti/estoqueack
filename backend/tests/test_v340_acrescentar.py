"""Atualização diária pelas planilhas (spec v3.36 §10.10): só acrescenta. Planilhas sintéticas da `test_carga`."""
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
    return plano.montar(ctx, e, h, planilhas.ler_geral(pasta), planilhas.ler_corte(pasta), planilhas.ler_sa(pasta))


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
