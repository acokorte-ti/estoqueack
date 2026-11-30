"""Carga (2026-11-30): a DESCRIÇÃO do Estoque Geral é um PROCV no relatório do Mega e dá #N/A quando o código sai
do relatório. A carga usa a descrição do Mega para o código, em vez de criar liga e material "#N/A"."""
from __future__ import annotations

from datetime import date

from app.carga import plano
from tests.test_v311_correcoes_carga import _g


def _montar(geral, mega):
    ctx = plano.Contexto({}, mega, None, lambda _o: None, date(2026, 11, 30))
    return plano.montar(ctx, [], [], list(geral), [], [])


def test_descricao_com_erro_do_excel_usa_a_do_mega():
    mega = {90001: {"saldo_kg": 0.0, "descricao": "AISI-H13 RED 201MM", "peso_especifico": None}}
    pl = _montar([_g(24, 90001, "#N/A", rio=707.5), _g(25, 90002, "#REF!"), _g(26, None, "#N/A", rio=3.0),
                  _g(27, 90003, "AISI-D2 30X90MM")], mega)
    assert "#N/A" not in pl.ligas_novas and "#REF!" not in pl.ligas_novas
    item = pl.itens[("CM", 90001)]
    assert item.descricao == "AISI-H13 RED 201MM" and item.diametro == 201
    assert ("CM", 90002) not in pl.itens and ("CM", 90003) in pl.itens
    tipos = [p.tipo for p in pl.pendencias]
    assert tipos.count("DESCRICAO_DO_MEGA") == 1 and tipos.count("DESCRICAO_COM_ERRO") == 2
    assert "DESCRICAO_NAO_INTERPRETADA" not in tipos
