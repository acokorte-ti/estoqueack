"""Atualização diária pelas planilhas (spec v3.35 §10.10): só acrescenta. Planilhas sintéticas da `test_carga`."""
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
    _editar(tmp_path, P.ARQ_ESTOQUE, "ESTOQUE 2026", lambda ws: _baixar(ws, 100892, 40, 780))
    rel = _atualizar(tmp_path)
    assert [(b["op"], b["op_na_planilha"], b["kg"]) for b in rel["baixas"]] == [(100801, 100892, 40)]
    with SessionLocal() as db:
        m = db.scalars(select(Movimento).order_by(Movimento.id.desc())).first()
        assert (m.op, float(m.kg)) == (100801, -40) and m.liberacao_id and "OP 100892" in m.justificativa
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
