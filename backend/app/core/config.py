"""Configuração central, lida de variáveis de ambiente (.env)."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "dev"
    app_domain: str = "localhost"
    app_secret_key: str = "dev-inseguro"
    app_url: str = "https://estoque.acokorte.com.br"   # base dos links enviados por e-mail

    database_url: str = "sqlite:///./estoqueack_dev.db"

    admin_login: str = "admin"
    admin_nome: str = "Administrador"
    admin_senha_inicial: str = ""

    tolerancia_excesso_pct: float = 5.0
    tolerancia_falta_pct: float = 20.0
    tolerancia_sobremetal_pct: float = 20.0
    espessura_serra_mm: float = 3.0
    densidade_padrao: float = 7.85

    login_max_tentativas: int = 5
    login_bloqueio_minutos: int = 15
    sessao_horas: int = 10
    sessao_lembrar_dias: int = 30          # "Manter conectado"
    recuperacao_minutos: int = 30          # validade do link de recuperação de senha
    recuperacao_max_por_hora: int = 3      # pedidos de recuperação por usuário por hora

    # E-mail via Microsoft Graph (preferido): app do Entra ID com Mail.Send (aplicativo) restrito à caixa remetente.
    graph_tenant_id: str = ""
    graph_client_id: str = ""
    graph_client_secret: str = ""
    graph_remetente: str = ""              # ex.: "estoque.smtp@acokorte.com.br"

    # E-mail via SMTP (alternativa, só se o Graph não estiver configurado).
    smtp_host: str = ""
    smtp_porta: int = 587
    smtp_usuario: str = ""
    smtp_senha: str = ""
    smtp_remetente: str = ""               # ex.: "EstoqueACK <estoque.smtp@acokorte.com.br>"
    smtp_starttls: bool = True
    senha_tamanho_minimo: int = Field(default=6, ge=6)

    mega_habilitado: bool = False
    mega_dsn: str = ""
    mega_usuario: str = ""
    mega_senha: str = ""
    mega_escrita_habilitada: bool = False
    # Pasta do Oracle Instant Client 19 (o banco exige Native Network Encryption → modo thick)
    mega_instant_client: str = ""

    # Ferramenta de teste "Confirmar SA (teste)" (contrato §7.1). Desligada por padrão; nunca liga com APP_ENV=prod.
    modo_teste: bool = False

    # Mega falso com dados fictícios, só para o ponta a ponta pelas telas (deploy/e2e/telas). Liga só com
    # MEGA_FALSO=true **e** APP_ENV=e2e; em qualquer outro ambiente (prod, homolog, dev, test) a API não sobe
    # (conferir_mega_falso, chamado em get_config e de novo na fábrica do gateway).
    mega_falso: bool = False

    @property
    def producao(self) -> bool:
        return self.app_env in ("prod", "homolog")

    @property
    def modo_teste_ativo(self) -> bool:
        return self.modo_teste and self.app_env != "prod"


AMBIENTES_MEGA_FALSO = ("e2e",)


def conferir_mega_falso(cfg: Config) -> None:
    """Recusa o Mega falso fora do ambiente do ponta a ponta pelas telas (nunca em homologação/produção)."""
    if not cfg.mega_falso:
        return
    if cfg.producao or cfg.app_env not in AMBIENTES_MEGA_FALSO:
        raise RuntimeError(f"MEGA_FALSO recusado: só vale com APP_ENV=e2e (este ambiente é APP_ENV={cfg.app_env}).")
    if cfg.mega_habilitado:
        raise RuntimeError("MEGA_FALSO recusado: MEGA_HABILITADO também está ligado (escolha um só).")


@lru_cache
def get_config() -> Config:
    cfg = Config()
    if cfg.producao and cfg.app_secret_key in ("", "dev-inseguro", "troque-esta-chave"):
        raise RuntimeError("APP_SECRET_KEY precisa ser definida em homologação/produção.")
    conferir_mega_falso(cfg)
    return cfg
