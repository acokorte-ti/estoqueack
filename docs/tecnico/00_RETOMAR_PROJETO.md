# Como retomar o projeto: parte técnica

Este é o documento de passagem do chat TÉCNICO. Se a conversa se perder, comece por aqui. Última atualização: 2026-10-30.

## 1. Ordem de leitura

1. `Documents\projeto-controle_mp\coordenacao\`: README (regras entre os 3 chats), `ESTADO_TECNICO.md`, `PEDIDOS.md` e `DECISOES.md`.
2. Este arquivo.
3. `docs/02_proposta_arquitetura.md` (arquitetura e decisões de negócio) e `docs/03_especificacao_funcional.md` (telas e fluxos, dono: FUNCIONAL).
4. `docs/integracao_mega.md` (o banco do ERP), `docs/api/01_contrato_api.md` (a API) e `deploy/README-system-lab.md` (o servidor).

## 2. Onde está cada coisa

| O quê | Onde | Versionado? |
|---|---|---|
| Código, documentação, scripts | GitHub `acokorte-ti/estoqueack` (branch `main`) e cópia local em `Documents\projeto-controle_mp\estoqueack` | ✅ Git |
| Coordenação entre os chats | `Documents\projeto-controle_mp\coordenacao\` | ❌ **só no PC do Eduardo**. Fazer backup da pasta `Documents\projeto-controle_mp` |
| Planilhas originais | `Documents\projeto-controle_mp\*.xlsx` | ❌ de propósito (dados da empresa). Só no PC |
| Relatórios do mapeamento do Mega | `estoqueack\relatorio_mega_*.md` (local) | ❌ ignorados pelo Git. O resumo está em `docs/integracao_mega.md` |
| Sistema em homologação | servidor **system-lab**, pasta `~/apps/estoqueack` | o código vem do Git; a configuração **não** (ver §3) |
| Banco do EstoqueACK | PostgreSQL 16 no container `estoqueack-db-1`, volume `/var/lib/docker/volumes/estoqueack_pgdata/_data` | backup diário (§5) |
| Banco do Mega | Oracle 19c, DB System OCI `10.0.0.235`, PDB `dbmegaxt_pdb1`, esquema `ACOKORTE` | não é nosso, só lemos |

## 3. O que existe só no servidor (não está no Git)

Inventário de **onde** fica cada segredo e configuração. **Nenhuma senha está escrita aqui.**

| Item | Caminho no system-lab | Observação |
|---|---|---|
| Configuração do sistema (senha do PostgreSQL, chave da aplicação, credenciais do Mega) | `~/apps/estoqueack/.env` (600) | gerado no próprio servidor em 2026-10-29 |
| Senha inicial do admin `eduardo.macedo` | `~/.estoqueack_admin_inicial` (600) | **apagar depois do 1º acesso** |
| Senha GPG do backup | `~/.config/estoqueack/backup.env` (600) | **guardar no cofre de senhas.** Sem ela, nenhum backup abre |
| Credenciais do Mega (cópia) | `~/estoqueack-mapeamento/.mega_ro` (600) | usado pelos scripts de mapeamento |
| Backups | `/var/backups/estoqueack/` (700) | diários por 30 dias, mais `mensal/` por 12 meses |
| Deploy automático | `~/.local/bin/estoqueack-auto-deploy.sh` | se reinstala a partir de `deploy/auto/auto_deploy.sh` |
| Agendamentos (`crontab -l` do usuário `ubuntu`) | backup às 02h15, teste de restauração aos domingos 03h30, deploy a cada 5 min | |
| Logs | `~/.local/state/estoqueack-backup.log`, `~/.local/state/estoqueack-deploy.log` | |
| Site no nginx do servidor | `/etc/nginx/sites-available/estoqueack` (link em `sites-enabled`) | cópia de `deploy/nginx-host/estoque.acokorte.com.br.conf` |
| Lista de IPs do EstoqueACK | `/etc/nginx/snippets/ips-estoqueack.conf` | inclui `ips-empresa.conf` (comum aos outros sistemas) |
| Certificado HTTPS | `/etc/letsencrypt/live/estoque.acokorte.com.br/` | renovação automática (timer do certbot) |

No **PC do Eduardo**, dentro de `estoqueack\` e ignorados pelo Git:

- `.github_token`: token de push.
- `.mega_ro`: credenciais do Mega.
- `pass_bkp\`: anotação local da senha do backup (ver §8).

## 4. Acesso

| Destino | Como |
|---|---|
| system-lab | `ssh system-lab` (alias no `~/.ssh/config` do Eduardo: `ubuntu@204.216.137.171`). Ubuntu 22.04 ARM64, 4 vCPU, 15 GB, Docker, nginx 1.18 |
| Site | https://estoque.acokorte.com.br, só dos IPs liberados: Itu Agil 45.6.164.74, Itu Vivo 201.91.252.202 e Barra Mansa 200.165.13.229 e 187.14.220.63 (IP dinâmico: era 200.165.15.190; trocou em 2026-11-23 e de novo em 2026-12-17, as duas vezes com 403 no RJ porque o PC de lá não usa o certificado), **ou de qualquer IP com o certificado de cliente da AçoKorte** (desde 2026-11-23: `satisfy any` + `auth_request` no nginx; AC em `/etc/nginx/estoqueack-ca/`, só root; emitir para outro PC/celular: `sudo bash ~/acesso_certificado.sh <nome>` numa sessão `ssh system-lab` interativa, script em `deploy/nginx-host/`; o `.p12` vai para `../segredos/` e sai do servidor; vale 3 anos; revogar = apagar `ca.*` e emitir de novo). 403 de quem não tem certificado: IP recusado em `/var/log/nginx/error.log` |
| Mega (Oracle) | a partir do system-lab ou de dentro do container `api`. **Exige criptografia nativa (NNE)**, então precisa do Instant Client 19 (modo thick). Usuário `estoqueack_ro`, só leitura |
| GitHub | repositório `acokorte-ti/estoqueack` (**público**: avaliar se torna privado) |

## 5. Operação do dia a dia (no system-lab, em `~/apps/estoqueack`)

```bash
docker compose ps                                     # situação dos containers
docker compose logs --tail 100 api                    # logs da API
tail -20 ~/.local/state/estoqueack-deploy.log         # últimos deploys
tail -20 ~/.local/state/estoqueack-backup.log         # últimos backups
deploy/backup/backup.sh                               # backup manual
deploy/backup/testar_restauracao.sh                   # testa o último backup (sem tocar no banco em uso)
deploy/backup/restaurar.sh <arquivo>                  # RESTAURA de verdade (substitui o banco; pede confirmação)
curl -s http://127.0.0.1:8090/api/saude               # saúde da API
```

**Publicar uma versão nova:** basta fazer `push` na `main`. O CI roda (segredos; backend com OpenAPI em dia; frontend com tipos da API em dia; `telas`, o ponta a ponta pelo navegador; e build ARM64). Se ficar verde, o servidor publica sozinho em até 5 min, com backup prévio e rollback automático se o teste falhar. Para publicar só o frontend na mão: `ssh system-lab 'bash -s' < scripts/deploy_web.sh`.

**Modo de teste (só homologação, 2026-11-17):** `MODO_TESTE=true` no `.env` do system-lab liga a ferramenta "Confirmar SA (teste)" (contrato §7.1; `/api/saude` mostra `"modo_teste": true`). Com `APP_ENV=prod` ela fica desligada mesmo com a chave. **No dia da implantação:** `sed -i 's/^MODO_TESTE=.*/MODO_TESTE=false/' .env` junto com o `APP_ENV=prod` (`docs/tecnico/06_implantacao.md` §2.3) e recriar a API. Mudou o `.env`: `docker compose up -d --no-deps --force-recreate api` e `docker compose restart web`.

**Mudanças em `deploy/nginx-host/`** não são automáticas. Copie o arquivo para `/etc/nginx/...` e rode `sudo nginx -t && sudo systemctl reload nginx`, nunca com pipe no meio.

## 6. Lições aprendidas (não repetir)

| Problema | O que fazer |
|---|---|
| O **Snort do pfSense** bloqueia o IP com várias conexões SSH seguidas | Usar UMA sessão SSH persistente (`ssh -tt` + interação) ou um script por conexão. Não repetir comando que deu timeout: parar e investigar |
| O PC do Eduardo, pela **VPN site-to-site**, não completa a sessão Oracle (cai em 60 s) | Acessar o Oracle a partir do system-lab |
| O Mega exige **NNE**: o modo thin falha (DPY-3001) e o Instant Client 23 falha (ORA-28547) | Instant Client **19.27**, modo thick |
| **nginx 1.18** não aceita `http2 on;` | Usar `listen 443 ssl http2;` |
| `add_header` dentro de uma `location` **anula** os do nível acima | Cabeçalhos de segurança em `deploy/nginx-seguranca.conf`, incluídos em cada location |
| O `.env` tem espaços (formato do Docker) e quebra o `source` do bash | Os scripts leem só as variáveis necessárias (`ler_env`) |
| Cache negativo de DNS (TTL de 1 h): nome novo dá NXDOMAIN por até 1 hora | Esperar, ou limpar o cache do DNS interno (192.168.1.246, pfSense). Certbot: testar com `--dry-run` antes |
| O **sandbox do Claude sai com o IP do Eduardo** (201.91.252.202) | Para testar "de fora", usar o system-lab pelo IP público, que não está liberado |
| `MVT_ST_NUMDOC` no Mega também guarda número de NF | Filtrar `TPM_IN_CODIGO = 13` para baixas de OP |
| O Git no Windows não grava o "+x" dos scripts | `git update-index --chmod=+x <arquivo>` |
| O Desktop Commander bloqueia comandos com certas palavras (sudo etc.) e o PowerShell quebra aspas no ssh | Usar `cmd.exe` e mandar scripts por arquivo/stdin |
| Na sessão SSH do Desktop Commander, `git log` (e outros com paginador) abre o `less` e a sessão parece travada | Sempre `git --no-pager …`. Saída com atraso: ler com `read_process_output` (offset negativo), não abrir outra sessão |
| `sleep` longo dentro da sessão SSH do Desktop Commander faz a saída chegar muito atrasada e a sessão parecer travada | Esperar fora (no sandbox ou no PowerShell) e mandar só comandos curtos na sessão |
| Consultas ao Mega para diagnóstico | `~/estoqueack-mapeamento/q.sh sql/<arquivo>.sql [max]` no system-lab (container de mapeamento, só leitura; `W=<largura>` para colunas longas). Depois do REVOKE (02_grants_restritos.sql) o dicionário deixa de ser visível |
| **`git add -A` publicou uma senha** (§8) | Fazer commit só de arquivos explícitos e conferir `git status` antes. O CI tem gitleaks |
| A tela mandava `conferi_regra_reto: null` e a API exigia `bool`: todo corte em Itu sem sobra fora da bitola dava 422 por duas semanas (01/12), com os testes da API verdes | Tipos da tela gerados do OpenAPI (`Corpo<"X">`) e testes pelas telas no CI (2026-12-02, §7.8) |

## 7. Pendências técnicas (ver também `ESTADO_TECNICO.md`)

1. **Segurança:** pedir ao suporte do GitHub a remoção do cache dos commits antigos (§8). Rotacionar a senha GPG do backup (adiado pelo Eduardo). Avaliar tornar o repositório privado e trocar o `.github_token` por um com permissão mínima.
2. **Backup fora do servidor:** destino a definir com o Eduardo.
3. **Mega:** mapear o cliente da OP, os códigos de situação da OP e a carga de saldo do SA. Depois, trocar o `SELECT ANY TABLE` do `estoqueack_ro` por GRANTs por tabela.
4. **Fase 1** (depois da aprovação da especificação funcional): migração **0003** (a 0002 já é a `token_senha`) com solicitação, liberação, COP e recebimento; endpoints de T07 a T12; leitor das planilhas (T25).
5. **Monitoramento:** alerta de site fora do ar, de falha de backup e de falha de deploy.
6. **E-mail:** decidido em 2026-10-30 enviar pelo **Microsoft Graph** (app do Entra restrito à caixa compartilhada `estoque.smtp@acokorte.com.br`), não por SMTP AUTH (que está sendo retirado pela Microsoft). Código pronto (`app/services/email.py`, SMTP fica como alternativa). **Funcionando desde 2026-10-30** (teste real enviado do system-lab). Detalhes e manutenção em `docs/tecnico/02_email_graph.md`. O segredo vence em 2028-10-29.
7. **Pedidos abertos na coordenação:** R014 (FUNCIONAL: registrar usuários e recuperação na especificação) e R015 (FRONTEND: telas de login, recuperação e usuários). O caminho crítico continua sendo P02 a P12 e R003 a R009 (FUNCIONAL).

## 7.1 Situação em 2026-10-30 (fim do chat "BACKEND"; continua no chat "BACKEND 2")

- **No ar:** https://estoque.acokorte.com.br (só IPs liberados), com a API até o commit `fc13e54`: login, usuários (`nome.sobrenome`, senha definida pelo admin, opção de obrigar a troca), "Manter conectado", recuperação de senha por e-mail, calculadora, T04/T05 (lotes) e consulta de OP no Mega. São 60 testes.
- **Banco:** migrações 0001 e 0002 aplicadas; só existe o usuário `eduardo.macedo`. Os usuários matheus.almeida, renato.pinto, fabiano.camargo e marcello.teixeira serão criados pelo Eduardo, depois das telas do FRONTEND.
- **Mega ligado** na homologação (o `estoqueack_ro` ainda tem acesso amplo).
- **Como trabalhar no system-lab a partir do chat:** Desktop Commander com `start_process("ssh -tt -o ServerAliveInterval=30 system-lab", shell="cmd.exe")` e depois `interact_with_process`. **Uma sessão só.** Se ela parar de responder, conferir pelo site (`curl --resolve estoque.acokorte.com.br:443:204.216.137.171 …`, que funciona porque o sandbox sai com o IP do Eduardo) antes de abrir outra. O `sudo` está liberado no Desktop Commander.
- **Commit e push a partir do sandbox:** `git -c http.extraHeader="Authorization: Basic $(printf 'x-access-token:%s' "$(tr -d ' \r\n' < .github_token)" | base64 -w0)" push`. Adicionar só arquivos explícitos. Testes: venv em `/tmp/venv` (recriar com `pip install -r backend/requirements-dev.txt`). gitleaks em `/tmp/gitleaks` (baixar da release v8.21.2).

## 7.2 Situação em 2026-11-03 (Fase 1 iniciada)

- Especificação v3 liberada (R022). Migração **0003** criou o modelo da Fase 1. Serviços em `app/services/` (`solicitacoes`, `cops`, `sas`, `corte_itu`, `operacoes`, `movimentos`, `fluxo`, `ops`, `base`), rotas em `app/api/routes/` (`solicitacoes`, `cops`, `operacoes`, `notificacoes`). Contrato: `docs/api/02_contrato_fase1.md`.
- Regras de implementação: todo movimento passa por `movimentos.lancar` (saldo nunca negativo); a situação da solicitação é **derivada** (`fluxo.recalcular_solicitacao`); reserva = previsto ainda não cortado das solicitações Enviadas/Parciais + reservas de T17 (`movimentos.reservado`); validação = `Previa` + `exigir_sem_pendencias` (409 com a prévia), `ErroNegocio` = 400.
- Testes do fluxo usam `tests/fluxo_util.py` (usuários por perfil, catálogo, `MegaFalso`).
- **Git a partir do sandbox deixa `.git/index.lock` preso** (a pasta montada não deixa apagar). Commit e push pelo Windows (Desktop Commander, PowerShell).

## 7.3 Situação em 2026-11-03, tarde (chat BANCO E TESTES)

- **Mega fechado:** cliente/pedido e situações da OP, estrutura da OP (SA ou MP), confirmação do SA (entrada em peças, filiais 13/3), SA inativo, NCM/IPI e preço médio. Tudo em `docs/integracao_mega.md`, validado com dados reais.
- **Sincronização no ar:** migração **0004**, `app/services/sync_mega.py`, `app/jobs/agendador.py`, cron `deploy/cron/estoqueack-agendador.sh` (a cada 5 min, instalado no `crontab` do ubuntu em 2026-11-03), `POST /api/mega/sincronizar`. 1ª carga feita (107.840 movimentos).
- **GRANTs:** `scripts/mega/02_grants_restritos.sql`, para o Eduardo rodar como DBA.
- **Próximo:** Parte B (PostgreSQL de verdade: trigger, FOR UPDATE, migração sobe/desce, índices) e Parte C (testes).

## 7.4 Situação em 2026-11-04 (chat BANCO E TESTES, rodada 1 da COORDENAÇÃO)

- **Testes no PostgreSQL:** `TEST_DATABASE_URL=postgresql+psycopg://… pytest` (o banco indicado é APAGADO; esquema pelas migrações). O CI roda SQLite e PostgreSQL. `tests/test_postgres.py`: models = migrações, trigger de imutabilidade, 2 cortes simultâneos.
- **Regra de concorrência:** travar sempre com `lote_ou_404(travar=True)` / `obter(travar=True)` (FOR UPDATE + `populate_existing`); sem o `populate_existing` o 2º corte usava o saldo velho (bug achado e corrigido em `7790bfd`).
- **Migração 0005** (índices das telas; `mega_saldo.preco_medio` 6 casas). A próxima é a **0006**.
- **Ponta a ponta:** `deploy/e2e/rodar_e2e.sh` no system-lab copia o banco para `estoqueack_e2e`, roda os 5 caminhos (`app/jobs/e2e_caminhos.py`) com o Mega real e apaga a cópia. 1º ensaio em 04/11 com a carga: 5 caminhos OK, saldo = soma dos movimentos em todos os lotes.
- **Aceite:** `docs/tecnico/03_roteiro_aceite.md`. **Volume:** `VOLUME=1 … pytest tests/test_volume.py -s`.

