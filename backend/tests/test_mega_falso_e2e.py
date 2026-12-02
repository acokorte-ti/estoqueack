"""Mega falso do ponta a ponta pelas telas (deploy/e2e/telas): só liga com MEGA_FALSO=true e APP_ENV=e2e.

Em produção/homologação (ou em qualquer outro APP_ENV) a API se recusa a subir: get_config() levanta erro, e a fábrica
do gateway confere de novo antes de criar o Mega falso. A semente também recusa outro ambiente e banco que não seja
SQLite.
"""
import pytest

from app.core.config import Config, conferir_mega_falso, get_config
from app.integrations.mega import fabrica
from app.integrations.mega.gateway import MegaFalso


@pytest.fixture
def config_limpa():
    """Zera o cache do get_config e o gateway antes e depois (o monkeypatch devolve as variáveis depois deste)."""
    get_config.cache_clear()
    fabrica.definir(None)
    yield
    get_config.cache_clear()
    fabrica.definir(None)


@pytest.mark.parametrize("ambiente", ["prod", "homolog", "dev", "test", ""])
def test_mega_falso_recusado_fora_do_e2e(ambiente):
    with pytest.raises(RuntimeError, match="MEGA_FALSO recusado"):
        conferir_mega_falso(Config(app_env=ambiente, mega_falso=True))


def test_mega_falso_recusado_junto_com_o_mega_real():
    with pytest.raises(RuntimeError, match="MEGA_HABILITADO"):
        conferir_mega_falso(Config(app_env="e2e", mega_falso=True, mega_habilitado=True))


def test_sem_mega_falso_nada_muda():
    for ambiente in ("prod", "homolog", "dev", "e2e"):
        conferir_mega_falso(Config(app_env=ambiente, mega_falso=False))


@pytest.mark.parametrize("ambiente", ["prod", "homolog"])
def test_api_nao_sobe_com_mega_falso_em_producao(monkeypatch, config_limpa, ambiente):
    monkeypatch.setenv("APP_ENV", ambiente)
    monkeypatch.setenv("APP_SECRET_KEY", "x" * 32)
    monkeypatch.setenv("MEGA_FALSO", "true")
    with pytest.raises(RuntimeError, match="MEGA_FALSO recusado"):
        get_config()
    with pytest.raises(RuntimeError, match="MEGA_FALSO recusado"):
        fabrica.obter()


def test_fabrica_confere_o_ambiente_de_novo():
    with pytest.raises(RuntimeError, match="MEGA_FALSO recusado"):
        fabrica.mega_falso(Config(app_env="prod", mega_falso=True))
    with pytest.raises(RuntimeError, match="desligado"):
        fabrica.mega_falso(Config(app_env="e2e", mega_falso=False))


def test_mega_falso_no_e2e_tem_as_ops_ficticias(monkeypatch, config_limpa):
    monkeypatch.setenv("APP_ENV", "e2e")
    monkeypatch.setenv("MEGA_FALSO", "true")
    monkeypatch.setenv("MEGA_HABILITADO", "false")
    g = fabrica.obter()
    assert isinstance(g, MegaFalso)
    op = g.ordem_producao(900101)
    assert op is not None and op.situacao == "AB" and op.cliente == "CLIENTE FICTICIO"
    assert op.data_recebimento > op.data_emissao        # datas relativas a hoje, não fixas
    assert [c.tipo for c in g.estrutura_op(900101)] == ["SA"]
    st = g.situacao_sa(990501, op.data_emissao)
    assert st.existe and st.ativo and st.qtd_entrada == 0   # SA sem carga: a confirmação é a de teste do Admin
    assert g.ordem_producao(100592) is None                 # nada de OP real


def test_semente_recusa_outro_ambiente_e_outro_banco(monkeypatch):
    from app.jobs import semear_e2e
    monkeypatch.setenv("APP_ENV", "homolog")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///nao-usado.db")
    assert semear_e2e.main() == 2
    monkeypatch.setenv("APP_ENV", "e2e")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://localhost/estoqueack")
    assert semear_e2e.main() == 2
