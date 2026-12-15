"""Parte C1: matriz perfil × tela (especificação §4.1, R009) aplicada pela API.

Para cada ação, os perfis que NÃO têm permissão recebem 403; os que têm passam da checagem de perfil (podem receber
404/409/422 porque o corpo é vazio e os ids não existem — o que importa aqui é não ser 403). Admin pode tudo.
"""
import pytest

from tests.fluxo_util import criar_usuarios, entrar

pytest.importorskip("fastapi")

ITU, RJ, ANALISE, FIN, SA, ADMIN = "itu", "rj", "analise", "financeiro", "sa", "admin"

# (método, url, perfis com permissão, tela)
MATRIZ = [
    ("POST", "/api/solicitacoes/validar", {ITU}, "T07 nova solicitação"),
    ("POST", "/api/solicitacoes/999/cancelar", {ITU}, "T08 cancelar"),
    ("POST", "/api/solicitacoes/999/trocar-op", {ITU}, "T08 trocar OP"),
    ("GET", "/api/fila-rj", {ITU, RJ}, "T09 fila RJ (Itu só consulta)"),
    ("POST", "/api/solicitacoes/999/material-insuficiente", {RJ}, "T09 material insuficiente"),
    ("POST", "/api/solicitacoes/999/em-processo", {RJ}, "T09 marcar em processo"),
    ("POST", "/api/solicitacoes/999/corte/validar", {RJ}, "T10 registrar corte"),
    ("GET", "/api/cops", {ITU, RJ, ANALISE, FIN, SA}, "T11 COP (consulta)"),
    ("POST", "/api/cops", {RJ}, "T11 novo COP"),
    ("POST", "/api/cops/999/fechar", {RJ}, "T11 fechar COP"),
    ("POST", "/api/cops/999/nf", {RJ}, "T11 NF"),
    ("GET", "/api/recebimentos", {ITU, RJ}, "T12 receber (RJ consulta)"),
    ("POST", "/api/cops/999/receber/validar", {ITU}, "T12 receber"),
    ("POST", "/api/cortes-itu/validar", {ITU}, "T13 corte em Itu"),
    ("GET", "/api/sas", {ITU, RJ, ANALISE, FIN, SA}, "T14 SA (consulta)"),
    ("GET", "/api/mega/sas?texto=777", {ITU, RJ, ANALISE, FIN, SA}, "T14 buscar SA no Mega (só leitura)"),
    ("POST", "/api/sas/999/codigo/validar", {SA}, "T14 informar código (só a Amanda)"),
    ("POST", "/api/sas/999/codigo", {SA}, "T14 gravar código (só a Amanda)"),
    ("PATCH", "/api/sas/999", {ITU, FIN}, "T14 editar (Financeiro: só o PREÇO/KG; Itu: o resto)"),
    ("POST", "/api/sas/preparar", {ITU}, "T14 marcar como preparado"),
    ("POST", "/api/sas/verificar", {ITU}, "T14 verificar no Mega"),
    ("GET", "/api/conciliacao", {ITU, ANALISE}, "T16 conferir com o Mega"),
    ("GET", "/api/entradas-mega", {ITU, ANALISE}, "T15 entradas do Mega sem lote"),
    ("POST", "/api/entradas-nf/validar", {RJ}, "T06 entrada por NF"),
    ("POST", "/api/lotes/999/destinacoes", {ITU, ANALISE}, "T17 reservas e restrições"),
    ("POST", "/api/lotes/999/ajuste/validar", {ITU}, "T18 ajuste"),
    ("POST", "/api/movimentos/999/estorno", {ITU, RJ}, "T18 estorno (RJ só os próprios)"),
    ("POST", "/api/lotes/999/atribuir-origem", {ITU}, "T05 atribuir origem"),
    ("PATCH", "/api/parametros/TOLERANCIA_EXCESSO_PCT", set(), "T23 parâmetros (só Admin)"),
    ("POST", "/api/mega/sincronizar", {ITU, ANALISE}, "Sincronizar agora"),
    ("GET", "/api/relatorios/resumo", {ITU, RJ, ANALISE, FIN, SA}, "T19 relatórios (todos; RJ só o RJ no Rio)"),
]


@pytest.fixture()
def usuarios(client):
    return criar_usuarios(client)


@pytest.mark.parametrize("perfil", [ITU, RJ, ANALISE, FIN, SA, ADMIN])
def test_matriz_perfil_tela(client, usuarios, perfil):
    h = entrar(client, usuarios[perfil])
    if perfil == ADMIN:
        # o admin de teste trocou a senha em criar_usuarios; entrar já devolve o CSRF
        pass
    erros = []
    for metodo, url, permitidos, tela in MATRIZ:
        r = client.request(metodo, url, json={}, headers=h)
        pode = perfil == ADMIN or perfil in permitidos
        if pode and r.status_code == 403:
            erros.append(f"{tela}: {perfil} deveria poder ({metodo} {url}) e recebeu 403")
        if not pode and r.status_code != 403:
            erros.append(f"{tela}: {perfil} NÃO deveria poder ({metodo} {url}) e recebeu {r.status_code}")
    assert not erros, "\n".join(erros)


def test_operacao_rj_nao_ve_rascunho_nem_lote_de_itu(client, usuarios):
    """P10: o Marcelo só enxerga RJ no Rio (lotes de outros estoques respondem 404)."""
    from tests.fluxo_util import catalogo_e_lotes
    ids = catalogo_e_lotes()
    h = entrar(client, usuarios[RJ])
    assert client.get(f"/api/lotes/{ids['lmega']}").status_code == 404
    assert client.get(f"/api/lotes/{ids['l33']}").status_code == 200
    estoques = {x["estoque"] for x in client.get("/api/lotes").json()["itens"]}
    assert estoques <= {"RJ_NO_RIO"}
    del h