## 7.5 Situação em 2026-11-12 (chat BANCO E TESTES, R048)

- **PostgreSQL local sem Docker** (máquina do Eduardo): `pip install --target <tmp> pgserver` (wheel Windows) e `pgserver.get_server(<pasta>)` dá um PostgreSQL 16 em 127.0.0.1; depois `TEST_DATABASE_URL=postgresql+psycopg://postgres@127.0.0.1:<porta>/<banco> pytest` (o banco é APAGADO). Fora do repo e do venv.
- **Migração 0008** revisada (sobe/desce/sobe, índice único parcial `uq_pend_entrada_aberta`, CHECKs). Aplicada na homologação. A próxima é a **0009**.
- **Ponta a ponta** (`app/jobs/e2e_caminhos.py`) confere também 8 % no corte em Itu do RJ em Itu (B), consumo misto sem `OP_DUPLICADA` (B2, só prévia), lote da entrada NF sem código do Mega (D) e `lotes_rj_com_codigo_mega = 0`. **Só passa depois da recarga do zero** (em 12/11 a homologação ainda tinha 198 lotes RJ com código da carga antiga).

## 7.6 Situação em 2026-11-17 (TÉCNICO, spec v3.11, R058)

- **Migração 0009** aplicada na homologação (deploy do `e2f54fb`, 08h47): `item_mp.restricao_uso`, `item_mp.paridade_item_id`, colunas do "Encerrar pendência" do peso real em `solicitacao_corte` e o parâmetro `PENDENCIA_PESO_REAL_DIAS`. Revisão do BANCO E TESTES pedida no R061.
- **Migração 0010** (spec v3.13, R063): colunas da regra do RETO em `corte_itu` e os parâmetros `RETO_ESP_LIMITE`, `RETO_LARG_MAX_ATE_LIMITE`, `RETO_LARG_MAX_ACIMA`; entra no próximo deploy automático. Revisão pedida no R066. A próxima é a **0011**.
- **Recarga do zero** da homologação em 17/11 08h47 (planilhas `~/estoqueack-carga/planilhas/2026-11-17/` + `~/estoqueack-carga/correcoes_carga.json`, backup antes `estoqueack_20261117_084553`), numa conexão SSH: `tar` (planilhas + correções + script) por `ssh system-lab 'tar -x … && bash recarga.sh <sha>'`; o script confere o commit publicado, faz backup, sincroniza o Mega (`app.jobs.agendador --forcar`), prévia, `--importar --limpar`, conferência no banco e devolve os relatórios em base64 na mesma saída. Números em `docs/coordenacao/ESTADO_TECNICO.md`.

