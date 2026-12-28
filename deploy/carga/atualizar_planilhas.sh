#!/usr/bin/env bash
# Atualização diária pelas 4 planilhas: só acrescenta o que falta (spec v3.37 §10.10). Roda no PC do Eduardo (Git Bash)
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
  # o HOME do Git Bash pode ser a unidade de rede (U:); a configuração do ssh fica no perfil do Windows
  SSH=/c/Windows/System32/OpenSSH/ssh.exe; CFG=(-F "$(cygpath -w "${USERPROFILE:-$HOME}/.ssh/config")")
fi
# um por linha ou separados por vírgula, ";" ou TAB; "CH 13EA" vale CH13EA. O que não for código para tudo
LIBERADOS=$(sed 's/^\xEF\xBB\xBF//; s/#.*//' "$CARGA/conteineres_liberados.txt" 2>/dev/null | tr ',;\t' '\n\n\n' \
  | tr -d ' \r' | tr '[:lower:]' '[:upper:]' | sed '/^$/d' || true)
if [ -n "$LIBERADOS" ] && RUIM=$(grep -vE '^[0-9A-Z]{1,8}$' <<<"$LIBERADOS"); then
  echo "conteineres_liberados.txt: código de contêiner inválido: $RUIM" >&2; exit 1
fi
LIBERADOS=$(paste -sd, - <<<"$LIBERADOS")

mkdir -p "$CARGA/relatorios"
SAIDA="$CARGA/relatorios/atualizacao_$(date +%Y%m%d_%H%M%S)_$([ $GRAVAR = sim ] && echo gravada || echo previa).json"
TMP=$(mktemp -d); trap 'rm -rf "$TMP" "$SAIDA.parcial"' EXIT
mkdir "$TMP/planilhas"
cp "$PASTA"/[!~]*.xlsx "$CARGA/correcoes_carga.json" "$TMP/planilhas/"
cat > "$TMP/rodar.sh" <<'REMOTO'
set -euo pipefail
GRAVAR=$1; DATA=$2; LIBERADOS=${3:-}
AQUI=$(cd "$(dirname "$0")" && pwd)
trap 'rm -rf "$AQUI"' EXIT
D=~/estoqueack-carga/planilhas/$DATA
mkdir -p "$D"; chmod 700 "$D"; cp "$AQUI"/planilhas/* "$D"/; chmod 600 "$D"/*
cd ~/apps/estoqueack
C=$(docker compose ps -q api)
T=/tmp/atualizacao.$$                      # pasta própria: duas rodadas ao mesmo tempo não misturam os arquivos
trap 'rm -rf "$AQUI"; docker exec -u 0 "$C" rm -rf "$T" || true' EXIT
docker exec -u 0 "$C" mkdir -p "$T/planilhas" "$T/saida"
docker cp "$AQUI"/planilhas/. "$C":"$T"/planilhas/ >/dev/null
docker exec -u 0 "$C" chown -R app "$T"
ARGS=(--pasta "$T/planilhas" --saida "$T/saida" --sem-conferir-ops --acrescentar
      --correcoes "$T/planilhas/correcoes_carga.json")
if [ -n "$LIBERADOS" ]; then ARGS+=(--conteineres "$LIBERADOS"); fi
if [ "$GRAVAR" = sim ]; then
  B=0; deploy/backup/backup.sh >&2 || B=$?
  # 3 = o backup local está feito e só a cópia externa falhou
  if [ $B -eq 3 ]; then echo "AVISO: a cópia externa do backup falhou; o backup local está feito" >&2
  elif [ $B -ne 0 ]; then echo "o backup falhou (código $B)" >&2; exit 3; fi
  ARGS+=(--importar)
fi
docker exec "$C" python -m app.carga "${ARGS[@]}" >&2
docker exec "$C" sh -c "cat $T/saida/atualizacao_*.json"
REMOTO
COD=0
tar -C "$TMP" -czf - . | "$SSH" "${CFG[@]}" -o BatchMode=yes system-lab \
  "D=\$(mktemp -d) && tar xzmf - -C \$D && bash \$D/rodar.sh $GRAVAR $(date +%F) '$LIBERADOS'" > "$SAIDA.parcial" || COD=$?
if [ $COD -ne 0 ]; then
  # 2 = planilha com a estrutura mudada, 3 = backup, 5 = atualização recusada: param antes de gravar
  if [ $GRAVAR = nao ] || [ $COD -eq 2 ] || [ $COD -eq 3 ] || [ $COD -eq 5 ]; then
    echo "FALHOU (código $COD): nada foi gravado; ver a mensagem acima" >&2
  else
    echo "FALHOU (código $COD) sem confirmar se gravou: rodar a lista (sem --gravar); o que já entrou não aparece nela" >&2
  fi
  exit $COD
fi
mv "$SAIDA.parcial" "$SAIDA"
cat "$SAIDA"
echo "resultado: $SAIDA" >&2
