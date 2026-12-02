"""Fornece o gateway do Mega para a API (um pool por processo). Testes podem trocar via `definir`."""
from __future__ import annotations

import threading

from app.core.config import Config, conferir_mega_falso, get_config

from .gateway import MegaFalso, MegaGateway, OracleMegaGateway

_lock = threading.Lock()
_gateway: MegaGateway | None = None


class MegaIndisponivel(RuntimeError):
    pass


def obter() -> MegaGateway:
    global _gateway
    if _gateway is not None:
        return _gateway
    cfg = get_config()
    if cfg.mega_falso:
        with _lock:
            if _gateway is None:
                _gateway = mega_falso(cfg)
        return _gateway
    if not cfg.mega_habilitado:
        raise MegaIndisponivel("Integração com o Mega desligada neste ambiente.")
    with _lock:
        if _gateway is None:
            try:
                _gateway = OracleMegaGateway(cfg)
            except Exception as e:  # noqa: BLE001 — falha de rede/credencial não pode derrubar a API
                raise MegaIndisponivel(f"Não foi possível conectar ao Mega: {type(e).__name__}") from e
    return _gateway


def mega_falso(cfg: Config) -> MegaFalso:
    """Mega com dados fictícios do ponta a ponta pelas telas (MEGA_FALSO=true). Confere o ambiente de novo aqui:
    mesmo que alguém pule o get_config, fora de APP_ENV=e2e o gateway falso não é criado."""
    conferir_mega_falso(cfg)
    if not cfg.mega_falso:
        raise RuntimeError("MEGA_FALSO desligado.")
    from app.jobs.semear_e2e import mega_falso_e2e   # import tardio: só no ambiente e2e
    return mega_falso_e2e()


def definir(g: MegaGateway | None) -> None:
    """Usado nos testes (MegaFalso)."""
    global _gateway
    _gateway = g