## 7.7 Situação em 2026-11-17 (chat BANCO E TESTES, recarga de 17/11 e R061)

- **Conferência independente da recarga OK** (Estoque Mega 410 códigos = saldo do Mega, 0 diferença; RJ no Rio 232.222,5 kg = ESTOQUE 2026; RJ em Itu 28.820,8 kg; 0 lote RJ com código; saldo = soma em 100 %) e **ponta a ponta dos 5 caminhos OK** (relatório `~/.local/state/estoqueack-e2e-20261117-0955.json`). Números em `docs/coordenacao/ESTADO_BANCO.md` §5e.
- **Script remoto numa conexão:** `ssh system-lab 'cat > /tmp/x.sh && bash /tmp/x.sh < /dev/null; rm -f /tmp/x.sh'` < script. Com `ssh … 'bash -s' < script`, o primeiro `docker compose exec -T` **come o resto do script** (stdin) e a sessão termina calada.
- `deploy/implantacao/conferir.sh` e `movimentos_desde.sh` corrigidos (antes falhavam com "POSTGRES_USER: unbound variable"); o ponta a ponta confere o R058 e o consumo misto com OP real que já tem histórico.
- Commit de arquivo que outra frente também está editando: montar a versão do índice a partir do último commit (`git hash-object -w` + `git update-index --cacheinfo`), nunca `git add` do arquivo inteiro (em 17/11 isso publicou trabalho não terminado do TÉCNICO e deixou o CI vermelho por um commit).

