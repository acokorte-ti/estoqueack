# Retomar a COORDENAÇÃO (conversa nova ou troca de conta)

Escrito pela COORDENAÇÃO em 2026-11-18 e atualizado em 2026-12-02. A conversa do Claude é resumida quando fica longa e uma conversa nova começa do zero: **tudo o que importa está neste repositório e nas pastas ao lado** (lista no §6). Regra: este arquivo e o `ESTADO_COORDENACAO.md` são atualizados ao fim de cada rodada. Dados reais não entram aqui: OPs, contêineres e números reais estão nos arquivos de `../carga/`.

## 1. Como começar uma conversa nova

1. Abrir no Claude Code a pasta `C:\Users\eduardo.macedo\Documents\projeto-controle_mp\estoqueack` (o `CLAUDE.md`, os subagentes de `.claude/agents/`, os comandos `/rodada` e `/estado` e o hook vêm do repositório). Abrindo a pasta de cima (`projeto-controle_mp`), os subagentes do projeto não aparecem como tipos de agente: use um agente geral mandando ler o `.claude/agents/<frente>.md`.
2. Memória do Claude: `C:\Users\eduardo.macedo\.claude\projects\<pasta aberta>\memory\MEMORY.md` (uma por pasta aberta). Se faltar, copiar de `..\historico_claude\memoria_claude\`.
3. Primeira mensagem sugerida: **"Leia docs/coordenacao/00_RETOMAR_COORDENACAO.md e rode /estado."** Uma conversa por assunto grande erra menos do que uma longa já resumida várias vezes.
4. Conferir o GitHub: `gh auth status` (conta `ejmacedo`, com escrita no `acokorte-ti/estoqueack`). O Git deste repositório usa o login do `gh`.
5. Conversas antigas, só para consulta: `..\historico_claude\`.

## 2. Onde estamos (2026-12-02)

- **Fase:** apresentação à diretoria feita em 01/12; próximo passo é a conversa com cada usuário (roteiro por pessoa no Claude Docs, `ESTADO_COORDENACAO.md` §5 item 5) → ajustes → aceite → go/no-go → implantação.
- **Homologação no ar** (https://estoque.acokorte.com.br), spec **v3.26**, migração mais recente **0014** (próxima: 0015). Visual: layout A "Bancada".
- **Carga:** reset de 01/12 com as planilhas de `../planilhas/2026-11-30/` e `../carga/correcoes_carga.json` (19 regras de leitura). Conferência: 0 lote negativo, saldo = soma dos movimentos, 0 código do Mega com diferença > 5 kg; Estoque Mega 401 lotes / 206.031,9 kg; RJ no Rio 167 / 220.396,0 kg; RJ em Itu 37 / 31.260,3 kg; 859 solicitações; 51 COPs. Backup antes `estoqueack_20261201_134547`; relatório `../carga/relatorios/carga_resultado_20261201_1647.xlsx`. A recarga apaga o que foi lançado em teste (inclui as correções da T27).
- **Modo de teste ligado na homologação** (`MODO_TESTE=true`): botão "Confirmar SA (teste)" e faixa "Ambiente de teste". **Desligar na implantação** (`docs/tecnico/06_implantacao.md` §2.3).
- **Usuários reais:** nenhum criado ainda; perfil da Amanda em aberto (P36(b)).

### Go/no-go

| Nº | Critério | Situação |
|---|---|---|
| 1 | Carga conferida | ✅ |
| 2 | Ponta a ponta | ✅ 5 caminhos pela API em 17/11 (repetir antes do aceite); testes pelas telas no CI em andamento (R15) |
| 3 | Concorrência no PostgreSQL | ✅ |
| 4 | Backup + restauração com cópia externa | ⏳ local ✅; **cópia externa: falta o Eduardo criar bucket + 2 PARs na OCI** |
| 5 | Aceite dos usuários | ⏳ falta criar os usuários e fazer as conversas/aceite |
| 6 | Estorno/ajuste | ✅ |

## 3. O que entrou desde a auditoria de 06/11 (resumo)

Detalhes em `DECISOES.md` (mais recente em cima) e na spec.

- Auditoria corrigida: RETO do RJ em Itu em sub-lotes por origem, leitor de redondo (Ø/RED), solicitação parcial travada, T15 mínima, aba RETO por origem.
- **Paridade RJ × Itu por liga + bitola exatas** (sem código do Mega no material do RJ); MOD é liga distinta (o Pedir corte sugere a variação MOD com selo, só aviso); 1.2344 = H13 e 1.2379 = D2; comprimento e múltiplo diferenciam; 3 exceções de "paridade manual".
- 8 % de tolerância para material do RJ, 5 % para o resto; consumo misto RJ + Itu; peça inteira do RJ com **pendência de peso real** (bloqueia o "Enviar ao RJ" depois de **14 dias**); SA **não** é corrigido no Mega; quem cadastra o SA é a **Amanda** (o Fabiano pede).
- **Regra do RETO** pela espessura × largura da sobra (E ≤ 50 e L < 200, ou E > 50 e L < 250), com "Conferi a regra"; redondo nunca sai da bitola.
- "Pedir corte" é a **única porta de entrada** (lote de Itu continua na mesma tela para o corte em Itu); vários lotes na mesma OP com balanceamento de peças.
- **SA só fecha com código conferido no Mega + R$/kg do precificador** (perfil Financeiro, Bruna); NF do COP só depois disso (`PRECIFICADOR_PENDENTE`); NF só fiscal do corte em Itu de material RJ é do Marcelo.
- Anexos (NF de recebimento) e entrada por NF enriquecida; acesso do RJ por certificado de cliente (IP dinâmico); aviso de versão nova no navegador.
- Telas de Admin: T27 Corrigir estoque, T28 Histórico de cortes do RJ; COP com Excluir e Editar item; impressão da T09 completa ou por OP.
- Revisão de código de 18/11: lote travado antes de validar em toda gravação que mexe em saldo ou reserva (`movimentos.travar_lotes`), disponível nunca negativo, painel sem N+1.
- 01/12: corte em Itu sem sobra fora da bitola não gravava (tela mandava `conferi_regra_reto: null`, 422); corrigido em `022cd38`, com campos obrigatórios destacados. Motivou a R15 (tipos gerados do OpenAPI + testes pelas telas no CI).

## 4. O que está pela metade / próximos passos (nesta ordem)

1. **R15 (02/12):** terminar e publicar as proteções contra regressão (tipos da tela gerados do OpenAPI; testes pelas telas com Playwright em `deploy/e2e/telas/` como job do CI).
2. **Conversas com os usuários** pelo roteiro por pessoa; respostas → `DECISOES.md` + spec (FUNCIONAL) → ajustes (TÉCNICO/FRONTEND). Pontos abertos já conhecidos: perfil e aviso de SA para a Amanda; quem faz a baixa da OP no Mega com o código do SA; quem lança a NF de compra de Itu; precificador (por item ou contêiner); roteiro de aceite desatualizado (sem Amanda e Bruna, peso real em 7 dias).
3. **Falta do R074/R075 (1):** parte de Itu na soma do consumo misto e marca "OP dividida" na T08/T09/impressão [P40(b)].
4. **Fechamento mensal do material do RJ para a Inês:** modelo na spec (T19 item 10); **só programar depois que a Inês validar.**
5. **Pendências dos usuários:** arquivo único `../carga/PENDENCIAS_USUARIOS_2026-11-30.txt`. Quando as respostas chegarem: registrar em `DECISOES.md`, atualizar a spec e ajustar; se mudar a carga, recarregar (avisar o Eduardo antes: apaga os testes).
6. **Pedidos menores abertos** (R066, R068, R069, R071/R073) e limpeza do `PEDIDOS.md` (pedidos antigos já atendidos ainda "ABERTO").
7. **Melhoria do deploy** (pergunta aberta): publicar o último commit já verde quando a ponta da `main` ainda está com CI rodando.
8. **Antes do aceite:** repetir o ponta a ponta pela API (`deploy/e2e/rodar_e2e.sh`) e fazer a recarga final com as planilhas mais novas.
9. **Com o Eduardo:** backup externo na OCI; criar os usuários reais; aceite; go/no-go.
10. **Depois da implantação (F1.1):** PDFs de romaneio/ficha, relatórios completos (T19), T16 completa, T22, T26.

## 5. Como a COORDENAÇÃO trabalha (combinado com o Eduardo)

- **Comunicação:** o Eduardo quer só o que é pendência ou problema; nada de relatório do que foi feito (CI, commit, deploy) nem texto durante o trabalho.
- **Perguntas aos usuários: sempre num arquivo único** `../carga/PENDENCIAS_USUARIOS_<data>.txt`, numerado, cada item com evidência, proposta padrão e "Resposta: ____"; texto simples; a versão anterior vai para `../carga/perguntas_antigas/`. O Fabiano se irrita com pergunta repetida: tom curto.
- **Enquanto não há resposta, seguir a proposta padrão** e deixar fácil de mudar (parâmetro ou arquivo de correções).
- **Commits da coordenação só com pathspec:** `git commit -m "..." -- <arquivos>`. O índice do Git é compartilhado com os subagentes.
- **Pronto = evidência:** commit na `main`, CI verde (`gh run list`), deploy conferido pelo site (`curl --resolve ... /api/saude` e o bundle `index-*.js`), números reais quando for carga.
- **Deploy:** cron no system-lab a cada 5 min, só CI 100 % verde, backup antes, rollback se falhar.
- **SSH:** uma conexão por tarefa, com script (Snort bloqueia várias). Se recusar, parar e avisar.
- **Recarga** apaga os dados de teste e as correções da T27; usuários, ligas e parâmetros ficam. Avisar o Eduardo antes.
- O `.claude/settings.json` local tem mudanças do Eduardo que **não** são commitadas.

## 6. Onde está cada coisa fora do repositório

| O quê | Onde (`C:\Users\eduardo.macedo\Documents\projeto-controle_mp\`) |
|---|---|
| Pendências dos usuários (arquivo único atual) | `carga\PENDENCIAS_USUARIOS_2026-11-30.txt` |
| Roteiro das conversas com os usuários | Claude Docs "Roteiro por pessoa: EstoqueACK" (https://claude.ai/artifact/3vPBpNygdZFEhm1xAc45jc) |
| Correções da carga (respostas do Fabiano aplicadas) | `carga\correcoes_carga.json` (vai junto em toda recarga) |
| Relatórios da carga, paridade e leitura | `carga\relatorios\` (carga atual: `carga_resultado_20261201_1647.xlsx`) |
| Respostas dos usuários recebidas | `carga\respostas.docx`, `carga\observacoes_fluxo_2026-11-17.docx`, `carga\perguntas_antigas\` |
| Planilhas mais novas | `planilhas\2026-11-30\` |
| Auditoria de 06/11 | `auditoria\` |
| Conversas antigas e memória do Claude | `historico_claude\` |
| Segredos (nunca ler/abrir) | `segredos\`, `.mega_ro`, `.github_token`, `pass_bkp\`, `.env` |
