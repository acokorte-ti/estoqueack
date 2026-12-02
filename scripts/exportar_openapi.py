"""Exporta o OpenAPI da API (app.main) para frontend/src/api/openapi.json.

Serve para o frontend checar, no build, o corpo de cada gravação contra o modelo Pydantic da rota
(o 422 do corte em Itu em 2026-12-01 passou porque ninguém comparava a tela com a API).

Não precisa de banco nem de segredo: monta o mesmo ambiente dos testes (backend/tests/conftest.py), roda numa
pasta temporária (nenhum .env é lido) e só chama app.openapi(), que não abre conexão.

Uso (da raiz do repositório ou de qualquer pasta):
    backend/.venv/Scripts/python.exe scripts/exportar_openapi.py          # grava o arquivo
    python scripts/exportar_openapi.py --conferir                          # só confere (CI): sai com 1 se mudou

A saída é estável: chaves ordenadas, indentação de 2, UTF-8, final de linha LF e quebra de linha no fim.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BACKEND = RAIZ / "backend"
DESTINO = RAIZ / "frontend" / "src" / "api" / "openapi.json"


def gerar() -> str:
    """Devolve o OpenAPI da API como texto JSON estável."""
    pasta = tempfile.mkdtemp(prefix="estoqueack-openapi-")
    # Ambiente dos testes: banco SQLite descartável (nunca aberto), sem Mega, sem e-mail, sem segredo real.
    os.environ["APP_ENV"] = "test"
    os.environ["DATABASE_URL"] = f"sqlite:///{Path(pasta, 'openapi.db').as_posix()}"
    os.environ["APP_SECRET_KEY"] = "openapi-sem-segredo"
    os.environ["MEGA_HABILITADO"] = "false"
    os.environ["MODO_TESTE"] = "false"
    os.chdir(pasta)  # a Config lê ".env" da pasta atual: aqui não há nenhum
    sys.path.insert(0, str(BACKEND))

    from app.main import app  # import só aqui: depois de montar o ambiente acima

    esquema = app.openapi()
    return json.dumps(esquema, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--conferir", action="store_true",
                   help="não grava; sai com código 1 se o arquivo versionado estiver diferente do gerado")
    args = p.parse_args()

    texto = gerar()
    # bytes, sem tradução de fim de linha: um CRLF no arquivo versionado também conta como diferença
    atual = DESTINO.read_bytes().decode("utf-8") if DESTINO.exists() else None
    if args.conferir:
        if atual != texto:
            print(f"{DESTINO.relative_to(RAIZ).as_posix()} desatualizado: rode "
                  "'python scripts/exportar_openapi.py' e 'npm run tipos-api' (frontend) e commite os dois.",
                  file=sys.stderr)
            return 1
        print(f"{DESTINO.relative_to(RAIZ).as_posix()} em dia.")
        return 0
    if atual == texto:
        print(f"{DESTINO.relative_to(RAIZ).as_posix()} já estava em dia.")
        return 0
    with open(DESTINO, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    print(f"{DESTINO.relative_to(RAIZ).as_posix()} gravado ({len(texto.encode('utf-8'))} bytes).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
