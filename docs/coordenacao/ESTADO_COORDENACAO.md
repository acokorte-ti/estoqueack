# Estado — COORDENAÇÃO (arquiteto-chefe)

Chat COORDENAÇÃO (Claude Code). Atualizado 2026-12-02. **Para retomar (conversa nova ou troca de conta): ler `00_RETOMAR_COORDENACAO.md`.** Regra desde 02/12: este arquivo e o `00_RETOMAR_COORDENACAO.md` são atualizados ao fim de cada rodada, e toda decisão do Eduardo vai para `DECISOES.md` no mesmo dia (a conversa do Claude é resumida quando fica longa; o que não está escrito aqui se perde).

> **Sem prazo fixo (decisão do Eduardo, 2026-11-04).** Não existe data alvo nem marcos com data. O que vale é a **ordem** abaixo; a implantação acontece quando os critérios de go/no-go (§4) estiverem atendidos e o Eduardo liberar. Documentos que citam 13/11 (ex.: roteiro de implantação) leem "dia da implantação".

## 1. Ordem até a implantação

| # | Etapa | Dono | Situação |
|---|---|---|---|
| 1 | Carga T25 na homologação, re-executável, com conferência | TÉCNICO | ✅ feito |
| 2 | Telas do fluxo (T07–T14) | FRONTEND | ✅ feito |
| 3 | Parte B (PostgreSQL, concorrência, trigger) | BANCO E TESTES | ✅ feito |
| 4 | Telas de apoio T04, T05, T06, T17, T18, T23 + impressão T09 | FRONTEND | ✅ feito |
| 5 | Painel T03, T16 mínima, exportações, avisos do sino | TÉCNICO + FRONTEND | ✅ feito |
| 6 | Roteiro de implantação + backup fora do servidor | BANCO E TESTES | roteiro ✅; **backup externo: scripts prontos, falta o Eduardo criar bucket + 2 PARs na OCI** (`docs/tecnico/05_backup_externo.md` §2) |
| 7 | Corrigir achados da carga vistos nas telas (R036) | TÉCNICO | ✅ feito |
| 8 | Revisão da prévia da carga com o Fabiano (R032, bloco 1) | Eduardo + FUNCIONAL | ✅ feito (spec v3.3 §10.7) |
| 9 | Spec atualizada com as decisões de 04/11 + R037 + R024 (perda até 6 %) | FUNCIONAL | ✅ feito (v3.3) |
| 9b | Correção da auditoria de 06/11 | todas | ✅ feito (até `d339372`) |
| 10 | Regras novas (spec v3.5–v3.13): paridade liga × bitola, 8 % RJ, consumo misto, peso real com bloqueio, regra do RETO, menu renomeado | TÉCNICO + FRONTEND | ✅ no ar (até `b0cf389`) |
| 10b | Paridade conferida pelo Fabiano e respostas de 17–19/11 aplicadas | Eduardo + Fabiano | ✅ (spec v3.18–v3.20) |
| 11 | Recargas conferidas (17/11, 19/11, 23/11, 25/11, 30/11 duas vezes, 01/12, 08/12) | TÉCNICO + BANCO E TESTES | ✅ a última em 08/12 (planilhas de 08/12; 3 diferenças das planilhas nos itens 7 a 9 do arquivo de pendências): 0 negativo, saldo = movimentos, 0 código Mega com diferença > 5 kg |
| 12 | Teste manual do Eduardo e ajustes pedidos por ele → conversa com cada usuário → aceite | Eduardo + todas | ⏳ apresentação à diretoria em 01/12; próximo: conversa com cada usuário pelo roteiro por pessoa (§5 item 5); falta a marca "OP dividida" e a parte de Itu na soma do consumo misto (R074(1)/R075(1)) e o fechamento mensal (espera a Inês) |
| 12b | Proteções contra regressão: testes pelas telas (navegador) no CI e tipos da tela gerados do OpenAPI | BANCO E TESTES + FRONTEND + TÉCNICO | ⏳ em andamento (02/12, R15) |
| 13 | Go/no-go → implantação pelo roteiro | Eduardo + COORDENAÇÃO | depois do 12 |

## 2. Escopo da F1 (validado 2026-11-04)

Entra: T03–T14, T15 mínima e aba RETO por origem (v3.4, 06/11), T16 mínima, T17, T18, T23, T25, T27 (Corrigir estoque, só Admin), T28 (Histórico de cortes do RJ, só Admin), impressão da Fila RJ, exportações Excel, perfis (inclui Financeiro), sync. Fica para F1.1: PDFs de romaneio/ficha, T15 completa, T16 completa, T19, T26, exportação Renato com marca, T22 equivalência. Paralelo com as planilhas depois da implantação: **planilha só conferência**, sistema é a fonte da verdade.

## 3. Riscos acompanhados

| # | Risco | Mitigação |
|---|---|---|
| K2 | RETO e RJ em Itu legados entram sem origem → rastreio por bitola só para material novo | Inventário físico + "Atribuir origem" / T27; **dono ainda não definido** |
| K3 | Divergência sistema × Mega ("Fazer no Mega" esquecido) | T16 mínima ✅; sync 6h/13h |
| K5 | Digitação dupla no paralelo | Planilha só conferência ✅ |
| K6 | Segredos no repo | Hook bloqueia `git add -A` e leitura de segredos ✅; gitleaks no CI ✅ |
| K7 | Perda de corte | ✅ decidido: até 6 % do material usado |
| K8 | Custo/lentidão dos chats | Regras de leitura enxuta; conversa nova por assunto grande |
| K9 | Tela manda à API um corpo que ela recusa e nenhum teste vê (01/12: `conferi_regra_reto: null` travou todo corte em Itu sem sobra fora da bitola por duas semanas) | Corrigido em `022cd38`; R15: tipos da tela gerados do OpenAPI (build falha) + testes pelas telas no CI (deploy não sai) |
| K10 | Claude perde contexto entre conversas (conversa longa é resumida) | Este arquivo + `00_RETOMAR_*` atualizados a cada rodada; decisões em `DECISOES.md` no mesmo dia; resposta sobre regra cita arquivo e linha |