## 7.8 Situação em 2026-12-02 (COORDENAÇÃO, R13–R15)

- **No ar desde 19/11:** acesso do RJ por certificado de cliente além dos IPs (`deploy/nginx-host/`, `acesso_certificado.sh`; o IP de Barra Mansa é dinâmico); aviso de versão nova no navegador; perfil Financeiro (migração **0014**, a próxima é 0015); T27 Corrigir estoque e T28 Histórico de cortes do RJ (só Admin); COP com Excluir e Editar item; carga com DESCRIÇÃO #N/A do Estoque Geral trocada pela do Mega. Spec v3.26.
- **Carga atual:** reset de 01/12 com as planilhas de 30/11 (números em `docs/coordenacao/00_RETOMAR_COORDENACAO.md` §2).
- **Proteções novas no CI (R15):**
  - `backend`: `python ../scripts/exportar_openapi.py --conferir` (o `frontend/src/api/openapi.json` versionado tem de bater com a API).
  - `frontend`: `npm run tipos-api` + `git diff --exit-code src/api/esquema.d.ts`; toda gravação da tela é tipada com `Corpo<"X">` (`src/api/cliente.ts`), então corpo incompatível não compila.
  - `telas`: Playwright (`deploy/e2e/telas/`, Chrome do runner, sem baixar navegador) sobe a API com SQLite descartável (`backend/app/jobs/semear_e2e.py`, dados fictícios: OPs 9001xx–9003xx, contêineres TST…) e o Mega falso (`MEGA_FALSO=true`, recusado fora de `APP_ENV=e2e`: `config.conferir_mega_falso`, `fabrica.mega_falso`, `tests/test_mega_falso_e2e.py`), builda o frontend e percorre 12 caminhos com os perfis pela tela de login. Qualquer 422, 5xx, erro de JavaScript ou "Confira o campo…" reprova. O job `docker` (e portanto o deploy) depende dele.
  - Local: `cd deploy/e2e/telas; npm ci --ignore-scripts` (1ª vez) e `npx playwright test` (≈ 30 s).

