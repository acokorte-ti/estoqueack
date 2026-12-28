#!/usr/bin/env bash
# Atualização diária pelas 4 planilhas: só acrescenta o que falta (spec v3.35 §10.10). Roda no PC do Eduardo (Git Bash)
# e usa UMA conexão SSH.
#   deploy/carga/atualizar_planilhas.sh ../planilhas/2026-12-28              lista do que entraria (não grava)
#   deploy/carga/atualizar_planilhas.sh ../planilhas/2026-12-28 --gravar     backup e gravação
# Fora do repositório, em ../carga/: correcoes_carga.json e conteineres_liberados.txt (um contêiner conferido por linha).
# O resultado (JSON) fica em ../carga/relatorios/ e é impresso na tela.
set -euo pipefail
RAIZ=$(cd "$(dirname "$0")/../.." && pwd)
CARGA="$RAIZ/../carga"
PASTA=$(cd "${1:?informe a pasta com as 4 planilhas}" && pwd)
GRAVAR=nao
if [ "${2:-}" = "--gravar" ]; then GRAVAR=sim; elif [ -n "${2:-}" ]; then echo "opção desconhecida: $2" >&2; exit 1; fi
SSH=ssh; CFG=()
if [ -x /c/Windows/System32/OpenSSH/ssh.exe ]; then
  SSH=/c/Windows/System32/OpenSSH/ssh.exe; CFG=(-F "$(cygpath -w "$HOME/.ssh/config")")
fi
LIBERADOS=$(sed 's/#.*//' "$CARGA/conteineres_liberados.txt" 2>/dev/null | tr -d ' \r' | grep -E '^[A-Za-z0-9]+$' | paste -sd, - || true)

TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
mkdir "$TMP/planilhas"
cp "$PASTA"/*.xlsx "$CARGA/correcoes_carga.json" "$TMP/planilhas/"
cat > "$TMP/rodar.sh" <<'REMOTO'
set -euo pipefail
GRAVAR=$1; DATA=$2; LIBERADOS=${3:-}
AQUI=$(cd "$(dirname "$0")" && pwd)
trap 'rm -rf "$AQUI"' EXIT
D=~/estoqueack-carga/planilhas/$DATA
mkdir -p "$D"; chmod 700 "$D"; cp "$AQUI"/planilhas/* "$D"/; chmod 600 "$D"/*
cd ~/apps/estoqueack
C=$(docker compose ps -q api)
docker exec -u 0 "$C" sh -c 'rm -rf /tmp/atualizacao && mkdir -p /tmp/atualizacao/planilhas /tmp/atualizacao/saida'
docker cp "$AQUI"/planilhas/. "$C":/tmp/atualizacao/planilhas/ >/dev/null
docker exec -u 0 "$C" chown -R app /tmp/atualizacao
ARGS=(--pasta /tmp/atualizacao/planilhas --saida /tmp/atualizacao/saida --sem-conferir-ops --acrescentar
      --correcoes /tmp/atualizacao/planilhas/correcoes_carga.json)
if [ -n "$LIBERADOS" ]; then ARGS+=(--conteineres "$LIBERADOS"); fi
if [ "$GRAVAR" = sim ]; then
  deploy/backup/backup.sh >&2
  ARGS+=(--importar)
fi
docker exec "$C" python -m app.carga "${ARGS[@]}" >&2
docker exec "$C" sh -c 'cat /tmp/atualizacao/saida/atualizacao_*.json'
docker exec -u 0 "$C" rm -rf /tmp/atualizacao
REMOTO
mkdir -p "$CARGA/relatorios"
SAIDA="$CARGA/relatorios/atualizacao_$(date +%Y%m%d_%H%M)_$([ $GRAVAR = sim ] && echo gravada || echo previa).json"
tar -C "$TMP" -czf - . | "$SSH" "${CFG[@]}" -o BatchMode=yes system-lab \
  "D=\$(mktemp -d) && tar xzmf - -C \$D && bash \$D/rodar.sh $GRAVAR $(date +%F) '$LIBERADOS'" > "$SAIDA" \
  || { rm -f "$SAIDA"; echo "FALHOU: nada foi confirmado; ver a mensagem acima" >&2; exit 1; }
cat "$SAIDA"
echo "resultado: $SAIDA" >&2