## 4. Go/no-go

1. Carga conferida pelo Fabiano: ✅ números (Estoque Mega = Mega ± 5 kg; RJ = ESTOQUE 2026); paridade conferida.
2. Os 5 caminhos ponta a ponta OK sobre a carga final ✅ (2026-11-17; repetir antes do aceite) e testes pelas telas verdes no CI (R15).
3. Concorrência OK no PostgreSQL ✅.
4. Backup + restauração ✅ local; **cópia externa pendente** (bucket + PARs na OCI, Eduardo).
5. Os usuários fizeram o aceite (Fabiano, Matheus, Marcelo, Amanda, Bruna; Renato na consulta).
6. Estorno/ajuste (T18) funcionando ✅.

1, 2 ou 6 falhando → não implanta.

## 5. Pendências do Eduardo

1. Arquivo único `../carga/PENDENCIAS_USUARIOS_2026-11-30.txt` (6 itens: OPs 100891 e 101310, campos da NF, Inês, backup externo, usuária da Bruna).
2. Usuários reais: criados, com os perfis conferidos em 2026-12-08 (Amanda Cadastro de SA, Bruna Financeiro, Fabiano Estoque Itu, Matheus Administrador, Marcelo Operação RJ). Falta criar o do Renato (Análise).
3. Backup externo: bucket + 2 PARs na OCI (`docs/tecnico/05_backup_externo.md` §2, ≈ 15 min).
4. Dono do inventário de RETO / RJ em Itu.
5. Conversa com cada usuário pelo roteiro "Roteiro por pessoa: EstoqueACK" (Claude Docs, https://claude.ai/artifact/3vPBpNygdZFEhm1xAc45jc): etapas de cada um e lista do que confirmar; as respostas viram DECISOES + spec.

## 6. Rodadas

- **R15 (02/12):** proteções contra regressão pedidas pelo Eduardo depois do defeito do corte em Itu: tipos da tela gerados do OpenAPI (`scripts/exportar_openapi.py`, `frontend/src/api/esquema.d.ts`), testes pelas telas com Playwright (`deploy/e2e/telas/`) como job do CI, e estes arquivos de estado atualizados.
- **R14 (30/11–01/12):** carga: DESCRIÇÃO #N/A do Estoque Geral usa a descrição do Mega (`3c7e9cf`); correção de leitura da linha 866 do Controle de Corte (OP 101310 no lote escolhido pelo Fabiano); recargas de 30/11 e reset de 01/12 para a apresentação à diretoria; corte em Itu com `conferi_regra_reto` null aceito e campos obrigatórios destacados na tela (`022cd38`); roteiro por pessoa para as conversas com os usuários.
- **R13 (23–27/11):** IP novo de Barra Mansa e acesso por certificado de cliente (IP dinâmico do RJ); aviso de versão nova no navegador; perfil Financeiro (Bruna, migração 0014, spec v3.21); T27 Corrigir estoque (v3.22); Excluir COP e Editar item do COP (v3.23–v3.24); impressão da lista completa ou por OP na T09 (v3.25); T28 Histórico de cortes do RJ (v3.26).
- **R12 (19/11):** anexos e entrada enriquecida (R074(2)(3), R075(2)(3), R076(1)(2)) feitos pela COORDENAÇÃO (backend) + fork (frontend), com as propostas P41/P42: migração 0012, contrato §16.4, arquivo no banco (entra no backup). SA só fecha com o precificador (v3.19); variação MOD no Pedir corte (v3.20).
- **R11 (19/11):** layout A "Bancada" escolhido pelo Eduardo entre 3 protótipos (`../layouts/`) e aplicado pela COORDENAÇÃO direto no frontend. Spec v3.17 §4, `docs/ux/02_tema_visual.md`. Sem mudança de regra nem de API.
- **R10 (18/11):** revisão de código completa (4 revisores + análise estática, achados conferidos). Detalhe em `00_RETOMAR_COORDENACAO.md` §3.
- **R9 (18/11):** ajustes do teste manual de 18/11: spec v3.16, contrato §4/§7, trava da NF por SA confirmado + R$/kg (`PRECIFICADOR_PENDENTE`), T14 por COP.
- **R8 (17–18/11):** ajustes do teste manual (DECISOES 2026-11-17), spec v3.14–v3.15, unificação de "Pedir corte", vários lotes na OP.
- **R7 (17/11):** respostas dos usuários de 17/11; spec v3.11–v3.13; menu renomeado; bloqueio do peso real; regra do RETO; recarga do zero conferida; ponta a ponta 5/5; "Confirmar SA (teste)" (só fora de produção; desligar na implantação, `06_implantacao.md` §2.3).
- **R1–R6 (03–12/11):** T25, T11–T13, Parte B, painel, T16 mínima, exportações, avisos, telas de apoio, roteiro de implantação, backup, auditoria de 06/11 e respostas P19–P31. Migração para o Claude Code em 05/11 (commit 75c085e).