## 8. Registro de incidentes

**2026-10-29, senha do backup publicada no GitHub.** O commit `ea2b71b (antigo 3422e54)` (13h04), feito pelo chat TÉCNICO com `git add -A`, incluiu `pass_bkp/pass.txt`, uma anotação local do Eduardo com a senha GPG dos backups, num repositório **público**.

- **Impacto:** a senha só abre os arquivos de backup, que ficam apenas no system-lab (pasta 700), sem cópia externa. Nenhum backup vazou, mas a senha deve ser considerada comprometida.
- **Contenção, feita em 2026-10-29 às 14h:** arquivo removido do repositório (`d7393ab (antigo f88e9d1)`); `.gitignore` bloqueando `pass_bkp/`, `*senha*.txt` e `*pass*.txt`; job **gitleaks** no CI com regra própria (`.gitleaks.toml`), testada e capaz de detectar esse arquivo.
- **2026-10-30, histórico limpo (aprovado pelo Eduardo):** `git filter-repo --invert-paths --path pass_bkp/` numa cópia em /tmp. Antes do envio, foi conferido que (1) a árvore final é idêntica, (2) nenhum commit contém a senha (busca pelo valor) e (3) o gitleaks no histórico não acha nada. O envio foi feito com `--force-with-lease`. Os 13 commits a partir do antigo `3422e54` ganharam códigos novos (as referências na coordenação foram atualizadas como "novo (antigo xxx)"). A pasta local foi realinhada com `reset --mixed`, sem tocar em arquivos, e o clone do system-lab com `reset --hard` (árvore idêntica, sem rebuild). Os objetos antigos foram removidos (`reflog expire` + `gc --prune=now`) nos dois lugares.
- **Ainda acessível:** o GitHub mantém os commits órfãos em cache. O link direto do commit antigo responde 200 até o **suporte do GitHub** limpar (ação do Eduardo, dono da conta: https://support.github.com → "Remove cached views of sensitive data", informando o repositório e os commits `3422e54` e `f88e9d1`).
- **Decisão do Eduardo (2026-10-30):** por enquanto, **não** rotacionar a senha do backup e manter o repositório público. A rotação é a correção definitiva e continua recomendada.
