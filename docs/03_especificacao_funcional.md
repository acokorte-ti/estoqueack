# EstoqueACK — Especificação Funcional Completa

Versão 3.40, 30/12/2026. Na 3.40, o lote com faixa de comprimento na descrição (ex.: "9,5x300x2000-6000") vale pelo maior comprimento na busca do Pedir corte (T07), com aviso para conferir a barra. Na 3.39, o NCM e o IPI do SA vêm do Mega assim que o código é gravado (T14), para a listagem para faturamento não sair sem NCM. A 3.38 fecha casos raros da atualização diária (§10.10): baixa digitada dias depois da contagem, célula dividida com peso próprio em cada parte, peso com sinal de menos, OP com duas linhas cortadas, pedido refeito, reativado ou apagado no Controle de Corte e SA a mais que o corte. A 3.37 completa as regras da atualização diária (§10.10): corte só entra com o peso e a liberação no COP, OP ou baixa corrigida na planilha depois de lançada não entra de novo, e a lista passa a mostrar o que mudou ou saiu da planilha. A 3.36 aperta as regras da atualização diária (§10.10) depois da revisão feita antes da primeira gravação: contêiner já cadastrado nunca entra de novo, e a baixa que pode já estar no sistema de outra forma espera a conferência. A 3.35 registra o pedido do Eduardo de 28/12 (DECISOES 2026-12-28): **atualização diária pelas 4 planilhas, que só acrescenta o que falta** no sistema (§10.10). A 3.34 registra o pedido do Eduardo de 22/12 (DECISOES 2026-12-22): no Pedir corte (T07), **cada lote só recebe as peças que o material dele comporta**; o que falta da OP é pedido em outro lote, e o Corte e a Revisão mostram a **OP e a medida acabada**. A 3.33 registra o pedido do Eduardo de 16/12 (DECISOES 2026-12-16): no Cadastro de SA (T14), a aba **Confirmados** ganha **filtro por data** (de/até) e o **"Exportar para Excel"** dela baixa a **listagem para faturamento** de todas as OPs do filtro num arquivo só. A 3.32 registra os pedidos de 15/12 repassados pelo Eduardo (DECISOES 2026-12-15): em "Cortes a fazer no RJ" (T09), **"Imprimir selecionadas"** para imprimir só as OPs marcadas e o **saldo em estoque do lote** na folha impressa; no Cadastro de SA (T14), o **contêiner do SA** vem do lote ou do lote de origem e, no lote da carga sem origem, é preenchido quando o Estoque Itu usa "Atribuir origem" (T05), pedido da Bruna. A 3.31 registra o pedido do Eduardo de 15/12 (DECISOES 2026-12-15): **primeira parte da T19 Relatórios** para o controle de matéria-prima, com sete abas (visão geral, estoque, movimentações, mais consumidos, perdas e real × previsto, lotes parados, exceções), filtros de período, estoque, liga e contêiner e "Exportar para Excel" em todas; o fechamento mensal do RJ continua esperando a Inês (P43). A 3.30 registra o pedido da Bruna de 10/12, repassado pelo Eduardo (DECISOES 2026-12-10): no Cadastro de SA (T14), gravar o PREÇO/KG **deixa de baixar a listagem para faturamento**; ela é baixada pelo botão **"Baixar listagem para faturamento"** no topo de cada COP, quando a Bruna terminar os preços. A 3.29 registra o pedido do Eduardo de 10/12 (DECISOES 2026-12-10): no Cadastro de SA (T14), **"Buscar no Mega"** junto do campo "Código do SA", que lista os SAs já cadastrados no Mega para a peça (pelo código do item na descrição do SA) ou por qualquer texto, para achar o código quando a OP não traz o SA na estrutura e a peça não tem SA no histórico. A 3.28 registra o pedido do Eduardo de 08/12 (DECISOES 2026-12-08): em "Cortes a fazer no RJ" (T09), caixa **"Em processo"** em cada cartão, para o RJ marcar (e desmarcar) o que já passou para a produção; o que falta passar fica em negrito. A 3.27 registra o pedido do Eduardo de 07/12 (DECISOES 2026-12-07): **perfil novo Cadastro de SA** (a Amanda). Só a Amanda e o Admin gravam o **código do SA**; com ele gravado, o **PREÇO/KG** libera para a Bruna, que recebe o aviso no sino. Só a Bruna e o Admin gravam o PREÇO/KG (§1.2, §4.1, T03, T14, §6; responde a P36(b)). A 3.26 registra o pedido do Eduardo de 27/11 (DECISOES 2026-11-27): tela nova **T28 Histórico de cortes do RJ** (só Admin), com todos os cortes registrados no RJ, os do sistema e os que vieram do Controle de Corte na carga, e o histórico de cada um (movimentos e correções no COP) (§4, §4.1, T28). A 3.25 registra o pedido do Eduardo de 25/11 (DECISOES 2026-11-25): em "Cortes a fazer no RJ" (T09), **"Imprimir lista completa"** acima dos cartões e **"Imprimir OP"** em cada cartão, para imprimir a lista inteira ou só uma OP. A 3.24 registra o pedido do Eduardo de 25/11 (DECISOES 2026-11-25): **"Editar"** ao lado de "Remover" no item do COP aberto (T11), para corrigir a OP, as peças e o peso real do corte; o peso ajusta o saldo do lote pela diferença. A 3.23 registra o pedido do Eduardo de 25/11 (DECISOES 2026-11-25): **"Excluir COP"** (T11), por quem abriu o COP ou pelo Admin, enquanto o COP não foi enviado e nenhum SA dele está confirmado; os cortes voltam para "cortes prontos". A 3.22 registra o pedido do Eduardo de 25/11 (DECISOES 2026-11-25): tela nova **T27 Corrigir estoque** (só Admin) com todos os lotes que não são do Estoque Mega, para a conferência física: tudo editável no próprio sistema (contêiner, liga, medidas, descrição, local, saldo, R$/kg), sem justificativa obrigatória, com aviso fixo de que liga e bitola são a chave da busca do Pedir corte; enquanto a carga das planilhas continuar, **a recarga apaga as correções** (§4, §4.1, T27). A 3.21 registra o pedido do Eduardo de 23/11 (pendências item 2; DECISOES 2026-11-23): **perfil novo Financeiro** (a Bruna), que grava **só o R$/kg do precificador** no Cadastro de SA (T14) e consulta o resto; no Painel vê os SAs que esperam o R$/kg e recebe aviso quando o COP fecha ou quando o corte em Itu de material RJ cria SA (§1.2, §4.1, T03, §6). A 3.20 registra o pedido do Eduardo de 19/11 sobre o **Pedir corte** (T07 passo 2; DECISOES 2026-11-19): a sugestão de lotes **traz também a variação MOD** da liga (A8 ↔ A8 MOD, CR8 ↔ CR8 MOD), cada uma na sua linha e com o selo "variação MOD"; escolher o lote da variação só avisa (`LIGA_VARIACAO_MOD`; as duas regras confirmadas pelo Eduardo em 19/11). A identidade do material (§1.4: MOD é liga distinta) não muda. A 3.19 registra o pedido do Eduardo de 19/11 sobre o **Cadastro de SA** (T14; DECISOES 2026-11-19): **o SA só fecha (Confirmado) com o código conferido no Mega e o R$/kg do precificador**; achado no Mega sem o precificador, a linha fica em "Falta o precificador" e fecha quando o R$/kg for gravado; e a **tela muda**: um cartão por OP com os campos "Código do SA" e "R$/kg do precificador" (obrigatório) **à mostra**, em vez de botões escondidos na tabela. A 3.18 registra as respostas do Eduardo às pendências de 18/11 (DECISOES 2026-11-19): prazo do peso real **14 dias** (era 7); **redondo nunca sai da bitola** (a sobra fica no lote); **lote consumido por inteiro só avisa** (deixa de pedir "estou ciente"); a **NF do corte em Itu (B2) é informada pelo Marcelo**; **anexo é a NF de recebimento** (o precificador não é anexo: é a Bruna, no SA, antes da NF), o R$/kg da entrada é o valor unitário; carga: lista de medidas vale a maior, OP 100062 no contêiner da ESTOQUE 2026. A 3.17 registra a escolha do Eduardo do **layout A "Bancada"** (DECISOES 2026-11-19): **menu reestruturado pelo caminho do material** (Hoje → Corte → Envio RJ → Itu → Estoque → Ferramentas), com nome curto no menu, **contador de pendências em cada item** e "Esconder menu" deixando a coluna de ícones (§4); regras, matriz de acesso e API não mudam. A 3.16 registra os pedidos do Eduardo do teste manual de 2026-11-18 (DECISOES 2026-11-18): **T14 vista e filtrada por COP** (não por OP); **R$/kg do precificador obrigatório** antes da NF do COP (deixa de ser opcional, muda a [P16]); **NF do COP só libera** quando todos os itens têm o SA confirmado e o R$/kg preenchido (`PRECIFICADOR_PENDENTE`); **precificador visível na T11** junto do SA confirmado; área das telas usando a largura toda e **menu lateral que se esconde** (§4). A 3.15 registra os pedidos do Eduardo do teste manual de 2026-11-17 (DECISOES 2026-11-17, registrados pela COORDENAÇÃO): **uso parcial de mais de um lote na mesma OP** (duas bitolas, Itu, RJ ou misto), a partir do que já existe (uma solicitação = OP + lote), com o **balanceamento das peças** (soma = quantidade da OP; acima bloqueia, abaixo avisa), o **lote menor consumido por inteiro** ("estou ciente", limite [proposta, P39]) e a **bitola estritamente maior que a peça** (com o comprimento e o RETO das propostas da COORDENAÇÃO, R072) (T07, §9); **entrada por NF enriquecida** (série, datas, emitente, chave, packing list, DI, NCM, pesos líquido e bruto, R$/kg do precificador, observações) e **documentos anexos** (NF, packing list, precificador do contêiner; PDF/imagem até 10 MB; sem trava por perfil; entram no backup), exibidos no detalhe do lote (T04, T05, T06, T15, T23, §9, §11); o **modelo de fechamento mensal do material do RJ** para a Inês validar (T19, §4.2); e o que o FRONTEND já fez: **lista de corte do RJ impressa mais limpa, com peso estimado** (T09) e **código do SA de cada item no recebimento** (T12, o que responde a P36(a): a Amanda informa o código); novas perguntas **P39** a **P43**. A 3.14 registra duas decisões do Eduardo de 2026-11-17 (DECISOES 2026-11-17, registradas pela COORDENAÇÃO): **"Pedir corte de material" (T07) é a única porta de entrada**: com lote do RJ cria o pedido para o RJ, como antes; com lote de Itu a mesma tela continua direto para o **lançamento do corte em Itu** (o conteúdo da T13), e a T13 **sai do menu** e só abre pelos atalhos do Painel (peça inteira aguardando peso real) e do detalhe do lote RJ em Itu (§2, §2.2, §2.2b, §2.3, §4, §4.1, §4.2, T03, T05, T07, T13, §9; regras e dados não mudam); e os **ajustes do teste manual**: filtro de liga por **"contém"** (T04, aba RETO por origem, T08, T19; a paridade do §1.4 não muda), **"Instrução de processo" com várias opções** (T07, T09), **justificativa sem mínimo de caracteres**, só não pode ficar vazia (§9, T15), **"Cortes a fazer no RJ" com pesquisa e cartões que expandem** (T09) e **emitente da NF de transferência só Fio Certo** (§2.1, T11, T14; o histórico da carga continua como veio); nova pergunta **P38** (detalhes que são proposta minha). A 3.13 registra as **observações do Eduardo ao fluxo** (2026-11-17): o **SA é cadastrado no Mega pela Amanda**, o Fabiano só pede (§2, T14; quem informa o código no sistema: [proposta, P36]); o **peso real da peça inteira do RJ é o peso da peça cortada** e o resto da quantidade que veio do RJ é o estoque em Itu (§2.2, T13); **regra do RETO** para sobra de placa/blooming por espessura × largura, com confirmação do operador e parâmetros na T23 (T13, T10, §9; detalhes: [proposta, P35]); e o que a **carga de 17/11** mostrou (R062): a correção de contêiner do Controle de Corte vale para toda linha na condição (41 linhas; 1 com material diferente: [proposta, P37(b)]; as 10 discordantes ganham a evidência na P34(d)), a troca de liga confirmada vale também nas linhas do Controle de Corte e do SA do mesmo contêiner e material (efeito na paridade), e a única linha que só existe na Planilha1 **tem** cadastro de SA ([proposta, P37(a)]) (§10.3, §10.9); novas perguntas **P35**, **P36** e **P37**. A 3.12 troca os **nomes do menu** pelos aprovados pelo Eduardo em 2026-11-17 (§4, matriz §4.1, títulos das telas e fluxos do §2), mantendo o código de cada tela (T07 etc.). A 3.11 registra as respostas de 2026-11-17 (Eduardo, PENDENCIAS 1–5; Fabiano e Marcelo, PENDENCIAS 6–19): na peça inteira do RJ o **SA não é corrigido no Mega** (o código de SA é sempre o mesmo e o SA fica com o previsto; saem a situação "Corrigir no Mega", a instrução de correção e o "Corrigido no Mega"); fica só a **pendência do Fabiano "Informar o peso real"**, que ajusta o peso baixado do estoque, e pendência com **mais de 7 dias bloqueia novas solicitações** (§2.2, T03, T07, T13, T14, §6, §9, T23; detalhes de quem e como: [proposta, P33]); **faixa de medida da seção = maior valor**, com a faixa anotada no lote (§1.4 item 7, fecha o R057 item 1); **correções antes da recarga** (novo §10.9: contêiner do Controle de Corte pelo da ESTOQUE 2026/SA, corte dividido, peso inicial = entrada do packing list, "não usar para guilhotinas" no item, OPs inexistentes como consumo sem OP, Planilha1 fora); **arquivo de correções** com o tipo novo **"paridade manual"** e as 3 exceções conferidas pelo Fabiano; A8 MOD vale como na ESTOQUE 2026; ligas pelo HISTORICO; "45 C" = 1.2767, "1271 STEEL" = 1.2721 (§1.4, §10.9); P32 respondida, novas perguntas **P33** e **P34**. A 3.10 registra as respostas do Eduardo à **P30** e à **P31** (2026-11-12): na peça inteira vinda do RJ, depois do corte em Itu fica uma **pendência do Fabiano para informar o peso real**; o estoque usa o peso real e o **SA é corrigido** para esse peso ("Fazer no Mega" de correção, conferido na sincronização); o **previsto fica só na NF**, sem NF complementar; sai a proposta de "SA complementar" (§2.2, T03, T13, T14); sobra RJ em Itu **sem OP: nada na F1** (sai o botão "Transferir para o Estoque Mega", §2.2b); comprimento vindo só do HISTORICO **só conta se a linha de Itu também tem comprimento**, e vários comprimentos no HISTORICO são ignorados (§1.4, §10.1); nova pergunta **P32** (pendência não resolvida e conferência do SA corrigido). A 3.9 registra as respostas do Eduardo à **P27** e à **P29** (2026-11-11): na peça inteira vinda do RJ, o **peso pesado em Itu substitui o previsto** (também acima de 8 %, com justificativa) e o lote RJ em Itu fica com o que sobra de fato (muda a P26(2b); §2.2, T13, T14); os kg a mais vão ao Mega por **SA complementar** [proposta, P30(1)]; sobra/RETO RJ em Itu cortado para outra OP ou novo corte para a mesma OP gera SA normal (B2, com os dados do Fabiano); transferência fiscal de sobra RJ em Itu **antes de existir OP** [proposta, P30(2)]; comprimento do HISTORICO vale quando a ESTOQUE 2026 não traz, e faixa igual = mesma linha (P29): **CH95XE = 95199**, mesma linha (§1.4, §10.8); exemplo de OP real do §2.2 trocado por fictício; nova pergunta **P30**. A 3.8 registra as respostas do Eduardo à **P28** (2026-11-11), que fecham a identidade do material no §1.4: ligas **MOD são diferentes** (A8 MOD ≠ A8, CR8MOD ≠ CR8), mas **1.2344 = H13 e 1.2379 = D2** contam como a mesma liga e ficam na mesma linha (P18 atualizada); **comprimento informado e múltiplo diferenciam o material** (D2 Ø90 ≠ D2 Ø90X2425); escrita da medida normalizada; recarga do zero com o relatório de paridade conferido antes (T04, T07, §10.1, §10.2, §10.7, §10.8, §11, §12); o D2 Ø90 do CH95XE, sem comprimento na ESTOQUE 2026, **não** fica na linha do 95199 RED 90X2425; nova pergunta **P29** (comprimento que só aparece no HISTORICO e faixa de comprimento). A 3.7 registra a mudança de regra do Eduardo e do Fabiano (B04, 2026-11-11): a paridade RJ × Itu passa a ser por **liga + bitola exatamente iguais** (novo §1.4); o material do RJ (no Rio e em Itu) **não recebe código do Mega na carga** e só ganha código pelo cadastro de SA; Itu e RJ ficam na **mesma linha liga × bitola** na T04 e na sugestão da T07; os 7 pares do B04 não se juntam; a P19, a ligação material RJ → código Mega (§10.2, §10.7 itens 1, 5 e 6) e o "CH95XE = 95199" (§10.8) ficam **substituídos**; T13, T14, T15, T16, §2.2b, §10.1, §11 e T22 dizem o que muda; propostas da **P28** (ligas equivalentes, comprimento, escrita da medida, recarga do zero com relatório de paridade) marcadas "[proposta, P28]"; exemplo de OP real do §2.2 trocado por fictício. A 3.6 registra as respostas do Eduardo à P26 (2026-11-11): consumo misto Itu + RJ na mesma OP pela **opção A, na F1** (T07); peça inteira do RJ **sem SA complementar** do excesso, SA e NF ficam com o peso previsto (§2.2, T13); justificativa de sobremetal acima de 20 % mantida na peça inteira; redondo inteiro do RJ com a mesma lógica (Ø da barra, comprimento + 5 mm, até 8 %); aviso `BARRA_MAIS_LEVE_QUE_PECA` confirmado, só aviso (P26(2a)); nova pergunta P27 (se a regra vale também para o B2). A 3.5 registra as respostas do Eduardo, do Matheus e do Fabiano à auditoria (arquivo `carga/respostas.docx`): P19 a P25 confirmadas (o §9.1 deixa de ser "a confirmar"; CR8MOD é liga distinta); **P22(a) reescrita** (peso previsto do material que vem inteiro do RJ, oscilação de até 8 %, §2.2, T13, §9); P22(b) (um código de SA por item, vale o mais recente); a sugestão de lote da T07 passa a ser **liga × bitola em kg, mostrando Itu e RJ lado a lado** (consumo nos dois na mesma OP, P26 em aberto); carga: redondo exige RED ou Ø, D6 97X2660 e 101X2260 são chapas, D2 36X510 do DC53 RETO foi corrigido na planilha, RETO do RJ em Itu não se liga a lote de origem por candidato único (§10.7, §10.8). A 3.4 registra a correção da auditoria de 06/11: T15 mínima e consulta "RETO por origem" entram na F1 (§4.2, T04, T15), a carga passa a quebrar o RETO do RJ em Itu por bitola de origem e a ler redondo com comprimento como redondo (§10.8), a T25 é linha de comando (não é tela), regras que só estavam no código ficam registradas como "a confirmar" (§9.1) e perguntas P19 a P25 (§12). A 3.3 registra as respostas do Fabiano ao BLOCO 1 da carga (§10.7: paridade sem múltiplo, material só do RJ sem código, kardex de 2 anos para códigos fora do catálogo). A 3.2 registra as decisões do Eduardo de 04/11 (T16 mínima e impressão da Fila RJ na F1; depois da implantação, planilhas só para conferência semanal, §10.6; sem data de implantação), as colunas da lista de corte impressa (R037), as interpretações da carga (R032, §10.7) e o R024 completo (perda de corte normal: até 6 % do material usado). A 3.1 registra as leituras do Mega confirmadas no R026 (situação da OP, SA pela estrutura da OP, confirmação do SA, NCM/IPI). A v3 incorpora as **respostas do Eduardo às perguntas P01–P18** (arquivo "Questões IA.xlsx", 2026-11-03) e as respostas do FUNCIONAL aos pedidos R003–R009, R014 e R017. A v2 tinha incorporado a conferência com as planilhas (`04_conferencia_planilhas_x_fluxo.md`) e as regras do Matheus. **Sem data fixa de implantação [P08]:** o sistema entra quando os critérios de go/no-go forem atendidos e o Eduardo liberar. Este documento descreve o sistema **como se ele já estivesse funcionando**: o que cada tela faz, quais botões existem, de onde vem cada informação e o que acontece no banco de dados a cada ação. Ele complementa `02_proposta_arquitetura.md`, que trata da parte técnica.

As decisões estão marcadas como **[P01]**, **[P02]** etc. e reunidas no fim (§12), já com a resposta.

---

## 1. Como ler este documento

### 1.1 Origem de cada informação

Cada campo das telas traz uma etiqueta que diz de onde vem o valor:

| Etiqueta | Significado |
|---|---|
| **[MEGA]** | Lido do banco Oracle do ERP Mega, somente leitura. Ex.: dados da OP, descrição do item, saldo do código Mega |
| **[LOTE]** | Herdado do lote escolhido. Ex.: contêiner, liga, bitola, planta |
| **[DIGITADO]** | O usuário digita ou escolhe |
| **[CALC]** | O sistema calcula. Ex.: peso previsto, saldo, % de sobremetal |
| **[SUGERIDO]** | O sistema preenche sozinho, mas o usuário pode alterar. Ex.: código de SA usado antes para o mesmo item |
| **[SISTEMA]** | Gerado automaticamente e não editável. Ex.: número do lote, data/hora, usuário |
| **[PLANILHA]** | Veio da carga inicial das planilhas (§10) |

### 1.2 Pessoas e perfis

| Perfil | Quem | Faz principalmente |
|---|---|---|
| Estoque Itu | Fabiano Camargo; Matheus Almeida como substituto | Solicita corte ou peça inteira, recebe COP, faz corte em Itu, lança sobra e RETO, prepara SA, faz ajustes |
| Operação RJ | Marcelo | Registra entrada por NF no RJ, executa cortes, informa peso real, monta e fecha COP |
| Análise | Renato Pinto | Consulta, relatórios, reservas e restrições, notas de compra |
| Financeiro | Bruna (v3.21, Eduardo, 2026-11-23) | Grava o R$/kg do precificador no Cadastro de SA (T14), antes da NF de transferência; consulta o resto |
| Cadastro de SA | Amanda (v3.27, Eduardo, 2026-12-07) | Cadastra o SA no Mega e grava o código do SA na T14, o que libera o PREÇO/KG para a Bruna; consulta o resto |
| Administrador | Eduardo | Tudo, mais usuários, parâmetros, catálogo e auditoria |

### 1.3 Os três estoques

Todo lote tem uma **planta fiscal** e um **local físico**. A combinação dos dois define em qual estoque ele aparece:

| Estoque | Fiscal | Físico | Equivale na planilha a |
|---|---|---|---|
| Estoque Mega | Itu | Itu | Coluna "ESTOQUE MEGA" do Estoque Geral |
| RJ no Rio | RJ | RJ | ESTOQUE 2026 e coluna "ESTOQUE RJ (no Rio)" |
| RJ em Itu | RJ | Itu | Coluna "ESTOQUE RJ (em Itu)" |

### 1.4 Mesmo material em Itu e no RJ: paridade por liga × bitola (v3.7)

**Regra (Eduardo e Fabiano, 2026-11-11, revisão do B04; substitui a P19 e a ligação material RJ → código Mega das decisões de 04/11 e 10/11):**

1. **Dois materiais são o mesmo quando a liga e a bitola são exatamente iguais:** mesma liga, mesmo formato (chapa/barra retangular ou redondo) e mesmas medidas da seção (espessura × largura, ou Ø). Não existe "parecido" nem tolerância: 45X610 ≠ 45X600, Ø55 ≠ Ø54, 21x202 ≠ 21x203 ≠ 21x204, 22x510 ≠ 22x610. Os **7 pares do B04** (mesmo kg, bitola diferente) **não se juntam** (Fabiano, 2026-11-11: todos "não").
2. **Múltiplo** (".MULT.") só é o mesmo material de outro **igual** múltiplo; nunca de material comum (§10.7 item 5, sem mudança).
3. **Itu tem código, o RJ não.** O lote do Estoque Mega é de um código Mega (vem da entrada da NF no Mega). O lote do **RJ (no Rio e em Itu) não tem código do Mega**: é identificado por contêiner (ou "origem não identificada") + liga + bitola. A carga **não** liga lote RJ a código. O material do RJ só passa a ter código no Mega pelo **cadastro de SA** (código do item da peça acabada, T14), quando vai fiscalmente para Itu.
4. **Mesma linha:** na consulta agrupada (T04) e na sugestão de lote (T07), Itu e RJ ficam na **mesma linha** quando liga e bitola coincidem. Quando não coincidem, cada um fica na sua linha ("só no RJ" ou "só em Itu"). Se houver mais de um código de Itu com a mesma liga × bitola (item duplicado no catálogo), a linha mostra todos os códigos.
5. **Ligas equivalentes (Eduardo, 2026-11-11, P28(1)):** ligas **MOD são diferentes**: A8 MOD ≠ A8 e CR8MOD ≠ CR8, em linhas separadas e nunca equivalentes (também na T07, P24). As **equivalências sem MOD valem como a mesma liga** e ficam **na mesma linha**: 1.2344 = H13, 1.2379 = D2 (e as outras da tabela de equivalência da T22, ex.: 12746 = 1.2746). O lote continua mostrando a liga com que foi cadastrado (ex.: "1.2344"), mas, por ser a mesma liga, não pede "estou ciente" (P18 atualizada). O prefixo "IMP" só indica importado e não conta. **A8 MOD do RJ (Fabiano, 2026-11-17, PENDENCIAS item 12, opção A):** quando a ESTOQUE 2026 escreve "A8 MOD" e o Estoque Geral escreve "IMP-A8" para o mesmo material do RJ, **vale a ESTOQUE 2026 (A8 MOD)**: o material é distinto do A8 comum. Efeito: o A8 MOD 21x203 do RJ, que a v3.3 ligava ao código 55322 (IMP-A8 21X203MM), fica **em linha separada** desse código, como no relatório de paridade conferido pelo Fabiano (§10.9).
6. **Comprimento informado diferencia o material (Eduardo, 2026-11-11, P28(2)):** mesma liga e bitola, mas um com comprimento na descrição e outro sem, ou com comprimentos diferentes, são **linhas diferentes**, porque o material com comprimento pode ter sido comprado para um fornecimento específico. Ex.: D2 Ø90 ≠ D2 Ø90X2425; D2 Ø90X2425 ≠ D2 Ø90X3000. O mesmo vale para **múltiplo** (item 2). Assim, a identidade do material para a mesma linha é **liga + formato + seção + comprimento informado (ou múltiplo)**. **Comprimento do HISTORICO (Eduardo, 2026-11-11, P29(a); refinado em 2026-11-12, P31):** quando a ESTOQUE 2026 não traz o comprimento e o HISTORICO (packing list) do **mesmo contêiner** traz **um único** comprimento, ele **só conta na paridade se a linha de Itu também tem comprimento na descrição** (ex.: CH95XE "D2 Ø90" + HISTORICO 2425 × 95199 RED 90X2425 = mesma linha); o relatório de paridade marca o caso ("comprimento do HISTORICO"). Se a linha de Itu não tem comprimento, o do HISTORICO é **ignorado** na paridade e fica só como informação do lote. Com **vários comprimentos** no HISTORICO do mesmo material e contêiner, também é ignorado. **Faixa (P29(b)):** faixa de comprimento igual (após a normalização do item 7) = mesma linha; faixa diferente, ou faixa × comprimento único = linhas diferentes.
7. **Escrita da medida (Eduardo, 2026-11-11, P28(3): sim):** antes de comparar, a descrição é normalizada só assim: maiúsculas; "x", "X" e "×" iguais; sem espaços; sem "mm"; vírgula ou ponto decimal com zero final ("45,0" = 45; "76,20" = 76,2); sem o prefixo "IMP"/"IMP-"; "Ø", "RED" e "ROUND" = redondo (§10.8 item 3). Assim "45X610", "45x610mm", "45,0 X 610" e "IMP-D2 45X610" contam como iguais. Medida diferente de verdade nunca junta pela regra (19x76,2 × 19,05x76,20 são diferentes, porque 19 ≠ 19,05); só junta por exceção confirmada pelo usuário (item 8). **Faixa na medida da seção (Eduardo, 2026-11-17, PENDENCIAS item 4; fecha o R057 item 1):** espessura, largura ou Ø escritos como faixa, em qualquer escrita (`X(400-600)`, `X(400-600MM)`, `500~610`, `510-620`), valem pelo **maior valor** da faixa (ex.: "26X500~610" = 26×610); a faixa escrita fica **anotada na nota do lote**. Se o Fabiano informar a medida real de uma linha com faixa, vale a dele, pelo arquivo de correções (§10.9; ex.: uma linha "H13 50x410-460" fica 50×410, Fabiano, 2026-11-17, item 17). A faixa de **comprimento** continua pela P29(b) (item 6).
8. **Exceção "paridade manual" (Fabiano, 2026-11-17, conferência do relatório de paridade):** quando o usuário confirma que um material do RJ e um código de Itu são **o mesmo material** apesar de a medida escrita ser diferente, eles ficam na mesma linha por exceção. Só vale para o par confirmado (não vira regra para medidas parecidas, que continuam separadas, item 1) e entra pelo arquivo de correções da carga (§10.9). Os 3 pares confirmados: **S5 250x320x4970** com o S5 250X320 de Itu; **H13 45X610** com o H13 46X610 de Itu; **D6 19x76.2** com o D6 19,05X76,20 de Itu. Os outros 41 materiais "só no RJ com algo parecido" e os 9 "quase iguais" continuam separados.

**O que muda por depender do RJ ter código** (detalhe em cada seção):

| Onde | Antes (até v3.6) | Agora (v3.7/v3.8) |
|---|---|---|
| Carga (§10.1, §10.2, §10.7, §10.8) | Material RJ ligado ao código Mega da mesma linha do Estoque Geral (exceto "só no RJ") | Lote RJ sem código; a carga só classifica liga × bitola (com comprimento/múltiplo) e gera o **relatório de paridade**, conferido pelo Eduardo e pelo Fabiano antes da recarga do zero (P28(4)) |
| Consulta T04 | "Agrupado por item" (código) | "Agrupado por liga × bitola", Itu e RJ na mesma linha; coluna e filtro "código Mega" só valem para lote Estoque Mega |
| Sugestão T07 | Já era por liga × bitola, mas "Itu" contado por código | Mesma regra do item 1 a 7; o código não entra no agrupamento |
| Corte em Itu T13, B2 | — | Lote RJ em Itu (inclusive RETO) não tem "Fazer no Mega" nem transferência para código RETO; a saída fiscal é só pelo SA (sem mudança no fluxo, só fica explícito) |
| SA T14 | Código do item da peça acabada | **Sem mudança** (o código do SA nunca veio do lote) |
| T15 e T16 | Só Estoque Mega | **Sem mudança**; com o RJ sem código, nenhum lote RJ pode entrar na conta por engano |
| Consulta RETO por origem | Filtro por código Mega | O filtro só alcança RETO do Estoque Mega; RETO do RJ em Itu não tem código |

---

## 2. Fluxo completo, do começo ao fim

O sistema tem cinco caminhos principais. Todos terminam com o material baixado na OP e rastreado até o contêiner de origem.

**Regra que vale para todo material RJ** (conferida nas planilhas, ver `04_conferencia_planilhas_x_fluxo.md` §1): o **SA + a NF de transferência** são o documento fiscal que leva o material do RJ para Itu. Por isso o SA é feito **antes do envio** do material (corte no RJ e peça inteira) ou **no consumo em Itu** (lote RJ em Itu), e **não depois do recebimento**. **Confirmado pelo Eduardo [P13]:** o cadastro de SA é feito **a partir das informações do COP**. A ordem é: corte → COP montado e fechado pelo RJ → SA em Itu → NF de transferência do RJ → envio. **Material só viaja com OP [P15].** **Quem cadastra o SA no Mega é a Amanda; o Fabiano só pede** (prepara o pedido de SA na T14; Eduardo, 2026-11-17, observações ao fluxo). Quem informa o código do SA no sistema depois do cadastro: **a Amanda** ("o pessoal de SA gera e informa o código", Eduardo, 2026-11-17, DECISOES item 4: responde a P36(a)), com usuário próprio, perfil Cadastro de SA (v3.27, T14). Na T12 o Fabiano vê o código de SA de cada item ao receber.

**Uma porta de entrada para todo uso de material (Eduardo, 2026-11-17, v3.14).** Todo uso de material para uma OP começa em *Pedir corte de material* (T07): OP e lote. **Lote do RJ no Rio** → a T07 cria o pedido para o RJ (Caminhos A e B), como antes. **Lote em Itu** (RJ em Itu ou Estoque Mega) → a **mesma tela continua** para o lançamento do corte em Itu (consumo, sobra, regra do RETO e "Fazer no Mega", o conteúdo da T13; Caminhos B2 e C). A T13 **não tem item no menu**: abre só pelos atalhos do Painel (peça inteira do RJ aguardando peso real, passo 6 do Caminho B) e do detalhe do lote RJ em Itu (T05). As regras, os movimentos e os dados gravados são os mesmos de antes; muda só por onde se entra.

```mermaid
flowchart TD
    subgraph RJ["Barra Mansa (Marcelo)"]
        E1[T06 Registrar entrada<br/>de material no RJ (NF)<br/>cria lote RJ/RJ] 
        F1[T09 Cortes a fazer no RJ]
        C1[T10 Registrar corte<br/>peso real]
        C2[T10 Separar peça inteira<br/>peso da barra]
        NF[NF de transferência<br/>emitida com o código do SA]
        P1[T11 Montar envio para Itu (COP)<br/>lista do que vai]
    end
    subgraph ITU["Itu (Fabiano / Matheus)"]
        S1[T07 Pedir corte de material<br/>OP + lote + modo]
        R1[T12 Receber material do RJ]
        K1[T07 com lote de Itu:<br/>lançamento do corte em Itu (T13)<br/>consumo + sobra / RETO]
        SA[T14 Preparar SA<br/>Fabiano pede]
        MG[(Mega: cadastro/<br/>carga de saldo SA pela Amanda<br/>e baixa na OP)]
        CF[T14 SA confirmado<br/>leitura no Mega]
    end
    E1 --> S1
    S1 -- "Cortar no RJ" --> F1
    S1 -- "Trazer inteira" --> F1
    S1 -- "lote em Itu:<br/>continua na mesma tela" --> K1
    F1 --> C1 --> P1
    F1 --> C2 --> P1
    P1 -- "COP fechado" --> SA
    SA --> MG --> CF
    CF --> NF
    NF -- "COP enviado" --> R1
    R1 -- "peça inteira vira lote RJ/Itu" --> K1
    K1 -- "consumo de lote RJ em Itu:<br/>novo SA + NF só fiscal" --> SA
```

### 2.1 Caminho A: material RJ, cortado no RJ

Exemplo real: OP 90014, H13 33×105, CH94XD.

1. **Fabiano** abre *Pedir corte de material* (T07) e digita a OP. O sistema busca no Mega o item, o cliente e a medida acabada. Fabiano escolhe o lote H13 33×105 / CH94XD e o modo **Cortar no RJ**. Ele informa quantidade, comprimento de corte e prazo. O sistema calcula o peso previsto e valida o sobremetal (§9). A solicitação fica **Enviada ao RJ**.
2. **Marcelo** vê a solicitação em *Cortes a fazer no RJ* (T09), corta e abre *Registrar corte* (T10). Ali informa peças cortadas e **peso real de balança**. Se precisou usar **outro lote ou dividir entre dois lotes**, ele informa isso ali (T10, "Usar outro lote / dividir"). O sistema valida a regra dos 5 % e **baixa o peso real do lote** (movimento `SAIDA_CORTE_RJ`). A solicitação fica **Cortada**.
3. **Marcelo** abre *COP* (T11), inclui os cortes prontos e **fecha o COP** nº 600 (a lista do que vai no caminhão, com peças e pesos). Os itens entram na **fila de SA** do Fabiano. A solicitação fica **Em COP**.
4. **Fabiano** abre *SA* (T14). O sistema já montou o pedido de SA de cada item do COP fechado, com material, dimensão, origem, quantidade e peso real. Se a peça acabada (item da OP) já teve SA, o sistema usa o mesmo código, seja qual for a bitola ou a MP. Só uma peça acabada que nunca teve SA exige cadastro novo (ver T14). Fabiano **pede** o SA (marca o pedido como preparado ou exporta); a **Amanda** faz o cadastro ou a carga de saldo no Mega (Eduardo, 2026-11-17) e o código do SA é informado no sistema pela Amanda (P36(a), 2026-11-17). O sistema confirma lendo o Mega. A solicitação fica **SA pronto**. Hoje isso acontece, em mediana, 1 dia antes do envio.
5. **RJ (Fio Certo)** emite a **NF de transferência** com os SAs (emitente só **Fio Certo**, Eduardo, 2026-11-17; "Médio Vale" e outros emitentes ficam só no histórico da carga, §10.4). Quando todos os itens do COP têm SA, **Marcelo** informa a NF (normalmente uma por COP; pode variar por item) e clica **"Enviar"**. Todas as solicitações do COP ficam **Em trânsito**.
6. **Fabiano** abre *Receber material do RJ* (T12), confere item a item e confirma. A solicitação fica **Concluída**.

### 2.2 Caminho B: material RJ, peça inteira trazida para Itu

Exemplo fictício: OP 90010, H13 70×610, contêiner CH92XB. A peça prevista pesa 837 kg, e a barra inteira, 1.288 kg.

1. **Fabiano** cria a solicitação com o modo **Trazer peça inteira**, escolhe o lote, informa **opcionalmente o comprimento da barra** quando souber (ex.: "H13 45×610×3905"; hoje essa informação vem por WhatsApp e não é obrigatória **[P14]**) e preenche o **sobremetal**. O sistema calcula o **peso previsto da peça** pela **bitola escolhida + sobremetal preenchido** (dimensões brutas de corte, ver T07), e não pela medida acabada. No exemplo, 837 kg. Esse peso vai para o SA e para a NF. *(Regra confirmada pelo Matheus em 2026-10-30.)*
2. **Marcelo**, em T10, separa a barra e informa o **peso da barra inteira** (1.288 kg) e, se quiser, o comprimento (campo opcional). O sistema baixa 1.288 kg do lote RJ/RJ e deixa esse peso **em trânsito**. Aqui a faixa de tolerância não se aplica à barra inteira, porque ela é naturalmente maior que a peça (compara-se só se a barra pesa menos que a peça prevista, ver abaixo). A tolerância (**8 %** para material do RJ, v3.5) é aplicada no passo 6, quando a peça é pesada.
3. **Marcelo** inclui a barra no COP (T11) e fecha o COP. A linha entra na fila de SA com o **peso previsto** (837 kg), porque a peça ainda não foi pesada.
4. **Fabiano** pede o SA (T14) com o peso previsto e a **Amanda** o cadastra no Mega (Eduardo, 2026-11-17). O RJ emite a NF de transferência (que leva o peso do SA, 837 kg) e o Marcelo envia o COP.
5. **Fabiano** recebe o COP (T12). O sistema cria automaticamente um **lote RJ em Itu** de 1.288 kg, filho do lote original (mesmo contêiner, liga e bitola). Fiscalmente, 837 kg já foram para Itu pelo SA; o resto (451 kg) fica, por enquanto, **fiscal RJ, físico Itu**.
6. **Fabiano** corta em Itu e lança o corte (T13), pelo atalho do Painel "Peças inteiras do RJ aguardando peso real" (passo 7), que abre o lançamento com a OP e a peça já preenchidas, ou pela T07 com a OP e o lote RJ em Itu (v3.14): consumo da OP (peças pesadas), sobra pesada e se a sobra **ainda está na bitola** 70×610. Exemplo: consumo **880 kg**, sobra 403 kg e perda de corte de 5 kg.
   - **O peso pesado substitui o previsto (Eduardo, 2026-11-11, P27; muda a P26(2b)):** o consumo da OP passa a ser **880 kg** (não 837). Vale também **acima de 8 %**: nesse caso o sistema aponta `EXCESSO_TOLERANCIA` e **pede justificativa** (ex.: "Peso maior por desvio de serra, aumentou o sobremetal no comprimento"), mas o peso pesado continua sendo o que vale.
   - **Peso real = peso da peça cortada (Eduardo, 2026-11-17, observações ao fluxo):** o "peso real" da peça inteira é o **consumo da OP** (o peso das peças cortadas, 880 kg), e não o peso da barra. O sistema **subtrai esse peso da quantidade original que veio do RJ** (o peso recebido no lote RJ em Itu, 1.288 kg) e **o resto é o estoque em Itu**.
   - **O lote RJ em Itu fica com o que sobra de fato:** 1.288 − 880 = 408 kg, que no exemplo são 403 kg de sobra pesada e 5 kg de perda de corte. O estoque usa o peso real: 880 kg consumidos na OP e 408 kg no lote RJ em Itu.
   - **Se a sobra ainda está na bitola**, ela fica no lote RJ em Itu. **Se não está**, o sistema cria um **lote RETO** (RJ em Itu), filho do lote 70×610 / CH92XB, **se a sobra passa na regra do RETO** (espessura × largura, T13; Eduardo, 2026-11-17); senão, a sobra vira lote novo com a medida nova [proposta, P35(c)].
7. **Pendência do peso real (Eduardo, 2026-11-12, P30(1); refinada em 2026-11-17, P32: o SA não é corrigido no Mega):**
   - **Pendência do Fabiano "Informar o peso real":** nasce quando o COP com a peça inteira é recebido (T12) e fica no **Painel (T03)**, no card "Peças inteiras do RJ aguardando peso real (N)", cujo atalho abre a **T13** com a peça já sugerida (a T13 não está no menu desde a v3.14). Ela se resolve quando o Fabiano lança a T13 com o consumo pesado (passo 6) depois do corte em Itu.
   - **O peso real só ajusta o estoque:** ele define quanto sai do lote RJ em Itu (consumo da OP de 880 kg) e quanto fica nele (408 kg). **O SA não é corrigido no Mega nem no sistema** (Eduardo, 2026-11-17): o código de SA é sempre o mesmo (o do item da peça acabada, T14), e o SA e a NF de transferência continuam com o **peso previsto** (837 kg). Não existe situação "Corrigir no Mega", instrução de correção nem marcação "Corrigido no Mega", e não há NF nem SA complementar.
   - **Pendência antiga bloqueia (Eduardo, 2026-11-17, P32(1)):** enquanto houver pendência "Informar o peso real" com **mais de 14 dias** (parâmetro na T23; era 7, Eduardo, 2026-11-19: uma semana para vir do RJ e até uma semana para cortar), o sistema **bloqueia novas solicitações** na T07 (`PESO_REAL_PENDENTE`, §9). Quem fica bloqueado, de quando contam os 7 dias, a mensagem e o que continua liberado: [proposta, P33], descrito na T07.
   - A solicitação fica **Concluída** ao confirmar a T13.
8. **Depois, a sobra dessa barra (Eduardo, 2026-11-11, P27(a) e (b)):** se for cortada para **outra OP** ou num **novo corte para a mesma OP** (ex. fictício: OP 90001, 200 kg no envio e 120 kg semanas depois), gera **SA normal** pelo Caminho B2 (§2.2b), com o consumo pesado.

**Peso previsto do material que vem inteiro do RJ e oscilação de 8 % [P22(a), resposta do Eduardo e do Matheus, 2026-11-10; substitui a proposta "barra inteira não passa pela regra dos 5 %"].** O peso previsto não é ignorado: ele é calculado **pela peça acabada**, assim:

- **espessura (ou Ø) = a da barra, se maior que a da peça**; **largura e comprimento = os da peça + sobremetal (padrão 5 mm cada, editável)**. **Redondo** (Eduardo, 2026-11-11, P26(3)): mesma lógica, **Ø = o da barra** (se maior que o da peça) e **comprimento = o da peça + 5 mm**, com a mesma oscilação de até 8 %. Exemplo: barra 21x600, peça 18x200x1000 → bruto 21 x 205 x 1005 mm, e o previsto é esse volume × quantidade × densidade. É o mesmo cálculo das "dimensões brutas de corte" da T07, inclusive a regra da largura inteira (§9.1, item 4): se a peça + 5 mm não cabe abaixo da largura da barra, usa-se a largura da barra.
- **Oscilação de até 8 %** sobre esse previsto, porque a espessura real da barra pode ser maior que a cadastrada (ex.: barra cadastrada 21 mm que chega com 22 a 23,5 mm). Dentro de +8 % não há aviso; acima, `EXCESSO_TOLERANCIA` com justificativa. O limite de 8 % é parâmetro na T23. Abaixo do previsto continua valendo o aviso `ABAIXO_PREVISTO` (20 %).
- **Onde se aplica:** à peça inteira que veio do RJ e é pesada em Itu na T13 (passo 6 acima) e ao corte em Itu de lote **RJ em Itu** (sobras e peças inteiras, Caminho B2), que também veio inteiro do RJ. **Continuam em 5 %:** o corte feito no RJ (T10) e o corte de lote do Estoque Mega (T13), cuja bitola é a de compra e não oscila.
- **Barra pesada no RJ (T10, peça inteira):** o peso da barra inteira **não é comparado** com o previsto pela faixa de 5 % ou 8 % (a barra é naturalmente maior que a peça), mas o sistema compara com o previsto da peça: barra **mais leve** que o previsto → aviso `BARRA_MAIS_LEVE_QUE_PECA` ("a barra pesa menos do que a peça prevista; confira a pesagem ou a bitola"). **Só aviso, não bloqueia** (Eduardo, 2026-11-11, P26(2a)).
- **Peso pesado substitui o previsto (Eduardo, 2026-11-11, P27; substitui a P26(2b) "SA e NF ficam com o peso previsto, sem SA complementar"):** o previsto serve para o SA e a NF de envio (passo 4) e para a tolerância de 8 %; quando a peça é pesada em Itu, o peso real passa a valer no consumo da OP e no saldo do lote RJ em Itu; o **SA e a NF ficam com o previsto** (o SA não é corrigido, Eduardo, 2026-11-17, passo 7). A oscilação acima de 8 % continua pedindo a justificativa do `EXCESSO_TOLERANCIA`, mas não bloqueia e não muda a regra.

**Conflitos e efeitos em relação à regra do Matheus (30/10), conferidos:** (1) a **base de cálculo é a mesma** (bitola + sobremetal; a "espessura da barra" é a bitola do lote), então a regra do Matheus continua valendo sem mudança para o corte no RJ e para o Mega; (2) muda só o **limite**: 8 % em vez de 5 % para o material inteiro do RJ, e a mensagem do T13 passa a dizer qual limite foi usado; (3) o **aviso de sobremetal acima de 20 %** (T07, `SOBREMETAL_ACIMA_TOLERANCIA`) já olha o previsto contra a peça acabada e, na peça inteira, quase sempre dispara quando a barra é bem mais grossa que a peça (ex.: 21 contra 18 mm = 16,7 % só de espessura). Fica como está (pede justificativa), e a justificativa esperada é "espessura da barra" (**confirmado pelo Eduardo, 2026-11-11, P26(2c)**: a justificativa continua sendo pedida também na peça inteira); (4) o texto antigo do §2.2 passo 2 ("a regra dos 5 % não se aplica") fica corrigido para "não se aplica à barra inteira; compara-se só com a peça prevista".

### 2.2b Caminho B2: corte em Itu de material RJ em Itu (sobras e RETO que já estão em Itu)

Nas planilhas, é **45 % de todos os SAs** desde maio/2025 (649 de 1.438), e esse caminho não passa pelo Controle de Corte. Exemplo: em 2025-05-08, dezenas de OPs com H13 28×610 / CH93XC, de 7 a 300 kg cada, NFs 556–558.

1. **Fabiano** abre *Pedir corte de material* (T07), digita a OP e escolhe o lote RJ em Itu (ou RETO RJ em Itu); a mesma tela continua para o lançamento do corte (conteúdo da T13, v3.14): consumo, sobra e se a sobra mantém a bitola. Também pode entrar pelo atalho "Registrar corte em Itu" do detalhe do lote (T05).
2. Como o lote é **fiscal RJ**, o sistema cria automaticamente a linha na **fila de SA** (T14), com o consumo pesado, o material, a bitola (ou "RETO") e o contêiner de origem.
3. **Fabiano** pede o SA (T14), a **Amanda** o cadastra no Mega (Eduardo, 2026-11-17) e o código é informado no sistema pela Amanda (P36(a), 2026-11-17). O **RJ emite a NF de transferência só fiscal** (o material não viaja), e o Fabiano informa o nº da NF no SA (várias linhas de SA podem usar a mesma NF).
4. A baixa na OP é feita no Mega com o código do SA, como hoje. O lote RJ em Itu **não tem código do Mega** (§1.4): a única ligação desse material com o Mega é o código do SA (v3.7).

**Quem informa os dados (Eduardo, 2026-11-11, P27(a)):** no B2 os dados do SA vêm do **Fabiano** (T13 e T14: OP, lote, consumo pesado, sobra), não do Marcelo, porque o material já está em Itu. A **NF só fiscal é emitida no RJ e informada pelo Marcelo** no Cadastro de SA; o Fabiano só a recebe (Eduardo, 2026-11-19, pendências item 17). Vale para sobra e RETO RJ em Itu cortados para outra OP e para novo corte da mesma barra para a mesma OP (P27(b)): **SA normal**, com o consumo pesado. Isso já é o que o B2 faz quando existe OP.

**Sobra RJ em Itu ainda sem OP (Eduardo, 2026-11-12, P30(2): nada na F1):** a sobra fica como **RJ em Itu**, aguardando a próxima OP; ela já aparece na T04 e na sugestão da T07 (mesma linha de Itu, §1.4). Quando surgir a OP, o Fabiano indica o uso (T07 com o lote RJ em Itu, que continua no lançamento do corte) e o SA segue o processo normal do B2, já com o peso pesado. Não existe transferência fiscal antecipada na F1.

### 2.3 Caminho C: material Mega (fiscal e físico em Itu)

1. **Entrada:** a NF é lançada no Mega, como hoje. Na sincronização, o sistema detecta saldo novo no código Mega e cria uma pendência em *Entradas do Mega sem lote* (T15, **versão mínima na F1**, decisão de 06/11). Fabiano informa o contêiner e escolhe **"Criar lote"** (o sistema cria o lote ITU/ITU **[P01]**) ou **"Não é entrada"** (com justificativa). Sem isso, a primeira NF de MP lançada no Mega depois da implantação deixaria o sistema diferente do Mega, e a única saída seria ajuste manual. A diferença que sobra aparece na T16 mínima.
2. **Uso:** Fabiano abre *Pedir corte de material* (T07), digita a OP e escolhe o lote do Estoque Mega; a mesma tela continua para o lançamento do corte (conteúdo da T13, v3.14): consumo e sobra, dentro ou fora da bitola. O sistema baixa o lote e, se for o caso, cria o lote RETO com a origem, quando a sobra passa na **regra do RETO** (espessura × largura, T13; Eduardo, 2026-11-17).
3. **ERP:** a baixa na OP e a transferência de saldo do código original para o código RETO continuam sendo feitas **no Mega**. O sistema mostra a instrução pronta, por exemplo: "Baixar 104,5 kg do código 78290 na OP 90012. Transferir 12,0 kg do código 78290 para o código 1698 (H13 RETO)". Depois, a *Conciliação* (T16) confere se o Mega bate.

### 2.4 Caminho D: entrada de material novo no RJ

**Marcelo** lança a NF de entrada em T06, com contêiner, itens, bitolas, peças e peso de cada item. Cada linha vira um **lote RJ/RJ** com saldo inicial igual ao peso informado.

---

## 3. Situações (estados) de cada documento

### 3.1 Solicitação de corte

```mermaid
stateDiagram-v2
    [*] --> Rascunho
    Rascunho --> Enviada: Enviar ao RJ
    Rascunho --> Cancelada: Excluir rascunho
    Enviada --> Cortada: Marcelo registra corte (total)
    Enviada --> CortadaParcial: Marcelo registra corte parcial
    CortadaParcial --> Cortada: completa o restante
    Enviada --> Cancelada: Cancelar (antes do corte)
    Enviada --> MaterialInsuficiente: Marcelo marca "Material insuficiente"
    MaterialInsuficiente --> Enviada: Fabiano troca o lote
    MaterialInsuficiente --> Cancelada: Fabiano cancela
    CortadaParcial --> Encerrada: Fabiano encerra com saldo pendente
    Cortada --> EmCOP: incluída em COP fechado
    EmCOP --> SAPronto: SA informado e confirmado
    SAPronto --> EmTransito: COP enviado (com NF)
    EmTransito --> Concluida: Fabiano confirma recebimento (peça cortada)
    EmTransito --> AguardandoCorteItu: recebida, era peça inteira
    AguardandoCorteItu --> Concluida: corte em Itu lançado
```

| Situação | Quem altera | Efeito no estoque |
|---|---|---|
| Rascunho | Estoque Itu | Nenhum |
| Enviada | Estoque Itu | **Reserva** o peso previsto no lote: ele aparece como "reservado" e não está mais disponível para outras solicitações |
| Material insuficiente | Operação RJ (T09), com observação | Libera a reserva do que não foi cortado. O Fabiano decide em T08: **"Trocar lote"** (a mesma solicitação volta para *Enviada* com o novo lote e nova reserva) ou **"Cancelar"** **[R003]** |
| Cortada / parcial | Operação RJ | Baixa o **peso real** do lote (ou dos lotes, se dividiu) e libera a reserva do que foi cortado. A parcial continua na Fila RJ com o restante |
| Encerrada com saldo pendente | Estoque Itu (T08, botão "Encerrar com saldo pendente", justificativa) | Libera a reserva do restante. O que foi cortado segue normalmente para COP **[R004]**. No sistema não é uma situação à parte: a solicitação fica **Cortada** com a marca "encerrada com saldo pendente" e segue o fluxo normal **[R024]** |
| Em COP | Operação RJ, ao fechar o COP | Nenhuma. Entra na fila de SA |
| SA pronto | Estoque Itu, ao informar o código do SA (confirmado no Mega) | Nenhuma. Quando todos os itens do COP estão assim, o COP pode ser enviado |
| Em trânsito | Operação RJ, ao enviar o COP com a NF | Nenhuma mudança de saldo. O material fica "em trânsito" |
| Aguardando corte em Itu | Estoque Itu, ao receber peça inteira | Cria o lote RJ em Itu com o peso da barra |
| Concluída | Estoque Itu, ao receber (peça cortada) ou ao lançar o corte em Itu (peça inteira) | Fecha a rastreabilidade OP ↔ lote ↔ SA ↔ NF ↔ COP |
| Cancelada | Estoque Itu (antes do corte) | Libera a reserva. Depois do corte, é preciso usar o estorno (§8) |

### 3.2 COP

`Aberto` (Marcelo incluindo cortes prontos) → `Fechado` (lista conferida; os itens vão para a fila de SA de Itu **[P13]**) → `Aguardando NF` (todos os itens com SA pronto) → `Enviado / em trânsito` (Marcelo informa a NF e envia; normalmente uma NF por COP, pode variar por item) → `Recebido parcial` → `Recebido` (Fabiano). Um COP fechado não aceita mais itens. Para corrigir, Marcelo usa *Reabrir COP*, que exige justificativa e só vale enquanto nenhum item tiver SA confirmado.

### 3.3 SA

Nasce em dois momentos: **COP fechado** pelo RJ (uma linha por item do COP, inclusive peça inteira, com o peso previsto) **[P13]** ou **corte em Itu de lote fiscal RJ** (T13, Caminho B2).

`Pendente de preparo` → `Preparado` (dados conferidos e pedido exportado) → `Aguardando confirmação no Mega` (código informado) → `Confirmado` (o sistema achou o código e a carga no Mega). Se a confirmação não vier em 48 horas (configurável), o SA aparece em vermelho no painel.

### 3.4 Lote

`Ativo` → `Esgotado` (saldo zero, sai das listas padrão mas continua consultável). Um lote nunca é apagado.

**Peças [P11, P14]:** o controle é **em kg por lote**. A quantidade de barras/chapas é só informação. O **comprimento** é um campo **opcional** (na entrada, na solicitação de peça inteira e no corte), preenchido quando se souber, sem obrigação, porque hoje isso demanda tempo e mão de obra.

---

## 4. Navegação

**Largura e menu (Eduardo, 2026-11-18, teste manual):** as telas usam **a largura toda** da janela, sem a margem branca à direita. No computador, o botão **"Esconder menu"** (desde a v3.17, no rodapé do menu) recolhe o menu lateral e deixa só a coluna de ícones; **"Mostrar menu"** traz de volta. O navegador lembra a escolha. No tablet/celular o menu continua abrindo pelo botão de menu do topo, como antes.

**Menu reestruturado pelo caminho do material (Eduardo, 2026-11-19, layout A "Bancada", v3.17).** Os grupos seguem o caminho do material: Hoje → Corte → Envio RJ → Itu → Estoque → Ferramentas → Administração (antes: Estoque, Pedidos de corte, Rio de Janeiro, Itu). O menu mostra um **nome curto**; o título da tela continua com o nome completo aprovado em 2026-11-17 (entre parênteses abaixo), e a trilha acima do título liga os dois. O código da tela (T07 etc.) não muda; nomes antigos que ainda aparecem no texto ("Fila RJ", "Receber COP", "Corte em Itu", "Conciliação") são a mesma tela.

```
Menu lateral (aparece conforme o perfil; cada item com ícone e contador)
├── Hoje
│   └── Para fazer agora (T03 Painel de pendências)                 (todos)
├── Corte
│   ├── Pedir corte (T07 Pedir corte de material)                   (Estoque Itu; com lote de Itu, continua no lançamento do corte em Itu)
│   ├── Acompanhar pedidos (T08 Acompanhar pedidos de corte)        (Estoque Itu; Operação RJ e Análise consultam)
│   └── Cortes a fazer no RJ (T09)                                  (Operação RJ; Estoque Itu só consulta)
├── Envio RJ → Itu
│   ├── Montar envio (COP) (T11 Montar envio para Itu (COP))        (Operação RJ; Estoque Itu e Análise consultam)
│   ├── Cadastro de SA (T14 Cadastro de SA (semiacabado))           (Estoque Itu; os demais conforme §4.1)
│   └── Receber em Itu (T12 Receber material do RJ)                 (Estoque Itu; Operação RJ consulta)
├── Estoque
│   ├── Consultar estoque (T04)                                     (todos; abas: por lote, agrupado por liga × bitola, RETO por origem)
│   ├── Entrada por NF (RJ) (T06 Registrar entrada de material no RJ (NF))  (Operação RJ)
│   ├── Entradas do Mega sem lote (T15)                             (Estoque Itu)
│   └── Conferir com o Mega (T16 Conferir estoque com o Mega)       (Estoque Itu, Análise)
├── Ferramentas
│   ├── Calculadora de peso (T20)                                   (todos)
│   └── Relatórios (T19, "em breve")                                (F1.1)
└── Administração                                                   (Admin)
    ├── Usuários (T21)
    ├── Ligas e densidades (T22)
    ├── Parâmetros do sistema (T23)
    ├── Corrigir estoque (T27, v3.22)
    └── Histórico de cortes RJ (T28, v3.26)
```

**Contador em cada item do menu (v3.17):** quantas pendências do Painel (T03) abrem aquela tela; vermelho quando alguma é de alerta (ex.: COP segurado por SA ou R$/kg). "Para fazer agora" mostra o total. Vem da mesma leitura do Painel (`GET /api/painel/pendencias`), renovada a cada 2 minutos; não é regra nova. **"Pedir corte"** também fica no topo, ao alcance de qualquer tela (Estoque Itu e Admin).

**Telas sem item próprio no menu:** T05 Detalhe do lote (abre a partir da consulta T04); T10 Registrar corte (abre a partir de "Cortes a fazer no RJ"); **T13 Registrar corte em Itu** (saiu do menu em 2026-11-17, decisão do Eduardo, v3.14: o conteúdo dela aparece como continuação da T07 quando o lote escolhido está em Itu; a tela própria só abre pelos atalhos do Painel T03, card "Peças inteiras do RJ aguardando peso real", e do detalhe do lote ou sobra RJ em Itu, T05); T17 Reservas e restrições, T18 Ajuste / estorno e T24 Auditoria não estão no menu aprovado em 2026-11-17 (o acesso é definido pelo FRONTEND em `docs/ux/`); T19 Relatórios e T26 Material a chegar ficam para a F1.1 (§4.2).

A **carga inicial (T25) não é tela**: é linha de comando rodada pelo TÉCNICO no servidor (`python -m app.carga`), com prévia em Excel, uma vez na virada (§10).

### 4.1 Matriz perfil × tela [R009]

Legenda: **A** = usa e altera; **V** = só consulta; **—** = não aparece no menu. O perfil Operação RJ só enxerga lotes, solicitações e COPs do **RJ no Rio** **[P10]**.

| Tela | Estoque Itu (Fabiano, Matheus) | Operação RJ (Marcelo) | Análise (Renato) | Financeiro (Bruna) | Cadastro de SA (Amanda) | Admin |
|---|---|---|---|---|---|---|
| T01, T01b, T02 Entrar / senha | A | A | A | A | A | A |
| T03 Painel de pendências | A (pendências de Itu) | A (pendências do RJ) | A (pendências de análise) | A (SAs aguardando o R$/kg) | A (SAs aguardando o código) | A |
| T04 Consultar estoque (inclui a aba "RETO por origem") | V | V (só RJ no Rio) | V | V | V | V |
| T05 Detalhe do lote | A (notas, ajuste, atribuir origem) | V (só RJ no Rio) + notas | V + notas | V + notas | V + notas | A |
| T06 Registrar entrada de material no RJ (NF) | V | A | V | V | V | A |
| T07 Pedir corte de material (com lote de Itu, inclui o lançamento do corte em Itu) | A | — | — | — | — | A |
| T08 Acompanhar pedidos de corte | A | V (as do RJ) | V | V | V | A |
| T09 Cortes a fazer no RJ | V | A | — | — | — | A |
| T10 Registrar corte | — | A | — | — | — | A |
| T11 Montar envio para Itu (COP) | V | A | V | V | V | A |
| T12 Receber material do RJ | A | V | — | — | — | A |
| T13 Registrar corte em Itu (sem item no menu desde a v3.14; só pelos atalhos do T03 e do T05 e como continuação da T07) | A | — | — | — | — | A |
| T14 Cadastro de SA (semiacabado) | A (menos código do SA e PREÇO/KG) | V (situação do SA dos itens do COP) | V + exportar | V + exportar + **PREÇO/KG** | V + exportar + **código do SA** | A |
| T15 Entradas do Mega sem lote (mínima, F1) | A | — | V | — | — | A |
| T16 Conferir estoque com o Mega | A | — | V | — | — | A |
| T17 Reservas e restrições | A | V (lotes RJ no Rio) | A | — | — | A |
| T18 Ajuste / estorno | A | A (só estorno dos próprios lançamentos, antes do COP fechado) | — | — | — | A |
| T19 Relatórios | V | V (só RJ no Rio) | V | V | V | V |
| T20 Calculadora de peso | A | A | A | A | A | A |
| T21 Usuários, T23 Parâmetros do sistema, T24 Auditoria | — | — | — | — | — | A |
| T22 Ligas e densidades (catálogo) | V | — | V | — | — | A |
| T26 Material a chegar | V | — | A | V | V | A |
| T27 Corrigir estoque (v3.22) | — | — | — | — | — | A |
| T28 Histórico de cortes do RJ (v3.26) | — | — | — | — | — | A |

**Operação RJ não vê o que é de Itu em nenhum lugar [P10, detalhado em 06/11 após a auditoria].** Vale para o Painel (só pendências e totais do RJ no Rio), para a árvore de origem do T05 (filhos que estão em Itu não aparecem, nem seus saldos), para o T14 (só os SAs dos itens dos COPs do RJ; os SAs de corte em Itu, Caminho B2, não aparecem), para as exportações e para a aba "RETO por origem".

Em todas as telas há uma busca global no topo. Ela aceita um número de OP, de lote (L-000123), de COP, de SA ou de contêiner (CH91XA) e abre direto o item encontrado.

### 4.2 O que entra na F1 e o que fica para a F1.1 (resumo, atualizado em 06/11)

| Tela | F1 | F1.1 |
|---|---|---|
| T07 Pedir corte de material + T13 Registrar corte em Itu | **Unificadas (2026-11-17, decisão do Eduardo, v3.14):** a T07 é a única porta de entrada; com lote de Itu continua no lançamento do corte (conteúdo da T13); a T13 sai do menu e fica só nos atalhos do T03 e do T05 | — |
| T15 Entradas do Mega sem lote | **Mínima (entra na F1 desde 06/11)**: lista, "Criar lote", "Não é entrada" | Nada previsto além disso |
| T16 Conferir estoque com o Mega | Mínima, só leitura (decisão de 04/11); mostra a diferença **explicada** pela T15 | "Ver movimentos", "Ajustar lote", "Marcar como explicada" |
| Consulta "RETO por origem" (aba do T04) | **Entra na F1 (06/11)** | T19 completo (rastreio por OP, por contêiner, histórico) |
| T19 Relatórios (os 9) | — | Todos |
| Fechamento mensal do RJ (T19 item 10) [proposta, a validar com a Inês] | Exportação Excel (botão na T04), **depois que a Inês validar o modelo** (P43) | Tela do T19 |
| Entrada por NF enriquecida e documentos anexos (T05, T06, T15) | **Entra (Eduardo, 2026-11-17)** | — |
| T26 Material a chegar | — | Sim |
| T25 Carga inicial | Linha de comando, não é tela | — |

(O plano de etapas e o go/no-go ficam em `coordenacao/ESTADO_COORDENACAO.md`; esta tabela só diz o que cada tela tem de funcionalidade.)

---

## 5. Telas, uma a uma

Padrão de todas as telas: cada botão tem um nome que diz o que faz. As validações aparecem **antes** de gravar, em três cores:

- **vermelho:** bloqueia;
- **amarelo:** exige "estou ciente" e justificativa;
- **cinza:** é só um aviso.

Toda gravação gera um registro na auditoria com usuário, data/hora e IP.

### T01. Entrar

| Campo | Origem |
|---|---|
| Login | [DIGITADO] |
| Senha | [DIGITADO] |

| Manter conectado | [DIGITADO] caixa de seleção. Sessão de 30 dias; o sistema **não** guarda a senha (o navegador pode guardar) |

**Botão "Entrar":** se der certo, abre o Painel. Se a senha for temporária ou o admin marcou "obrigar troca", abre T02. Depois de 5 erros seguidos, a conta fica bloqueada por 15 minutos. O acesso só é aceito a partir dos IPs da empresa.

**Link "Esqueci minha senha"** abre T01b. **[R014]**

### T01b. Esqueci minha senha / Criar nova senha [R014]

- **"Esqueci minha senha":** campo login **ou** e-mail [DIGITADO]. **Botão "Enviar link".** A resposta é sempre a mesma frase, exista ou não o usuário (para não revelar quem existe). O e-mail sai de `estoque.smtp@acokorte.com.br` pelo Microsoft Graph, com um link válido por **30 minutos e uso único**.
- **"Criar nova senha":** aberta pelo link. Campos nova senha e repetição [DIGITADO]. **Botão "Salvar nova senha".** Link vencido ou já usado mostra "Pedir um novo link".

### T02. Trocar senha

Campos: senha atual, nova senha e repetição da nova [DIGITADO]. **Botão "Salvar nova senha".** A senha precisa ter **pelo menos 6 caracteres** e **não pode conter o login** (maiúscula ou minúscula não importa; Eduardo, 2026-11-18), sem outra exigência (pode ser só números) **[R017]**. Vale também na recuperação por e-mail e na senha definida pelo Admin.

### T03. Painel de pendências

O que aparece depende do perfil.

- **Barra de estoque:** total em kg e divisão entre Estoque Mega, RJ no Rio e RJ em Itu [CALC, a partir dos saldos dos lotes].
- **Minhas pendências:** lista clicável.
  - *Estoque Itu:* **SAs pendentes que estão segurando COP no RJ** (no topo), COPs em trânsito para receber, peças inteiras aguardando corte em Itu, SAs sem confirmação, entradas Mega a classificar.
  - *Operação RJ:* fila de corte por prazo, cortes aguardando SA de Itu, cortes com SA pronto fora de COP, COP aberto.
  - *Análise:* lotes com reserva vencendo, divergências com o Mega, exceções de tolerância da semana.
  - *Cadastro de SA (v3.27):* **SAs aguardando o código** (Pendente ou Preparado, de COP e do corte em Itu de material RJ; SA da carga não entra), do mais antigo ao mais novo, em alerta.
  - *Financeiro (v3.21):* **SAs aguardando o PREÇO/KG** (os de COP e os do corte em Itu de material RJ; SA da carga fica como veio), **só os com o código do SA já gravado** (Eduardo, 2026-12-02). Os já achados no Mega, em que só o R$/kg falta para o SA fechar e a NF liberar, vêm primeiro e deixam o card em alerta. Cada linha abre a T14 filtrada pelo COP.
- **Atrasos:** solicitações com a mesma regra da planilha atual: até 7 dias Normal, até 15 dias Atenção, acima disso Atrasado [CALC, data de envio × hoje].
- **Divergências com o Mega:** quantidade de códigos cuja soma dos lotes ITU/ITU difere do saldo do Mega acima de X kg [CALC + MEGA].
- **Última sincronização com o Mega:** data/hora e situação [SISTEMA].

**Pendência da peça inteira do RJ (v3.10, P30(1); v3.11, Eduardo, 2026-11-17; Estoque Itu e Admin):** card "Peças inteiras do RJ aguardando peso real (N)", com os dias desde o recebimento do COP em cada peça (atalho que abre a T13 com a peça sugerida; é um dos dois caminhos para a T13, que não está no menu desde a v3.14). Pendência com mais de 7 dias (T23) fica em **vermelho**, com o texto "bloqueando novas solicitações" (T07, [proposta, P33]). Não existe mais o card "SAs a corrigir no Mega": o SA não é corrigido (§2.2 passo 7).

### T04. Consultar estoque

Filtros (todos [DIGITADO]):

- estoque (Mega / RJ no Rio / RJ em Itu / todos);
- liga, **por "contém"** (Eduardo, 2026-11-17, teste manual): filtrar "A8" traz A8, A8 MOD e qualquer liga com "A8" no nome. É só busca: a regra de que MOD é material distinto (§1.4) não muda, e A8 e A8 MOD continuam em linhas separadas no "agrupado por liga × bitola". Maiúsculas e minúsculas não importam e o filtro também acha a linha pelas ligas equivalentes sem MOD (filtrar "H13" traz os lotes 1.2344, que estão na mesma linha, §1.4) [proposta, P38(a)]. Vale para **todo filtro de liga** do sistema (aba "RETO por origem", T08, T19);
- bitola (espessura, largura ou diâmetro, com faixa "de/até");
- formato (retangular / redondo / RETO);
- contêiner;
- código Mega (só encontra lote do Estoque Mega: o lote RJ não tem código, §1.4);
- "somente com saldo";
- "somente com reserva ou restrição";
- "somente origem não identificada".

**Visibilidade [P10]:** o perfil **Operação RJ** (Marcelo) vê **somente o estoque RJ no Rio**; o filtro "estoque" fica travado. Os demais perfis veem os três estoques.

**Material a chegar [P17]:** na visão *agrupado por liga × bitola*, uma coluna "A chegar (kg)" soma os pedidos abertos de T26 e abre a lista ao clicar.

**Modos de visão:** *por lote* (uma linha por lote), *agrupado por liga × bitola* (parecida com o Estoque Geral de hoje) e a aba ***RETO por origem*** (abaixo, entra na F1).

**Agrupado por liga × bitola (v3.7, §1.4; antes "agrupado por item"):** uma linha por material com a mesma identidade do §1.4 (liga, com 1.2344 = H13 e 1.2379 = D2, MOD separado; seção; comprimento informado ou múltiplo; escrita normalizada; P28), com Itu e RJ **na mesma linha**: kg do Estoque Mega, kg do RJ em Itu, kg do RJ no Rio, total, reservado e disponível; o(s) código(s) Mega de Itu dessa liga × bitola (vazio quando a linha é "só no RJ"); a marca "só no RJ" ou "só em Itu" quando só um lado tem saldo. Clicar na linha abre os lotes dela. Para o Operação RJ (P10) a linha mostra só o RJ no Rio.

| Coluna | Origem |
|---|---|
| Lote | [SISTEMA] |
| Contêiner | [LOTE] |
| Liga / bitola / descrição | [LOTE] → catálogo |
| Código Mega | [LOTE] → catálogo [MEGA], **só lote Estoque Mega**; lote RJ (no Rio e em Itu) mostra "—" (§1.4) |
| Estoque | [CALC] fiscal × físico |
| Saldo kg | [CALC] soma dos movimentos |
| Reservado kg | [CALC] solicitações enviadas + reservas |
| Disponível kg | [CALC] saldo − reservado |
| Origem | [CALC] contêiner/bitola raiz, para lotes SOBRA e RETO |
| R$/kg | [LOTE] R$/kg do precificador (T06) ou o "VALOR UNITÁRIO" da carga; lote filho, o do lote de origem [proposta, P41(e)]. Vazio se não houver (Eduardo, 2026-11-17: o inventário calcula o preço pela entrada) |
| Indicadores | Ícone de reserva/restrição, nota do Renato, origem não identificada, **clipe** quando o lote (ou a entrada, ou o contêiner) tem documento anexo (Eduardo, 2026-11-17) |

Botões:

- **"Exportar para Excel":** gera a lista filtrada; na visão por lote, com as colunas "R$/kg" e "Valor R$" (saldo × R$/kg, vazio sem R$/kg) e "Tem precificador" (sim/não), para o inventário (Eduardo, 2026-11-17).
- **"Fechamento mensal do RJ (Excel)"** [proposta, a validar com a Inês, P43]: ver T19 item 10; fica aqui enquanto o T19 não existe.
- **"Nova solicitação com este lote":** só para Estoque Itu; abre T07 com o lote preenchido.
- Clicar numa linha abre T05.

#### T04 aba "RETO por origem": quantos kg de RETO vieram de cada bitola e contêiner **[auditoria 06/11, decisão do Eduardo: entra na F1]**

É a pergunta que motivou o projeto. **Onde fica (P25, aceita em 10/11):** aba dentro da T04, ao lado de "por lote" e "agrupado por liga × bitola", porque reaproveita os filtros, a regra de visibilidade (P10) e o botão de exportar. O T19 completo (relatório 2, rastreio por OP e por contêiner, histórico no período) continua na F1.1.

**Quem acessa:** Estoque Itu, Análise e Admin veem Estoque Mega e RJ em Itu. **Operação RJ (Marcelo) vê só o RJ no Rio, com o filtro de estoque travado [P10]**; como no RJ no Rio não existe lote RETO (a sobra fica na linha do contêiner), a aba mostra "Nenhum RETO no RJ no Rio" e nunca mostra RETO de Itu.

**Filtros:** estoque (Mega / RJ em Itu / todos); liga (uma ou várias, cada uma por "contém", como no filtro de liga da T04, Eduardo, 2026-11-17); bitola de origem (de/até e texto, ex.: "45x610"); contêiner de origem; código Mega (só alcança RETO do Estoque Mega; RETO do RJ em Itu não tem código, §1.4); "somente com saldo" (ligado por padrão); "incluir sobras com bitola original (SOBRA)" (desligado por padrão: só RETO); "criado entre" (data do lote RETO).

**Linhas (agrupadas Liga → Bitola de origem → Contêiner de origem; clicar abre os lotes, e o lote abre a T05):**

| Coluna | Origem |
|---|---|
| Liga | [LOTE] → catálogo |
| Bitola de origem | [CALC] bitola do lote **raiz** da árvore de origem (RETO que nasce de RETO continua apontando para a raiz), ou a bitola lida do comentário da carga (§10.8) |
| Contêiner de origem | [CALC] contêiner do lote raiz; "não informado" quando só se sabe a bitola |
| Estoque | [CALC] Estoque Mega ou RJ em Itu |
| Nº de lotes | [CALC] |
| Saldo kg | [CALC] soma dos movimentos dos lotes RETO |
| Reservado / Disponível kg | [CALC], como na T04 |

**Três classes de origem, sempre separadas, nunca somadas dentro de uma bitola:** (1) *origem completa* (bitola e contêiner); (2) *só a bitola* (vindo dos comentários do Estoque Geral); (3) ***Sem origem*** (origem não identificada: RETO do Mega que veio da carga e RETO do RJ em Itu sem comentário). A classe 3 aparece em **linha própria por liga** ("Sem origem identificada"), abaixo das linhas com origem, e é a que o botão "Atribuir origem" (T05) vai reduzindo com o tempo.

**Totais:** subtotal por liga (com origem / só bitola / sem origem / total da liga) e total geral no rodapé, no formato "Com origem X kg · Só bitola Y kg · Sem origem Z kg · Total RETO W kg". O total geral é igual à soma dos saldos dos lotes tipo RETO nos filtros aplicados (é o número que deve bater com a T04 filtrada por formato RETO).

**Exportar para Excel:** duas abas, "Resumo" (as linhas agrupadas e os totais) e "Lotes" (um lote por linha: lote, estoque, liga, bitola e contêiner de origem, classe de origem, saldo, reservado, data de criação, nota). O cabeçalho do arquivo traz os filtros usados e a data/hora.

### T05. Detalhe do lote

Seções da tela:

1. **Cabeçalho:** lote, contêiner, liga, bitola, estoque, saldo, reservado, disponível, peso e peças iniciais, NF de entrada, data de entrada.
2. **Árvore de origem:** do lote original até os filhos (sobras e RETO), cada um com seu saldo.
3. **Movimentos:** data, tipo, kg (+/−), OP, COP, SA, usuário e justificativa, em ordem cronológica, com saldo acumulado.
4. **Reservas e restrições** vigentes.
5. **Notas:** comentários do Renato e de outros usuários.
6. **Entrada e documentos (Eduardo, 2026-11-17, DECISOES itens 5 e 7):** todos os dados da entrada do lote: NF (número, série, data de emissão, chave de acesso), data de entrada, emitente/fornecedor, nº do packing list, nº da DI/DUIMP, e do item: descrição como na NF, NCM, peças, peso líquido e peso bruto, comprimento, **R$/kg (precificador)** e observações (campos da T06; no lote do Estoque Mega, os da T15; no lote da carga, o que a planilha trouxe: contêiner, descrição, valor unitário como R$/kg, peças, peso de entrada, data de entrada, observações e histórico, §10.1), e a lista dos **documentos anexos** (NF, packing list, precificador do contêiner e outros: tipo, nome do arquivo, tamanho, data, quem anexou, botões "Abrir" e "Baixar"). Lote filho (sobra, RETO, peça inteira RJ em Itu) mostra a entrada e os documentos **do lote de origem**, com a marca "da origem L-000123" [proposta, P41(e)]. Detalhes dos anexos em "Documentos anexos" (depois da T06).

Botões:

- **"Adicionar nota"**: todos.
- **"Anexar documento"** (Eduardo, 2026-11-17): todos que veem o lote, por ora sem trava por perfil (ver "Documentos anexos", depois da T06).
- **"Completar dados da entrada"** [proposta, P42(d)]: corrige ou completa os dados da entrada que **não mexem no saldo** (série, chave, datas, emitente, packing list, DI, NCM, peso bruto, R$/kg, observações), com auditoria (antes e depois, T24); o que mexe no saldo ou na identidade do lote (contêiner, liga, bitola, peso líquido) continua só por estorno (T18). Mesmas pessoas do "Anexar documento".
- **"Adicionar reserva ou restrição"**: Estoque Itu e Análise; abre T17.
- **"Ajustar saldo"**: Estoque Itu; abre T18.
- **"Registrar corte em Itu"** (Eduardo, 2026-11-17, v3.14): só em lote **RJ em Itu** com saldo (peça inteira, sobra ou RETO), para Estoque Itu e Admin; atalho que abre a T13 com o lote já preenchido (falta só a OP). É, com o card do Painel (T03), o único caminho direto para a T13, que não está no menu.
- **"Imprimir ficha do lote"**: PDF com o resumo.

### T06. Registrar entrada de material no RJ (NF)

Quem usa: Marcelo. Objetivo: registrar o material que chega ao RJ e criar os lotes RJ/RJ.

**Entrada enriquecida (Eduardo, 2026-11-17, teste manual, DECISOES itens 5 e 7):** a T06 guarda tudo o que a **NF**, o **packing list** e a planilha de hoje (ESTOQUE 2026 e HISTORICO: contêiner, descrição, valor unitário, quantidade de chapas/barras, peso de entrada, data de entrada, observações e histórico, §10.1) trazem, mais o **precificador do contêiner** e os **documentos escaneados**, e tudo aparece no detalhe do lote (T05, seção "Entrada e documentos"), aberto de "Consultar estoque" (T04). Os campos novos são opcionais, salvo onde a tabela diz o contrário, para não travar a entrada quando um documento ainda não chegou [proposta, P42(c)]; o que faltar se completa depois no T05 ("Completar dados da entrada", "Anexar documento").

**Cabeçalho da entrada:**

| Campo | Origem | Regra |
|---|---|---|
| Nº da NF | [DIGITADO], obrigatório | Bloqueia se NF + fornecedor (+ série, quando informada) já tiver sido lançada (`NF_DUPLICADA`) |
| Série da NF | [DIGITADO], opcional [proposta, P42(a)] | — |
| Data de emissão da NF | [DIGITADO], obrigatório | Não pode ser futura |
| Data de entrada (chegada no RJ) | [SUGERIDO] hoje, editável | É a "DATA DE ENTRADA" do HISTORICO. Não pode ser futura; anterior à emissão → aviso cinza |
| Emitente / fornecedor | [DIGITADO], obrigatório, com lista dos já usados | Nome como na NF; CNPJ opcional [proposta, P42(a)] |
| Chave de acesso da NF-e | [DIGITADO], opcional [proposta, P42(a)] | 44 dígitos (`CHAVE_NFE_INVALIDA`, só aviso) |
| Contêiner | [DIGITADO], com lista dos já existentes, obrigatório | Se não existir, cria; se existir, adiciona itens ao contêiner |
| Nº do packing list | [DIGITADO], opcional | — |
| Nº da DI/DUIMP (importação) | [DIGITADO], opcional [proposta, P42(b)] | — |
| Observação da entrada | [DIGITADO], opcional | É a coluna "Observações" do HISTORICO; aparece no T05 de cada lote da entrada |
| Documentos anexos | "Anexar documento" | NF e packing list escaneados (imagem ou PDF) e o precificador do contêiner; ver "Documentos anexos", abaixo |

**Itens (uma linha por material; cada linha vira um lote):**

| Campo | Origem | Regra |
|---|---|---|
| Liga | [DIGITADO] lista do catálogo | — |
| Formato e bitola | [DIGITADO] | — |
| Descrição como na NF | [DIGITADO] | O sistema interpreta e sugere liga/bitola [SUGERIDO] |
| NCM | [DIGITADO], opcional [proposta, P42(c)]; [SUGERIDO] o NCM da última entrada do mesmo material (liga × bitola, §1.4) | 8 dígitos, pontos opcionais (`NCM_INVALIDO`) |
| Quantidade de barras/chapas | [DIGITADO] | Só informação [P11] |
| Peso líquido (kg) | [DIGITADO], obrigatório | Peso da NF/packing list; vira o saldo inicial do lote (movimento `ENTRADA`) |
| Peso bruto (kg) | [DIGITADO], opcional | Do packing list; só informação |
| Comprimento | [DIGITADO], opcional | Ex.: "2800–6000". O comprimento e o peso de cada barra ficam no packing list anexado, sem controle peça por peça [P14] |
| R$/kg (precificador) | [DIGITADO], opcional; pode ser completado depois no T05 | Custo do material deste contêiner, tirado do **precificador** (o que é exatamente o precificador e se o R$/kg é por item ou por contêiner: [proposta, P41(a) e (b)]: R$/kg **por item**, como o "VALOR UNITÁRIO" da ESTOQUE 2026). É o custo do lote (`lote.custo_kg`); usado no valor do estoque (T04, Excel) e no fechamento mensal do RJ (T19) |
| Observação do item | [DIGITADO], opcional | — |
| Peso teórico | [CALC] | Aviso cinza se diferir do peso informado em mais de 20 % (possível erro de digitação) |

Botões:

- **"Adicionar item".**
- **"Anexar documento"** (ver abaixo); no celular ou tablet, aceita tirar a foto do documento na hora.
- **"Salvar entrada":** cria um lote por linha (movimento `ENTRADA`), com os dados da entrada e os anexos ligados.
- **"Cancelar".**

Depois de salvar, o que mexe no saldo ou na identidade do lote (contêiner, liga, bitola, peso líquido) só pode ser corrigido por estorno (T18); o resto se completa no T05 ("Completar dados da entrada" [proposta, P42(d)] e "Anexar documento").

#### Documentos anexos (NF, packing list, precificador do contêiner) (Eduardo, 2026-11-17, teste manual, DECISOES item 5)

| O quê | Regra |
|---|---|
| Tipos | **NF de recebimento** (imagem ou PDF da NF escaneada; é o anexo que importa: o Marcelo importa quando a matéria-prima chega), **Packing list**, **Outro** (com descrição curta obrigatória). **O precificador não é anexo** (Eduardo, 2026-11-19, pendências item 7): quem faz é a Bruna, no Cadastro de SA (R$/kg, T14), quase na última etapa antes da NF. O R$/kg da entrada é o **valor unitário** do item |
| Arquivos aceitos | **PDF, JPG/JPEG e PNG** (escaneado ou foto do celular); no precificador, também **XLS/XLSX**, se ele for uma planilha [proposta, P41(c)]. Outro tipo bloqueia (`ANEXO_TIPO_NAO_ACEITO`) |
| Tamanho | Até **10 MB por arquivo** (`ANEXO_MAX_MB`, T23), vários arquivos por entrada, sem limite de quantidade [proposta, P41(c)]. Maior bloqueia (`ANEXO_GRANDE`): "O arquivo tem X MB; o limite é 10 MB. Escaneie com resolução menor ou divida o PDF." |
| A que fica ligado | **NF e packing list → à entrada** (aparecem em todos os lotes que ela criou). **Outro → ao lote** em que foi anexado. Lote filho mostra os da origem (Eduardo, 2026-11-19, P41(e)) |
| Onde se anexa | **T06** (na entrada, antes ou depois de salvar); **T15 "Criar lote"** (lote que vem do Mega: NF, packing list e precificador, ligados ao lote criado e, no precificador, ao contêiner); **T05 "Anexar documento"** em qualquer lote, inclusive os da carga e os já existentes |
| Onde aparece | **T05**, seção "Entrada e documentos" (lote filho mostra os do lote de origem, com a marca "da origem"); **T04**, ícone de clipe no lote que tem anexo e coluna "R$/kg" (no Excel por lote, também "Valor R$ = saldo × R$/kg"), para o **inventário** calcular o preço pela entrada (Eduardo, 2026-11-17); **fechamento mensal do RJ** (T19), coluna "tem precificador" |
| Quem anexa e apaga | **Por ora sem trava por perfil** (Eduardo, 2026-11-17): quem vê o lote pode anexar e apagar; a Operação RJ continua vendo só os lotes do RJ no Rio [P10]. **Apagar** pede justificativa e **não destrói o arquivo**: ele sai da lista, fica na auditoria (T24) e no backup, e o Admin pode restaurar [proposta, P41(d)] |
| Segurança | O arquivo só abre para usuário logado no sistema; nunca fica num endereço público |
| Backup | Os anexos **entram no backup** (diário e externo) junto com o banco, e voltam juntos na restauração (Eduardo, 2026-11-17) |

### T07. Pedir corte de material

Quem usa: Fabiano e Matheus. É um assistente em quatro passos e é a **única porta de entrada** para usar material numa OP (Eduardo, 2026-11-17, v3.14): com **lote do RJ no Rio**, termina no pedido para o RJ ("Enviar ao RJ"); com **lote em Itu** (RJ em Itu ou Estoque Mega), a mesma tela continua para o **lançamento do corte em Itu**, com os campos, as regras e o "Fazer no Mega" da T13 (ver "Modo Cortar em Itu", abaixo).

**Passo 1, OP:**

| Campo | Origem |
|---|---|
| Nº da OP | [DIGITADO] |
| Item (código e descrição) | [MEGA] pela OP |
| Cliente | [MEGA] pela OP |
| Situação da OP | [MEGA] (`ORD_ST_SITUACAO`). **Encerrada (EN) ou Cancelada (CA): bloqueia.** **Aberta (AB): aceita.** **Firme planejada (FP), Liberada (LB), Planejada (PL) ou Simulada (SI)**, ou seja, ainda não aberta no Mega: **só avisa** (`OP_NAO_ABERTA`, cinza) e deixa seguir, **em todas as telas** (T07, T13, T14). Decisão do Eduardo em 2026-11-03 **[R026]** |
| Quantidade da OP | [MEGA] |
| MP prevista na estrutura | [MEGA], só informativo. Você informou que geralmente não é a correta |
| Medida acabada (E × L × C ou Ø × C) | [SUGERIDO] da descrição do item no Mega, editável |
| Comprimento fixado / múltiplo do item | [LOTE] → catálogo (vem da coluna "COMPR. FIXADOS" do Estoque Geral, ex.: "MULT. 1820", "3110MM (MIN)"). Só informativo |
| Histórico desta OP | [CALC] solicitações e SAs já existentes. Amarelo se já houver |

**Passo 2, lote:** o sistema lista os **lotes compatíveis**: mesma liga **e a variação MOD dela** (Eduardo, 2026-11-19: "A8 tem que trazer o A8 MOD também, pois é só uma variação"; vale nos dois sentidos e para toda liga que tem normal e MOD, como CR8 e CR8MOD; a distinção continua: cada liga na sua linha da sugestão, a do MOD com o selo "variação MOD"; escolher o lote da variação só avisa, `LIGA_VARIACAO_MOD`; os dois sentidos e o aviso confirmados pelo Eduardo, pendências 19/11 item 6), bitola **estritamente maior que a peça em todas as medidas** (Eduardo, 2026-11-17: peça 45×600 não recebe lote 45×600, 46×601 serve; redondo: Ø do lote > Ø da peça; `BITOLA_MENOR_QUE_PECA`, §9; o comprimento também, quando o lote e a peça têm, `COMPRIMENTO_MENOR_QUE_PECA`; **faixa de comprimento** na descrição, como "9,5x300x2000-6000", vale pelo **maior** valor, porque o lote tem barras até esse comprimento (v3.40, Eduardo, 2026-12-30), e a revisão avisa quando a peça só cabe nas barras maiores, `COMPRIMENTO_EM_FAIXA`; lote RETO, sem medida, continua na lista com o aviso "RETO sem medida: confira se é maior que a peça.", propostas da COORDENAÇÃO seguidas pelo TÉCNICO, R072) e saldo disponível. A ordem é: menor sobremetal primeiro, depois o lote mais antigo. Para cada lote aparecem estoque, saldo disponível, % de sobremetal estimado e um ícone de reserva ou restrição. O usuário escolhe um lote.

**Sugestão por liga × bitola, em kg (Fabiano, 2026-11-10; regra de paridade do §1.4, Eduardo e Fabiano, 2026-11-11: o código Mega não entra no agrupamento).** Os lotes compatíveis são agrupados por **liga e bitola exatamente iguais** (§1.4: mesma liga, mesmo formato e mesmas medidas; 21x202, 21x203 e 21x204 são grupos diferentes, nunca se juntam; comprimento informado e múltiplo também separam, D2 Ø90 ≠ D2 Ø90X2425; escrita da medida normalizada; P28). Cada grupo mostra **Itu e RJ na mesma linha**: "Itu" (Estoque Mega, por código, e RJ em Itu, por contêiner ou "origem não identificada", com a divisão entre os dois) e "RJ no Rio" (por contêiner), com o saldo disponível de cada um, o total do grupo e, no topo, o **peso necessário** (peso previsto do passo 3) e a conta "necessário × disponível: falta X kg / sobra Y kg". Quando a mesma liga × bitola existe só em um estoque, o grupo mostra só esse. O código Mega aparece só nos lotes do Estoque Mega; o lote do RJ **não tem código** (§1.4) e, quando usado em Itu, passa pelo cadastro de SA e ganha o código do item da peça acabada (T14). Ligas equivalentes sem MOD (1.2344 = H13, 1.2379 = D2) ficam **no mesmo grupo**, sem "estou ciente" (**P28(1)**, atualiza a P18); A8 MOD e CR8MOD **não** entram no grupo de A8 e CR8. Lote de **múltiplo** só entra no grupo do mesmo múltiplo. **Escolha:** a decisão é de quem monta a solicitação, comparando o necessário com o estoque (nada é escolhido sozinho). Pode usar **um lote ou vários, inclusive de estoques diferentes** (exemplo do Fabiano: precisa de 120 kg, o RJ tem 100 e Itu tem 40 → pega os 100 do Rio e 20 de Itu). Como isso vira registro está em "Uso parcial de mais de um lote na mesma OP", abaixo. Para usar mais de um lote na mesma OP, com a mesma bitola ou bitolas diferentes, ele marca um segundo, como no caso da OP 90013 (21×202 do CH91XA e 21×203 do CH96XF). No modo **peça inteira**, o usuário pode informar o **comprimento da barra** (opcional) **[P14]**. Lotes de liga equivalente sem MOD (ex.: 1.2344 para H13) aparecem no mesmo grupo mostrando a liga do lote (P28(1)). Item de MP marcado como **"substituído por"** no catálogo mostra o aviso e sugere o substituto.

**Passo 3, corte:**

| Campo | Origem | Regra |
|---|---|---|
| Modo | [DIGITADO]: Cortar no RJ / Trazer peça inteira / Cortar em Itu (lote em Itu) | O modo depende do local físico do lote |
| Quantidade de peças | [SUGERIDO] da quantidade da OP | — |
| Sobremetal no comprimento (mm) | [SUGERIDO] 5 mm, editável | Padrão confirmado nas planilhas: 5 mm em 280 de 394 instruções |
| Sobremetal na largura (mm) | [SUGERIDO] 5 mm quando a peça sai de chapa larga; 0 quando usa a largura inteira da barra | Editável |
| **Dimensões brutas de corte (E × L × C ou Ø × C)** | [CALC] **espessura (ou Ø) = da bitola**; **largura = da bitola** se a peça usa a largura inteira, senão largura acabada + sobremetal; **comprimento = acabado + sobremetal**. Cada uma editável. **Regra da largura inteira [P24, confirmada em 2026-11-10]:** se `largura acabada + sobremetal ≥ largura da bitola`, o bruto usa a largura da bitola e o sobremetal de largura vira 0; senão, bruto = acabada + sobremetal | É o "bitola escolhida + sobremetal preenchido" do Matheus. Ex.: OP 90015, peça 23×65×165,2 de bitola 28×610 → bruto ≈ 28 × 70 × 170 |
| Comprimento de corte por peça (mm) | [CALC] = comprimento bruto | — |
| Instrução para o RJ | [SUGERIDO] "12 PEÇAS COM 255MM COMPRIMENTO" ou "TRAZER 01 PEÇA H13 70X610" | Mesmo texto usado hoje |
| Peso da peça acabada | [CALC] medida acabada × densidade da liga | Só referência para o sobremetal % |
| Peso previsto | [CALC] **dimensões brutas de corte** × quantidade × densidade | Base da regra de tolerância na pesagem: **5 %** no corte RJ (T10) e no corte de lote do Estoque Mega (T13); **8 %** na peça inteira vinda do RJ e no corte de lote RJ em Itu (T13), ver "Peso previsto do material que vem inteiro do RJ" no §2.2 **[P22(a)]**. Na **peça inteira**, é o peso que vai para a NF e o SA |
| Sobremetal % | [CALC] (previsto − peça acabada) / peça acabada | Acima de 20 %: amarelo, justificativa obrigatória |
| Prazo | [SUGERIDO] da data de entrega da OP [MEGA], editável | — |
| Comprimento da barra (peça inteira) | [DIGITADO], **opcional** **[P14]** | Só informação; vai para a instrução "TRAZER 01 PEÇA H13 45X610X3905" quando preenchido |
| Instrução de processo | [DIGITADO], com opções rápidas "Retificar espessura", "Retificar largura", "Peça bipartida", "Usar sobras". **Aceita várias opções ao mesmo tempo** (Eduardo, 2026-11-17, teste manual; ex.: "Retificar espessura" + "Retificar largura"), além do texto livre | Aparece na Fila RJ e na lista de corte impressa (hoje são notas do almoxarifado nas células), com todas as opções marcadas, na ordem da lista, seguidas do texto livre [proposta, P38(c)] |
| Observação | [DIGITADO] | — |

**OP e medida acabada nos passos 3 e 4 (v3.34, Eduardo, 2026-12-22):** no topo do Corte e da Revisão aparecem a OP, o item, a medida acabada, a liga, a quantidade da OP e o cliente, para conferir o material escolhido e definir o sobremetal. Em cada lote do passo 3: "Peça acabada 18 × 180 × 1080 → corte 22 × 185 × 1085 mm", o comprimento com que o RJ corta e "Este lote comporta até N peças". Na tabela da Revisão, a medida de corte com a acabada embaixo e os mm de sobremetal no comprimento.

**Passo 4, revisão:** resumo, painel de validações e campos de justificativa para cada item amarelo.

Botões:

- **"Salvar rascunho".**
- **"Enviar ao RJ":** a solicitação fica *Enviada* e reserva o peso previsto no lote. Marcelo é notificado.
- **Modo "Cortar em Itu" [R005; unificado com a T13 em 2026-11-17, decisão do Eduardo, v3.14]:** não cria solicitação nem reserva. Quando o lote escolhido está em Itu, os botões "Salvar rascunho" e "Enviar ao RJ" não aparecem e a **mesma tela continua para o lançamento do corte em Itu**, com a OP, o lote e o peso previsto já preenchidos: os campos da T13 (material usado, peças produzidas, consumo da OP, sobra, "a sobra mantém a bitola?", E × L da sobra e "Conferi a regra do RETO", perda de corte, reservas do lote), as mesmas validações (tolerância de 5 % ou 8 %, `SOMA_MAIOR_QUE_LOTE`, `PERDA_CORTE_ALTA`, regra do RETO), o resultado antes de gravar e o botão **"Confirmar"**, que grava os mesmos movimentos da T13 (`CONSUMO_OP`, `GERA_RETO`, `GERA_SOBRA`). Depois de confirmar: lote do **Estoque Mega** → quadro **"Fazer no Mega"** com "Copiar instrução"; lote **RJ em Itu** → linha na fila de SA (B2, T14). Nada muda nas regras nem nos dados: é a T13 dentro da T07 (o botão antigo "Registrar corte em Itu agora", que abria a T13 em outra tela, sai).

**Bloqueio por peso real pendente (Eduardo, 2026-11-17, P32(1): bloqueia; quem, desde quando e a mensagem: [proposta, P33]).** Quando existe pelo menos uma peça inteira do RJ com a pendência "Informar o peso real" (§2.2 passo 7) aberta há **mais de 14 dias** (`PENDENCIA_PESO_REAL_DIAS`, T23; era 7 até 2026-11-19), contados do **recebimento do COP** (T12):

- **"Enviar ao RJ" fica bloqueado para todos que criam solicitação** (Estoque Itu, Fabiano e Matheus, e Admin), porque a pendência é do estoque de Itu e não de uma pessoa. O Admin não libera (`PESO_REAL_PENDENTE`, §9). Vale também para a parte RJ do consumo misto.
- **Mensagem** (faixa vermelha no topo da T07, desde o passo 1, e de novo ao clicar "Enviar ao RJ"): "Há N peça(s) inteira(s) do RJ sem peso real há mais de 14 dias (ex.: OP 90010, H13 70×610, recebida em 03/11). Informe o peso real em Registrar corte em Itu para voltar a enviar solicitações." e o botão **"Informar peso real"**, que abre a T13 com a peça mais antiga sugerida (o mesmo atalho do card do Painel).
- **Continua liberado:** "Salvar rascunho", o modo "Cortar em Itu" (o lançamento do corte em Itu dentro da própria T07) e a T13 pelos atalhos, que é por onde a pendência se resolve, e todas as outras telas.
- **Antes do prazo:** com pendência de até 7 dias, a T07 mostra só aviso cinza: "N peça(s) inteira(s) do RJ aguardando peso real; a partir de DD/MM, novas solicitações ficam bloqueadas."
- **Peça que não vai mais ser cortada** (ex.: OP cancelada): o Estoque Itu ou o Admin usa **"Encerrar pendência"** no card do Painel, com justificativa (fica na auditoria).

**Uso parcial de mais de um lote na mesma OP: duas bitolas, em Itu, no RJ ou misto (Eduardo, 2026-11-17, teste manual, DECISOES itens 1, "consumir o lote inteiro" e "balanceamento de peças"; parte do "consumo nos dois estoques" do Fabiano, 2026-11-10, e da opção A da P26(1), Eduardo, 2026-11-11).** O que já existe e continua: no passo 2 o usuário pode marcar **mais de um lote para a mesma OP**, da mesma liga (ou equivalente sem MOD, §1.4), com **bitolas iguais ou diferentes** (ex. do teste manual: OP 100957, 4 peças de um lote H13 47×153 + 46 peças de um lote 1.2344 45×610), cada lote **estritamente maior que a peça** em todas as medidas (`BITOLA_MENOR_QUE_PECA`, lote a lote). Caso real da planilha: "14X123 … 13 PEÇAS / 14X130 … 29 PEÇAS" (`04_conferencia_planilhas_x_fluxo.md` §2.5). O modelo não muda: **uma solicitação = uma OP + um lote**, com um modo só, o do local do lote (`MODO_INCOMPATIVEL`); cada lote é uma **parte** da OP:

1. **Lotes do pedido:** vários lotes do **RJ no Rio** e, como hoje, **no máximo um lote em Itu** (RJ em Itu ou Estoque Mega) por pedido. Lote de Itu + lote do RJ = **consumo misto** (marca "consumo misto" e ordem da P38(b), abaixo).
2. **Balanceamento das peças (Eduardo, 2026-11-17):** a **soma das peças das partes tem de fechar a quantidade da OP**. Ao marcar mais de um lote, o sistema distribui sozinho: o lote **menor** (fim de lote) recebe as peças que comporta e o **maior** fica com o restante (ex.: OP de 50 → 1 no lote menor e 49 no maior, e não 50 + 1). O usuário pode editar as peças de qualquer parte; o **último lote se ajusta** para manter o total. **Soma acima da quantidade da OP: bloqueia** (`PECAS_ACIMA_OP`); **abaixo: aviso** "faltam X peças para a OP (Y de Z)" (`PECAS_ABAIXO_OP`, não bloqueia). Leituras do TÉCNICO [proposta, P39(c)]: a soma compara só o pedido atual (outra solicitação da mesma OP já gera `OP_DUPLICADA`); o aviso de "faltam" só sai quando as partes são de corte (em "Trazer peça inteira" a quantidade é de barras); sem a quantidade da OP (Mega fora do ar), na edição de rascunho e na troca de lote não compara; no consumo misto, a parte de Itu entra na soma. Detalhes que são proposta minha [proposta, P40(a)]: **nenhum lote recebe mais peças do que comporta, nem o maior nem o único (v3.34, item 4)**: se o material marcado não der para a OP, a tela diz "O material marcado só dá para 6 peças: escolha outro lote para as 2 que faltam" (não bloqueia: pode ir como pedido parcial) e, na lista, cada lote que não atende sozinho mostra "dá para 6 de 8 peças"; "menor" e "maior" = menos e mais kg disponíveis; "peças que comporta" = quantas peças cabem no disponível pelo **peso previsto por peça** daquele lote (no mínimo 1); com três ou mais lotes, cada lote menor recebe o que comporta, do menor para o maior, e o maior fica com o restante.
3. **Cada parte é calculada com a bitola do seu lote:** dimensões brutas de corte (espessura ou Ø daquele lote, regra da largura inteira com a largura daquele lote, comprimento acabado + sobremetal), **peso previsto da parte** = bruto da parte × peças da parte × densidade, sobremetal % e `SOBREMETAL_ACIMA_TOLERANCIA` por parte, instrução para o RJ e instrução de processo por parte. Medida acabada, prazo e observação são da OP. Exemplo fictício (H13, 7,85 kg/dm³): peça 13 × 120 × 300, 42 peças; parte 1: lote 14 × 123 / CH90XA, 13 peças, bruto 14 × 123 × 305 (120 + 5 ≥ 123: largura inteira), 53,6 kg, sobremetal 12,2 %; parte 2: lote 14 × 130 / CH90XB, 29 peças, bruto 14 × 125 × 305, 121,5 kg, sobremetal 14,0 %; total previsto da OP 175,1 kg.
4. **Só as peças que o lote comporta (v3.34, Eduardo, 2026-12-22; substitui, no "Cortar no RJ" com mais de 1 peça, a regra de 17/11 logo abaixo).** Peças que cabem = saldo do lote ÷ peso previsto por peça (já com o sobremetal), para baixo; muda se o sobremetal ou a medida bruta mudar. Pedir mais do que cabe **bloqueia** (`SALDO_INSUFICIENTE`: "O lote L-000123 tem 232,0 kg e comporta só 6 das 8 peças (34,2 kg por peça, já com o sobremetal). Use no máximo 6 deste lote e escolha outro lote para as 2 que faltam."). Motivo: OP de 8 peças num lote que dava 6 passava só com o aviso de lote inteiro, porque o saldo cobria o peso das 8 acabadas. **Continua valendo a regra de 17/11** (`CONSUMO_LOTE_INTEIRO`, só informa) para **1 peça** (fim de lote que não chega ao previsto, mas cobre a peça acabada) e para **"Trazer peça inteira"** (a quantidade é de barras). Na troca de lote (T08), lote que não comporta todas as peças da solicitação também bloqueia.
   **Consumir o lote menor por inteiro (Eduardo, 2026-11-17):** se o saldo disponível do lote menor é **menor que o peso previsto da parte dele** (ex.: saldo 41,5 kg × previsto 44,3 kg para 4 peças), o pedido **não bloqueia** mais por `SALDO_INSUFICIENTE`: vira **"estou ciente"** `CONSUMO_LOTE_INTEIRO` ("O lote L-000123 será consumido por inteiro: 41,5 kg"), e a parte **reserva o saldo todo** do lote; o restante da OP vem do outro lote. **Limite [proposta, P39(a)]:** continua **erro** (`SALDO_INSUFICIENTE`) se o saldo não cobrir nem o **peso da peça acabada** (sem sobremetal) das peças pedidas desse lote. A solicitação grava como peso previsto o **saldo do lote**, que é o que fica reservado e a base da tolerância do peso real no corte (T10). Vale também no pedido com **um lote só** (fim de lote) [leitura do TÉCNICO, proposta, P39(b)].
5. **Validação por parte:** todas as regras da T07 valem para cada lote (`BITOLA_MENOR_QUE_PECA`, `COMPRIMENTO_MENOR_QUE_PECA`, `SALDO_INSUFICIENTE` ou `CONSUMO_LOTE_INTEIRO`, `USA_SALDO_RESERVADO`, `DESTINACAO_n`, `LIGA_DIFERENTE` etc.), e a mensagem diz de qual parte é. MOD continua liga distinta (§1.4), mas desde a v3.20 (Eduardo, 2026-11-19) lote A8 MOD numa OP de A8 (e o contrário) só avisa (`LIGA_VARIACAO_MOD`); liga de outra família continua com o "estou ciente" de `LIGA_DIFERENTE`.
6. **O que é gravado (como hoje):** cada parte de lote do **RJ no Rio** é uma **solicitação** própria; "Enviar ao RJ" envia todas de uma vez e cada uma **reserva o peso previsto da sua parte** no seu lote (ou o saldo todo, item 4). A parte de lote **em Itu** é um **lançamento de corte em Itu** (conteúdo da T13), sem solicitação nem reserva, como o "Cortar em Itu" de hoje. **Ordem no consumo misto [proposta, P38(b)]:** primeiro "Enviar ao RJ" e, na sequência, a tela continua no lançamento da parte de Itu; se o corte em Itu ainda não foi feito, lança depois pela T07 (mesma OP, lote de Itu), sem `OP_DUPLICADA`, porque a OP está marcada como consumo misto. As partes gravadas no mesmo pedido não geram `OP_DUPLICADA` entre si; um lote acrescentado depois, num pedido novo, continua pedindo a justificativa do `OP_DUPLICADA` (como hoje).
7. **Cortes a fazer no RJ (T09), lista impressa e T08 [proposta, P40(b)]:** cada parte do RJ é um cartão e uma linha próprios, como hoje, com a marca **"OP dividida: 13 de 42 peças; outra parte: 14×130 / CH90XB, 29 pç (RJ)"**; a pesquisa pela OP traz todas as partes. Na T08 e no T19, a marca "OP dividida" lista as partes (bitola, contêiner, peças, estoque); no consumo misto continua "Itu x kg + RJ y kg". O Marcelo corta cada parte pela T10 como uma solicitação normal; "Usar outro lote / dividir" (T10) continua para o que o RJ muda no corte sem pedido prévio.
8. **COP e SA:** cada corte de parte do RJ é um item do COP (as partes podem ir no mesmo COP ou em COPs diferentes). O **código do SA é um só, o do item da peça acabada** (regra do código de SA, T14: a bitola não importa), e a fila de SA tem **uma linha por parte** (OP + lote, com o peso, as peças e o contêiner da parte), como já acontece ("Uma OP com dois lotes gera duas linhas com o mesmo código de SA"; nas planilhas, "SAs com mais de uma linha para a mesma OP" são comuns, `04_*` §2.5). A parte de lote **RJ em Itu** gera a sua linha pelo Caminho B2; a parte do **Estoque Mega** não tem SA (baixa na OP no Mega, pelo "Fazer no Mega").
9. **Cancelar, "Material insuficiente" ou "Trocar lote"** numa parte (T08, T09) mexem só naquela parte. `PESO_REAL_PENDENTE` bloqueia o envio de todas as partes do RJ.

**Opção B (não adotada):** uma única solicitação com uma linha por lote e o modo por linha, concluída só quando todas as linhas terminam. Mudaria o estado da solicitação e o COP; o Eduardo escolheu a opção A (P26(1)), e o uso parcial de 2026-11-17 continua nela.

### T08. Acompanhar pedidos de corte

Filtros: situação, OP, cliente, liga (por "contém", como na T04, Eduardo, 2026-11-17), contêiner, período, "somente atrasadas".

Colunas: data, OP, item, cliente, MP/bitola, contêiner, modo, quantidade, peso previsto, peso real, prazo, situação com a cor do atraso, COP.

Botões:

- **"Nova solicitação".**
- **"Exportar".**
- Na linha: **"Abrir"**, **"Cancelar"** (só antes do corte) e **"Duplicar"** (cria outra solicitação parecida, útil para OPs do mesmo item).
- **"Trocar lote"** e **"Cancelar"** para solicitação em *Material insuficiente* **[R003]**.
- **"Encerrar com saldo pendente"** para solicitação *Parcial*: só Estoque Itu, com justificativa; libera a reserva do restante **[R004]**.
- **"Trocar OP"** **[R007]**: só Estoque Itu, com justificativa. Pode ser usado até o SA ser confirmado no Mega. Troca OP, item e cliente da solicitação e da linha de SA pendente; o COP e os movimentos de lote não mudam (a OP nova passa a aparecer neles). Depois do SA confirmado, a troca continua possível, mas gera o aviso "ajustar o SA no Mega" e fica no relatório de exceções. Casos reais: "90016 deveria ter pedido material A8 comum… anexamos essas outras 20 peças na OP 90017".

### T09. Cortes a fazer no RJ

Quem usa: Marcelo. É a lista das solicitações *Enviadas* e *Parciais*, ordenada por prazo, com a cor de atraso. Ela funciona bem no tablet ou no celular.

Colunas: OP, item, cliente, MP, contêiner, instrução de corte, quantidade, prazo, dias em aberto.

**Pesquisa e cartões que expandem (Eduardo, 2026-11-17, teste manual):**

- **Campo de pesquisa** no topo, que filtra a lista enquanto se digita, por "contém", em OP, item, cliente, MP (liga e bitola), contêiner e instrução [proposta, P38(d)]. A ordem por prazo continua.
- Cada solicitação é um **cartão compacto** que **expande ao clicar** e mostra o resto das informações e os botões da linha. O que fica visível no cartão fechado é do FRONTEND (`docs/ux/`); sugestão: OP, MP e contêiner, quantidade, prazo com a cor de atraso e a marca "peça inteira".
- A pesquisa não muda a lista impressa pelos botões (v3.25): "Imprimir lista completa" imprime **todas** as solicitações da fila, na ordem da tela, mesmo com pesquisa aplicada (a tela avisa); "Imprimir OP" imprime só a OP do cartão. Imprimir pelo navegador (Ctrl+P) sai com o que está na tela (com a pesquisa aplicada, se houver) [proposta, P38(d)].

Botões:

- **"Registrar corte"**: abre T10.
- **"Material insuficiente"**: marca a solicitação, notifica o Fabiano e exige observação (caso "MAT. INSUFICIENTE" da planilha).
- **Impressão da lista inteira ou por OP (v3.25, Eduardo, 2026-11-25):** botão **"Imprimir lista completa"** logo acima dos cartões (no lugar do "Imprimir lista de corte" do cabeçalho) e botão **"Imprimir OP"** em cada cartão, à vista sem abrir o cartão. Os dois usam a mesma folha descrita abaixo; na impressão por OP o título traz "OP nº" e entram **todas as partes da OP** que estão na fila (OP dividida em mais de um lote), com o total estimado só delas.
- **"Imprimir selecionadas" (v3.32, pedido do RJ, 2026-12-15):** caixa à esquerda de cada cartão (no celular, junto dos botões, com o texto "Selecionar") para marcar as OPs, e botão **"Imprimir selecionadas (n)"** ao lado de "Imprimir lista completa", que imprime só as marcadas, na ordem da tela; o título traz as OPs (mais de seis viram "n OPs selecionadas"). Com nada marcado, o botão fica desligado; "Limpar seleção" desmarca todas. A marca é só da tela: não grava nada.
- **Saldo em estoque na folha (v3.32, pedido do RJ, 2026-12-15):** a coluna "material e contêiner" traz o **saldo do lote** e o título traz "Saldo em estoque: material · contêiner: X kg" de cada lote da folha, quando são até três (impressão de uma OP ou de poucas). O cartão aberto mostra "Saldo do lote".
- **"Em processo" (v3.28, Eduardo, 2026-12-08):** caixa em cada cartão, à vista sem abrir, para o RJ (Operação RJ e Admin) marcar o que já passou para a produção; desmarca do mesmo jeito, sem justificativa. É só um controle do RJ: não muda a situação, a reserva nem a lista impressa. **Pendente** (sem a marca) fica em negrito, fundo branco e borda escura; **em processo** fica cinza, sem negrito; o topo conta os dois. A *Parcial* já está em produção: aparece como em processo e não tem a caixa (desenho do Eduardo). Itu vê a marca, sem mudar. Lote ou OP trocados por Itu voltam para pendente, porque a produção está com o dado antigo [proposta]. A recarga das planilhas mantém a marca quando OP, material, contêiner e peças continuam iguais.
- **"Imprimir lista de corte"** (**F1**, decisão de 04/11: o RJ trabalha com a lista impressa) **[R037]**: folha A4 deitada, sem menu, na mesma ordem da tela (por prazo). Colunas: **OP**; **material e contêiner**; **instrução de corte** (com a instrução de processo e a marca "peça inteira"); **quantidade** (ou "faltam X de Y" na parcial); **prazo**; **dias em aberto** (com "!" se atrasada); **item e cliente**; **peso estimado (kg)**; e duas colunas **em branco, "Peças cortadas" e "Peso real (kg)"**, para o operador anotar à mão na máquina. Depois, o Marcelo passa as anotações para o T10. **Lista mais limpa e com o peso estimado (Eduardo, 2026-11-17, teste manual, DECISOES itens 2 e 3; feito pelo FRONTEND):** só a tabela, **sem o cabeçalho e o rodapé do navegador**, título de uma linha (com a quantidade de itens, o total estimado e a pesquisa aplicada), bem enquadrada no A4 deitado e sem quebrar uma linha entre duas páginas; coluna **"Peso estimado (kg)"** = peso previsto (bruto + sobremetal) do que falta cortar (na parcial, proporcional às peças que faltam) e **total estimado** no fim. O cartão da tela também mostra o peso estimado.

### T10. Registrar corte (RJ)

| Campo | Origem | Regra |
|---|---|---|
| Dados da solicitação | [SISTEMA] da solicitação | Só leitura |
| Lote usado | [LOTE] da solicitação; pode ser trocado ou dividido pelo botão abaixo | Nas planilhas, 14 % dos consumos saíram de contêiner diferente do pedido |
| Comprimento da barra (peça inteira) | [DIGITADO], opcional **[P14]** | — |
| Peças cortadas | [DIGITADO] | Aviso se for maior que o solicitado; menor deixa a solicitação parcial |
| Peso real (kg) | [DIGITADO], balança. Peça inteira: peso da barra inteira | Corte: acima de 5 % do bruto previsto, justificativa obrigatória; abaixo de 20 %, aviso. Peça inteira: bloqueia se for maior que o saldo do lote; aviso `BARRA_MAIS_LEVE_QUE_PECA` (não bloqueia) se pesar menos que o previsto da peça (P26(2a), Eduardo, 2026-11-11); a tolerância de 8 % é aplicada na T13 (§2.2) |
| Data do corte | [SISTEMA] hoje, editável para até 7 dias atrás | — |
| Observação | [DIGITADO] | — |

Botões:

- **"Usar outro lote / dividir"**: adiciona linhas com outro lote (mesma liga, bitola que comporte a peça), cada uma com peças e peso. Exige justificativa e notifica o Fabiano. Cada lote gera a sua linha de SA, como já acontece na planilha (ex.: "CH96XF - 16 PEÇAS 630,5KG / CH91XA - 4 PEÇAS 156,5KG").
- **"Confirmar corte"**: movimento `SAIDA_CORTE_RJ` em cada lote usado, com o peso real negativo e a reserva liberada. A solicitação fica *Cortada* e aparece em "Adicionar cortes prontos" no COP.
- **"Voltar".**

**Sobra no RJ e regra do RETO:** a T10 não lança sobra; no RJ no Rio a sobra fica na linha do contêiner e não existe lote RETO (T04). Por isso a regra do RETO (Eduardo, 2026-11-17, descrita na T13) não muda esta tela; se um dia a T10 passar a lançar sobra, a mesma regra vale [proposta, P35(a)].

### T11. Montar envio para Itu (COP)

**Lista de COPs:** número, data, situação, quantidade de itens, peso total e NF.

**Tela do COP aberto:**

| Campo | Origem |
|---|---|
| Nº do COP | [SUGERIDO] próximo número da sequência (último importado foi 600), editável |
| Itens | [DIGITADO] marcando os cortes prontos (inclusive peças inteiras separadas) que ainda não estão em COP |
| SA de cada item | [SISTEMA] situação do SA em Itu (pendente / pronto) e o código. Visível depois de fechar o COP |
| R$/kg e valor precificador de cada item | [SISTEMA] o R$/kg digitado na T14 e o valor precificador (R$/kg × peso ÷ quantidade), ao lado do SA confirmado; "falta R$/kg" enquanto não houver (Eduardo, 2026-11-18) |
| Peso total | [CALC] |
| NF de transferência | [DIGITADO] **uma vez no COP**, e copiada para todos os itens. **Emitente: só Fio Certo** (Eduardo, 2026-11-17, teste manual: saem "Médio Vale" e "outros" das opções; o histórico da carga continua com o emitente que veio das planilhas, §10.4). Esse é o caso comum: 27 de 38 COPs de 2026 tiveram uma única NF. Exceção: botão "NF diferente para itens selecionados"; uma mesma NF também pode ser usada em dois COPs seguidos (3 casos em 2026). Fica gravada em cada linha de SA. Equivale à coluna "NF FIOCERTO/MEDIO VALE" da planilha de SA |
| Data de envio | [SISTEMA] ao enviar |

Botões:

- **"Novo COP".**
- **"Adicionar cortes prontos".**
- **"Remover item".**
- **"Fechar COP":** fecha a lista. Os itens entram na fila de SA de Itu e o Fabiano é notificado **[P13]**.
- **"Informar NF" (Eduardo, 2026-11-18):** só libera quando **todos os itens** (ou todos os selecionados, na "NF diferente para itens selecionados") têm o **SA confirmado** e o **R$/kg do precificador** preenchido na T14, porque a NF de transferência é emitida com esses dados. Antes disso o botão fica inativo com o motivo ("faltam N SA(s) e N R$/kg") e a API recusa (`PRECIFICADOR_PENDENTE` / `SA_PENDENTE`, §9). O COP só passa a *Aguardando NF* (e o Marcelo só recebe o aviso "Informe a NF e envie") quando as duas coisas estão completas.
- **"Enviar":** só fica ativo quando todos os itens têm SA pronto, o R$/kg preenchido e a NF está informada. Os itens ficam *Em trânsito* e o Fabiano é notificado.
- **"Imprimir romaneio":** PDF com OP, item, MP, contêiner, peças e peso.
- **"Reabrir COP":** só enquanto nenhum item tiver SA confirmado; exige justificativa.
- **"Editar" item (v3.24, Eduardo, 2026-11-25: "ao lado do botão de remover, a opção de editar a OP"):** no COP **aberto**, para quem monta o COP (Operação RJ e Admin), ao lado de "Remover". Corrige **OP**, **peças** e **peso real** do corte; motivo opcional; mostra o que muda antes de gravar. A **OP** é conferida no Mega como no pedido (inexistente ou encerrada bloqueia; OP que já tem pedido ou SA pede "estou ciente") e muda na **solicitação inteira** (cliente, item e pedido vêm do Mega; linhas de SA de outros cortes dela também, com aviso se algum SA já foi confirmado), como o "Trocar OP" de Itu. **Peças e peso** mudam o corte: a diferença de peso vira **ajuste de inventário no lote** ligado ao corte (não pode passar do saldo; não se estorna à parte: para desfazer, edita de novo), o peso é conferido com a tolerância do previsto como no registro do corte e, com menos peças, a solicitação volta a parcial e à fila do RJ. O Estoque Itu é avisado (`CORTE_CORRIGIDO`); auditoria `COP_ITEM_EDITADO`. Lote ou contêiner errado: "Remover", estornar o corte e registrar de novo. COP fechado: "Reabrir COP" antes.
- **"Excluir COP" (v3.23, Eduardo, 2026-11-25: "pode ser pelo usuário que abriu"):** só **quem abriu o COP** e o **Admin** (COP da carga, sem autor, só o Admin). Vale para o COP **aberto** ou **fechado e ainda não enviado**, enquanto **nenhum SA dele estiver confirmado** (a mesma regra do "Reabrir"; com SA confirmado, a NF pode já ter sido emitida). Pede só a confirmação (motivo opcional). Os cortes do COP voltam para "cortes prontos" (podem entrar em outro COP), as linhas de SA ainda não confirmadas são apagadas e a solicitação volta à situação de antes do COP. Não mexe em saldo. O Estoque Itu é avisado quando o COP já estava fechado. O número do COP fica livre. Fica na auditoria (`COP_EXCLUIDO`, com os itens). COP enviado ou recebido não pode ser excluído: o material já saiu do RJ.

### T12. Receber material do RJ

Quem usa: Fabiano e Matheus. A tela mostra os COPs *Em trânsito*. Ao abrir um, aparece a lista de itens com uma caixa de conferência por linha.

| Campo por item | Origem | Regra |
|---|---|---|
| OP, MP, contêiner, peças, peso enviado | [SISTEMA] do COP | — |
| Código do SA | [SISTEMA] o código informado na T14 e a situação do SA de cada item (Eduardo, 2026-11-17, teste manual, DECISOES item 4; feito pelo FRONTEND) | O COP só chega aqui depois de fechado e com SA pronto em todos os itens (T11); a Amanda gera o SA no Mega e informa o código, e o Fabiano vê o código de cada item ao confirmar o recebimento |
| Recebido | [DIGITADO] caixa de seleção | — |
| Peso conferido em Itu (kg) | [DIGITADO], opcional | Se diferir do enviado em mais de 2 %, amarelo com justificativa. É registrado como divergência de transporte |

Botões:

- **"Confirmar recebimento"** (dos itens marcados).
- **"Registrar divergência"** **[R006]**: campos tipo (faltando / danificado / peso diferente), peças, kg e observação [DIGITADO]. Notifica o Marcelo.

Regras **[R006]**: item **não marcado** continua *Em trânsito* e o COP fica *Recebido parcial*. Item **faltando** continua *Em trânsito* até chegar ou até virar estorno com justificativa. A divergência de peso acima de 2 % **não bloqueia**: o item é recebido com justificativa e entra no relatório de exceções.

Efeitos:

- **Peça cortada:** fica *Concluída* (o SA já foi feito antes do envio).
- **Peça inteira:** o sistema cria o **lote RJ em Itu**, filho do lote de origem, com o peso recebido (movimento `RECEBIMENTO_ITU`). A solicitação fica *Aguardando corte em Itu*.

### T13. Registrar corte em Itu (consumo, sobra e RETO)

Quem usa: Fabiano e Matheus. Vale para lotes **RJ em Itu** (peças inteiras e sobras) e **Estoque Mega**.

**Onde aparece (Eduardo, 2026-11-17, v3.14):** a T13 **não tem item no menu**. O conteúdo desta tela é usado em dois lugares: (1) como **continuação da T07** quando o lote escolhido está em Itu (caminho normal, com OP, lote e peso previsto já preenchidos); (2) como tela própria, aberta só pelos **atalhos** do Painel (T03, card "Peças inteiras do RJ aguardando peso real", e o botão "Informar peso real" da T07 bloqueada), com a OP e a peça sugeridas, e do **detalhe do lote ou sobra RJ em Itu** (T05, "Registrar corte em Itu"), com o lote preenchido. Campos, regras, validações e movimentos são os mesmos nos dois lugares.

| Campo | Origem | Regra |
|---|---|---|
| OP | [DIGITADO] → item e cliente [MEGA] | Mesmas validações de T07 |
| Lote | [DIGITADO] ou [SUGERIDO] (peça inteira recebida para a OP) | — |
| Peso do lote antes | [CALC] saldo atual | — |
| Peso do material usado | [DIGITADO], **opcional**; padrão = saldo do lote **[R024]** | Para lote grande (ex.: 5 t de um código Mega), informa só o peso da barra ou pedaço que foi para a serra, senão a perda não fecha |
| Peças produzidas | [DIGITADO] | — |
| Consumo da OP (kg) | [DIGITADO], balança, **opcional** (Eduardo, 2026-12-02): em branco, vale o **peso previsto** (a tela avisa "Em branco, baixa o peso previsto (X kg)" e a prévia diz "Consumo da OP sem pesagem: vale o peso previsto"); sem peso previsto continua obrigatório (`CONSUMO_OBRIGATORIO`) | Tolerância sobre o peso previsto (bitola + sobremetal): **5 %** em lote do Estoque Mega; **8 %** em lote RJ em Itu e em peça inteira vinda do RJ **[P22(a)]**. Acima → `EXCESSO_TOLERANCIA`, justificativa (ex.: desvio de serra, espessura da barra maior que a cadastrada). A mensagem diz o limite usado: "X kg está Y % acima do previsto (limite de 8 % para material do RJ)". |
| Sobra (kg) | [DIGITADO], balança | 0 se não houver |
| A sobra mantém a bitola original? | [DIGITADO] Sim / Não | Não → passa pela **regra do RETO** (abaixo): dentro da regra, cria lote RETO; fora, lote novo com a medida nova [proposta, P35(c)] |
| Espessura (E) e largura (L) da sobra (mm) | [DIGITADO] quando a sobra não mantém a bitola [proposta, P35(b)] | Placa/blooming (todo material retangular): o sistema aplica a regra do RETO e mostra o resultado; a espessura já vem a da matéria-prima inicial (ex.: 45×600 cortada para 45×190 → RETO; 55×600 para 55×240 → RETO). **Redondo nunca sai da bitola**: o corte é perpendicular e não muda o Ø, a sobra fica no lote (Eduardo, 2026-11-19, pendências item 2) |
| Conferi a regra do RETO | [DIGITADO] caixa de seleção, obrigatória quando a sobra não mantém a bitola [proposta, P35(b)] | Sem marcar, não confirma |
| Perda de corte | [CALC] material usado − consumo − sobra | Amarelo ("estou ciente" com justificativa) se passar de **6 % do peso do material usado** (`PERDA_CORTE_MAX_PCT`, T23). Decisão do Eduardo, 2026-11-04 **[R024]**. Ex.: barra de 1.288 kg → até 77,3 kg de perda é normal |
| Reservas/restrições do lote | [LOTE] | Amarelo, exige "estou ciente" |

**Regra do RETO para sobra de placa/blooming (Eduardo, 2026-11-17, observações ao fluxo):** pela **espessura E** e pela **largura L** da sobra:

- **E ≤ 50 mm** (`RETO_ESP_LIMITE`) e **L < 200 mm** (`RETO_LARG_MAX_ATE_LIMITE`) → pode ir para RETO;
- **E > 50 mm** e **L < 250 mm** (`RETO_LARG_MAX_ACIMA`) → pode ir para RETO;
- **largura igual ou acima do limite** (200 mm até 50 mm de espessura; 250 mm acima) → **não vai para RETO**.

Ex. fictício: sobra 40×180 → RETO; 40×200 → não; 60×240 → RETO; 60×250 → não. Ao lançar a sobra, o sistema **mostra a regra** com o resultado para a E × L informada, e o operador **confirma que validou** ("Conferi a regra do RETO"). Os três limites são parâmetros na T23. Detalhes em aberto, com as propostas: [proposta, P35] (a) vale **em todo lançamento de sobra**, em Itu (lote do Estoque Mega e RJ em Itu) e no RJ: hoje só a T13 lança sobra; no RJ no Rio a sobra fica na linha do contêiner e não existe RETO (T04), então a T10 não muda; se um dia a T10 lançar sobra, a mesma regra vale; (b) o operador informa E e L da sobra e marca "conferi a regra"; dentro da regra, a sobra vai para RETO, como hoje; (c) sobra que **não vai para RETO e não está mais na bitola** vira **lote novo com a medida nova** (E × L da sobra, mesma liga e contêiner), **filho do lote de origem** (movimento `GERA_SOBRA`), no mesmo estoque (Estoque Mega ou RJ em Itu); no lote do Estoque Mega, o quadro "Fazer no Mega" não traz transferência para código RETO; (d) no **redondo** a regra não se aplica: o operador escolhe se vai para RETO.

O sistema mostra o resultado antes de gravar. Exemplo: "Lote L-000451 passa de 1.288,0 kg para 0 kg. Novo lote RETO L-000452 com 446,0 kg, origem H13 70×610 / CH92XB."

Botões:

- **"Confirmar"**: grava os movimentos `CONSUMO_OP`, `GERA_RETO` e `GERA_SOBRA`.
- **"Cancelar".**

Para lote **fiscal RJ** (RJ em Itu, inclusive RETO), ao confirmar, o sistema cria a linha na **fila de SA** com o consumo pesado, a bitola (ou "RETO") e o contêiner de origem (Caminho B2, §2.2b), com os dados informados pelo Fabiano (P27(a)). **Peça inteira cujo SA já foi feito com o previsto (Eduardo, 2026-11-11, P27; muda a P26(2b)):** o consumo pesado **substitui** o previsto, também acima de 8 % (com a justificativa do `EXCESSO_TOLERANCIA`); o sistema liga o consumo ao SA já feito, que **não muda** (o SA e a NF ficam com o previsto e o código de SA é o mesmo; não há correção no Mega, Eduardo, 2026-11-17, §2.2 passo 7); o peso real só ajusta o estoque: o **peso real é o consumo da OP (peso da peça cortada)**, o sistema o subtrai do peso recebido do RJ e o lote RJ em Itu fica com o resto (Eduardo, 2026-11-17; §2.2 passo 6). Lançar esta T13 resolve a pendência "Informar o peso real" (e libera a T07, se ela estava bloqueando). Novo corte da mesma barra para a mesma OP, ou sobra/RETO para outra OP: **SA normal** (P27(a) e (b)).

Lote **RJ em Itu** (inclusive RETO) **não tem código do Mega** (§1.4): não aparece o quadro "Fazer no Mega" e o RETO que nasce dele é lote RETO RJ em Itu, sem transferência para código RETO no Mega; a saída fiscal é só pelo SA (B2).

Para lote Mega, depois de confirmar, aparece um quadro **"Fazer no Mega"** com a baixa na OP (**consumo + perda de corte**, para o saldo do Mega bater com o lote **[R024]**) e a transferência para RETO já descritas, e o botão **"Copiar instrução"**.

### T14. Cadastro de SA (semiacabado)

**Vista por COP (Eduardo, 2026-11-18, teste manual):** a fila é **agrupada por COP**, porque um COP tem várias OPs: um cabeçalho por COP (número, situação, itens, quantos SAs confirmados e quantos R$/kg preenchidos) com as OPs dele embaixo; as linhas de corte em Itu (B2), que não têm COP, ficam num grupo "Corte em Itu (sem COP)". O **filtro é pelo número do COP** (substitui o filtro por OP; o link "SA a fazer" do aviso do COP fechado já abre filtrado pelo COP).

**O SA só fecha com o precificador (Eduardo, 2026-11-19):** a linha só passa a **Confirmado** (SA fechado) quando o Mega tem a carga do SA (regra de confirmação abaixo) **e** o R$/kg do precificador está gravado (maior que zero). Achada no Mega sem o R$/kg, a linha fica em "Aguardando Mega" com a etiqueta **"Falta o precificador"** e fecha sozinha quando o R$/kg for gravado, sem ler o Mega de novo. Depois de fechada, o R$/kg pode ser corrigido, mas não apagado. A solicitação só fica "SA pronto" e o COP só chega a "Aguardando NF" com o SA fechado. SA da carga (histórico) fica como veio. A ferramenta de teste "Confirmar SA (teste)" (contrato §7.1) segue a mesma regra.

**Layout (Eduardo, 2026-11-19, "o código do SA fica escondido; o precificador só aparece como FALTA no fim da coluna"):** um **cartão por OP** dentro do grupo do COP: à esquerda, OP, cliente, item, material, contêiner, peso e peças, pedido, data, NF e a situação (com o que falta); à direita, **dois campos sempre à mostra, com nome**: **"Código do SA"** (campo + "Gravar"; vem preenchido com o código sugerido, marcado "sugerido"; com pendência — troca do sugerido, inativo, não achado no Mega — abre a janela de "estou ciente") e **"R$/kg do precificador — obrigatório"** (campo + "Gravar", com o valor por peça calculado). Campo que ainda falta para o SA fechar fica com borda amarela tracejada. Quem não pode alterar vê os mesmos campos só como texto. "Dados do SA" (descrição, NCM, ICMS, IPI, pedido) continua numa janela, para o Estoque Itu. No cabeçalho do COP: "SA fechado X de N" e "Precificador X de N". No celular, os dois campos descem para baixo dos dados da peça.

**Contêiner do SA (v3.32, pedido da Bruna, 2026-12-15: ela precisa dele para achar o custo/kg):** vem do lote cortado ou, se ele não tiver, do primeiro lote de origem que tiver. Lote da carga sem origem identificada (RJ em Itu, RETO) não tem contêiner: o cartão mostra **"não identificado · lote L-…"** e, quando o Estoque Itu informa o contêiner no lote ("Atribuir origem", T05), os SAs desse lote que estavam sem contêiner passam a ter; SA já exportado fica marcado como alterado.

**Fila:** uma linha por OP + lote, com situação (Pendente / Preparado / Aguardando Mega / Confirmado; a situação "Corrigir no Mega" da v3.10 **saiu**: o SA da peça inteira não é corrigido, Eduardo, 2026-11-17). As linhas nascem de: **COP fechado** pelo RJ (T11; os dados do SA vêm do COP **[P13]**), **corte em Itu de lote fiscal RJ** (T13, dados do Fabiano, P27(a)). O SA de peça inteira **não gera linha nova nem muda** quando a peça é pesada em Itu: o peso real só ajusta o estoque (§2.2 passo 7). A fila mostra no topo os COPs que estão **aguardando SA** para serem enviados.

**R$/kg do precificador (v3.21, Eduardo, 2026-11-23):** quem grava é a **Bruna, perfil Financeiro**, que na T14 só altera o campo "R$/kg do precificador" (os outros campos ela vê como texto). **Só a Bruna e o Admin gravam o PREÇO/KG (v3.27, Eduardo, 2026-12-07);** o Estoque Itu, a Análise e a Amanda veem o valor como texto. Vale também para o SA da carga.

**Quem faz o quê (Eduardo, 2026-11-17, observações ao fluxo):** o **Fabiano pede** o SA (confere o pedido, "Marcar como preparado", "Exportar pedidos selecionados"); **quem cadastra o SA no Mega é a Amanda** (cadastro novo ou carga de saldo). **Quem informa o código do SA no sistema** ("Informar código do SA") depois do cadastro: **a Amanda, com usuário próprio** (Eduardo, 2026-11-17, DECISOES item 4: "o pessoal de SA (Amanda) gera e informa o código"; responde a P36(a)); o código aparece na T12 em cada item do COP; perfil: **Cadastro de SA** (v3.27, Eduardo, 2026-12-07; responde a P36(b)). **Só a Amanda e o Admin gravam o código**; o Estoque Itu e a Análise deixam de poder. Gravar o código é o que valida o SA: só então o PREÇO/KG libera para a Bruna e ela recebe o aviso. O Estoque Itu continua com "Dados do SA", "Marcar como preparado", exportar e "Verificar no Mega".

**Pedido de SA**, com os mesmos campos da planilha atual:

| Campo | Origem |
|---|---|
| Data | [SISTEMA] |
| OP | [SISTEMA] da solicitação |
| Cliente | [MEGA] pela OP |
| Código do item | [MEGA] pela OP |
| Material | [LOTE] liga |
| Dimensão | [LOTE] bitola, ou "RETO" se o lote for RETO |
| Origem (contêiner) | [LOTE] |
| Quantidade | [SISTEMA] peças cortadas/produzidas |
| Peso | [CALC] peso previsto (bitola + sobremetal) para peça inteira no envio, ou peso real do corte para corte no RJ [P03]. Na peça inteira, o SA **fica com o previsto** (o mesmo da NF) também depois da pesagem em Itu; o peso real só ajusta o estoque (Eduardo, 2026-11-17). Corte em Itu de lote RJ em Itu (B2): peso pesado |
| PREÇO/KG (era "R$/kg do precificador"; nome na tela desde 2026-12-02, Eduardo) | [DIGITADO], manual, **obrigatório para o SA fechar** (Eduardo, 2026-11-19) e, por isso, **antes da NF de transferência** (Eduardo, 2026-11-18; muda a [P16], que era opcional). É o **CUSTO/KG** da planilha "Listagem para faturamento", preenchido pela Bruna (Financeiro); o sistema não calcula. **Só pode ser gravado depois do código do SA** (Aguardando Mega ou Confirmado; Eduardo, 2026-12-02): antes, o campo aparece como texto com "Libera depois que a Amanda gravar o código do SA" e a API recusa com 400. **Ao gravar, a tela baixa a listagem para faturamento** (ver abaixo). Sem ele a NF do COP não libera (T11) e, no corte em Itu (B2), a NF só fiscal também não [proposta, P44]. Depois de informada a NF, pode ser corrigido, mas não apagado. SA da carga (histórico) fica como veio |
| Valor precificador | [CALC] vr.unit da listagem para faturamento: PREÇO/KG × `TX_CUSTO_FIXO` × peso ÷ quantidade, quando o PREÇO/KG estiver preenchido (Eduardo, 2026-12-02; antes, sem a taxa). A taxa usada é a do dia em que o PREÇO/KG foi gravado (fica guardada no SA) |

**Listagem para faturamento (Eduardo, 2026-12-02; botão desde a v3.30):** gravar o PREÇO/KG **não baixa mais nada** (pedido da Bruna, 2026-12-10: baixava a cada preço, antes de terminar o COP). Quem grava o PREÇO/KG (Bruna e Admin) baixa quando quiser pelo botão **"Baixar listagem para faturamento"** no topo de cada COP; na linha sem COP (corte em Itu, histórico), o botão fica no campo PREÇO/KG da OP, depois de gravado. O botão aparece com pelo menos um PREÇO/KG gravado no COP; faltando algum, a barra "PREÇO/KG x de y" do topo mostra. A listagem é um .xlsx com as colunas A–I da planilha "Listagem para faturamento MOD" (item, cod.Mega Semi Acabado, descrição, OP nº, qtde(pç), NCM, kg, vr.unit, R$ TOTAL), **uma linha por OP do COP** (corte em Itu sem COP: só a OP), na ordem dos itens do COP. vr.unit = PREÇO/KG × TX.C.FIXO × kg ÷ peças, sem arredondar (como a planilha: H = L = K ÷ E, K = J × G, J = N × O); R$ TOTAL = vr.unit × peças (fórmula); linha de totais com PESO TOTAL e VR.TOTAL (fórmulas, somando todas as linhas) e o aviso "ATENÇÃO: UNIDADE É PEÇA E NÃO KG!!!". Código do SA só sai depois de informado (Aguardando Mega ou Confirmado); OP ainda sem PREÇO/KG sai com vr.unit e R$ TOTAL em branco.
| Código Mega do SA | [MEGA] 1º o **SA da estrutura da OP** no Mega (o Mega já põe o SA como componente da OP de material RJ, ex.: OP 90014 → 37983) **[R026]**; se não houver, [SISTEMA] o código **mais recente e ativo** já usado para o **item da peça acabada**. Ver regra abaixo |
| Descrição | [SUGERIDO] "SA <descrição do item [MEGA]> - CÓD.<item>" ou a do SA anterior |
| NCM, IPI | [MEGA] NCM do cadastro do produto e IPI pela alíquota do NCM no Mega **[R026]**. Preenchidos **assim que o código do SA é gravado**, sem esperar a entrada da carga (2026-12-29: a listagem para faturamento sai antes da NF, e o SA de código novo, sem histórico, saía sem NCM); se o produto ainda não tem NCM no Mega, entra na verificação seguinte (30 min). Só preenche o que está vazio: o do histórico ou digitado fica; se o código for corrigido, o que veio do código anterior sai. Se o IPI do Mega for diferente do usado no histórico do item, aviso cinza (ex.: NCM 82089000: 5,2 % no Mega × 0,08 na planilha) |
| ICMS | [SUGERIDO] do SA anterior do mesmo item (o Mega não guarda ICMS no produto) |
| Pedido | [MEGA] pedido de venda da OP, se disponível; senão [DIGITADO] |
| NF de transferência | Corte no RJ e peça inteira: [SISTEMA] do item do COP, quando o Marcelo informar. Corte em Itu de lote RJ (B2): [DIGITADO] pelo Fabiano; emitente só Fio Certo (Eduardo, 2026-11-17). Uma NF pode servir várias linhas |

**Regra do código de SA** *(confirmada pelo Matheus em 2026-10-30)*: o código de SA pertence ao **item da peça acabada**, que é o item que vem na OP. A bitola, a liga e a matéria-prima **não importam**. O lote RJ não tem código do Mega (§1.4, v3.7), e o código do SA nunca vem do lote: esta regra não muda.

- **A peça acabada já teve SA:** o código é o mesmo, preenchido pelo sistema, mesmo que a bitola ou a MP agora sejam outras. Não há cadastro novo.
- **A peça acabada nunca teve SA:** só nesse caso é preciso **criar um SA novo** no Mega. A linha aparece como "SA novo – cadastrar no Mega", e o código é [DIGITADO] depois do cadastro.
- **O item tem mais de um código no histórico** (100 dos 2.787 itens de 2016 a 2026, quase sempre porque o antigo foi inativado: "39294 - INAT"): o sistema usa o mais recente **ativo no Mega** e mostra os outros. Trocar o código exige justificativa. **[P22(b), Eduardo e Matheus, 2026-11-10]:** em tese cada item só deveria ter **um** código de SA (o cadastro está em conversa com a Amanda); enquanto houver mais de um, **vale o mais recente**.
- **Comprovado nas planilhas:** 889 itens usaram o mesmo código de SA com bitolas diferentes.
- **Fonte do vínculo item → SA:** 1º a estrutura da OP no Mega; depois a carga da planilha de SA e os SAs confirmados no sistema. Se a estrutura e o histórico trouxerem códigos diferentes, o sistema usa o da estrutura e mostra o outro **[R026]**.
- **SA inativo no Mega** (descrição "… INATIVO"): pede "estou ciente" com justificativa (`SA_INATIVO_MEGA`) e **nunca é confirmado**; na prática, é preciso cadastrar um SA novo. **Código que não existe no Mega:** aviso `SA_NAO_ENCONTRADO_MEGA` até aparecer **[R026]**.
- **"Buscar no Mega" (v3.29, Eduardo, 2026-12-10):** link junto do campo "Código do SA" (no cartão e na janela do código), para quem grava o código (Amanda e Admin). Abre uma busca no cadastro de produtos do Mega, já preenchida com o **código do item da OP**, e lista os SAs (descrição "SA …") que contêm o texto: os **do item** primeiro (descrição terminando em "CÓD.<item>", escrito de qualquer jeito: "CÓD. ", "COD.", "CÓD ", "- <item>"), depois os mais recentes, até 50. Cada linha mostra código, descrição, data do cadastro e as marcas **"desta peça"**, **"inativo"** e **"sugerido"**. Dá para buscar por outro texto (ex.: a medida). **"Usar"** só preenche o campo; gravar segue igual (troca do sugerido e inativo com "estou ciente"). Só leitura no Mega; Mega fora do ar: mensagem e o código continua digitado à mão.

Botões:

- **"Marcar como preparado".**
- **"Exportar pedidos selecionados"** (Excel, no mesmo layout da planilha de SA, para facilitar o lançamento no Mega).
- **"Exportar para Excel"** (topo da tela): nas abas Em aberto, Pendentes, Preparados e Aguardando Mega, a fila filtrada no layout da planilha de SA. **Na aba Confirmados (v3.33, Eduardo, 2026-12-16), baixa a listagem para faturamento** (o mesmo arquivo do "Baixar listagem para faturamento", colunas A–I) **de todas as OPs do filtro num arquivo só**, por data e, no mesmo dia, por COP e na ordem dos itens; corte em Itu sem COP depois dos COPs do dia. Uma linha por OP, "PESO TOTAL" e "VR.TOTAL" no fim. Para a Bruna baixar o faturamento de um dia de uma vez.
- **Filtro por data (v3.33, Eduardo, 2026-12-16):** só na aba **Confirmados**, campos **De** e **Até** pela data do SA (a "Data" do cartão: dia do COP fechado ou do corte em Itu), inclusive. Escolher só o "De" já filtra aquele dia (o "Até" acompanha); "Limpar datas" volta a mostrar todos. O filtro vale também para o "Exportar para Excel".
- **"Informar código do SA".**
- **"Verificar no Mega agora"**: lê o Mega e confirma o SA. **Regra de confirmação [R026]:** o SA está confirmado quando o Mega tem a **carga do SA**, que é uma **entrada por compra (TPM 1) na filial 13, em peças, com a NF Fio Certo / Médio Vale** (ex.: 3215; a NF nova é sempre Fio Certo desde 2026-11-17, mas a leitura continua reconhecendo as entradas antigas com Médio Vale), seguida da transferência 13 → 3. Até maio/2026 a entrada era direto na filial 3, e as duas formas valem. Se a NF da entrada no Mega for diferente da NF informada no COP/SA, aviso cinza.
- **"Exportar SAs novos para o Renato"**: exporta (Excel, layout da planilha de SA) só as linhas ainda não exportadas e grava a data. Substitui o comentário "até esta linha foi baixado para computador Renato". Uma alteração em linha já exportada avisa o Renato.

Uma OP com dois lotes gera duas linhas com o mesmo código de SA, como já acontece hoje.

### T15. Entradas do Mega sem lote (versão mínima, entra na F1 desde 06/11)

**Para que serve (Caminho C, passo 1):** quando uma NF de MP entra no Mega em Itu, o saldo do código sobe, mas o sistema ainda não tem o lote. A T15 deixa o operador transformar essa diferença em lote ou dizer que ela não é entrada, para que o sistema continue igual ao Mega. Na T16 mínima a diferença que o operador explicar aparece como explicada.

**Quem usa:** Estoque Itu (Fabiano, Matheus) e Admin alteram; Análise só consulta; Operação RJ não vê a tela. Aparece no menu Itu e como contador no Painel ("Entradas Mega a classificar: N").

**Quando nasce uma pendência.** Na sincronização (6h, 13h e "Sincronizar agora"), para cada código Mega do catálogo (filial 3, só Estoque Mega): `diferença = saldo Mega − soma dos saldos dos lotes ITU/ITU ativos − diferenças já explicadas ("Não é entrada")`. Se a diferença for **maior que `DIVERGENCIA_MEGA_KG`** (T23, 5 kg), existe uma pendência **por código** (a pendência é atualizada a cada sincronização, não duplicada). Lote RJ (no Rio e em Itu) nunca entra nesta conta, porque não tem código (§1.4). Diferença **negativa** (Mega menor que os lotes) não é da T15: aparece só na T16 e se corrige pelo T18. Código que o Mega tem e o catálogo não tem aparece com a etiqueta **"Código novo"** (ver "Criar lote").

| Campo da lista | Origem |
|---|---|
| Código e descrição | [MEGA] |
| Saldo Mega × soma dos lotes | [MEGA] × [CALC] |
| Diferença kg | [CALC] |
| Última entrada no Mega (NF, data, kg) | [MEGA], movimentos de entrada por NF **[P01]**; "não disponível" se a leitura falhar |
| Há quanto tempo | [CALC] desde a 1ª sincronização em que a diferença apareceu |
| Etiquetas | "Código novo" (sem item no catálogo); "Código RETO" (ver abaixo) |

Ordem padrão: mais antiga primeiro. Filtro: situação (Aberta / todas) e busca por código ou descrição.

**Botão "Criar lote"** (abre um quadro com os campos abaixo, grava o movimento `ENTRADA` com origem "T15" e a NF/data lida do Mega):

| Campo | Origem | Regra |
|---|---|---|
| Código, liga, bitola, formato | [MEGA] → catálogo | Somente leitura. **Código novo:** o sistema cria o item no catálogo interpretando a descrição (mesma regra da carga) e mostra liga e bitola para conferir; o item fica com a marca "criado pela T15, revisar" no T22. Se não conseguir interpretar a descrição, **bloqueia** com "Não consegui ler liga e bitola desta descrição. Peça ao Admin para cadastrar o item no Catálogo (T22)." **[P25, aceita em 10/11]** |
| Peso do lote (kg) | [SUGERIDO] = a diferença, editável | Maior que 0. **Bloqueia** se passar da diferença mais `DIVERGENCIA_MEGA_KG`: "O lote não pode ter mais kg do que o Mega tem a mais (X kg)". Menor que a diferença: cria o lote e a pendência continua aberta com o que sobrou (várias NFs ou contêineres no mesmo código) **[P25, aceita em 10/11]** |
| Contêiner | [DIGITADO] ou caixa "sem contêiner" | Um dos dois. Com contêiner: formato conferido (ex.: CH91XA) e aviso se já existe lote ativo com o mesmo contêiner **e** o mesmo material ("já existe o lote L-000123; confirma que é outra entrada?", exige "estou ciente"). Sem contêiner: o lote nasce com `origem_identificada = false` |
| Peças | [DIGITADO], opcional | Só informação (P11, P14) |
| Data de entrada | [MEGA] data da NF, ou [DIGITADO] se o Mega não trouxer | Não pode ser futura |
| NF | [MEGA], ou [DIGITADO] opcional | — |
| NCM | [MEGA] do cadastro do produto (como no SA, R026), ou [DIGITADO] | 8 dígitos (`NCM_INVALIDO`) (Eduardo, 2026-11-17) |
| Emitente / fornecedor, série, nº do packing list, nº da DI/DUIMP | [MEGA] quando a leitura trouxer, senão [DIGITADO], opcionais [proposta, P42(e)] | Os mesmos campos da T06, que aparecem no T05 (Eduardo, 2026-11-17) |
| R$/kg (precificador) | [DIGITADO], opcional | Como na T06; pode ser completado depois no T05 |
| Documentos anexos | "Anexar documento" | NF, packing list e precificador do contêiner, como na T06 ("Documentos anexos", Eduardo, 2026-11-17) |
| Observação | [DIGITADO], opcional | Vai para as notas do lote |

Depois de gravar: o lote nasce **ITU/ITU**, estado `Ativo`, aparece na T04 e na T05 (movimento `ENTRADA`), a diferença da pendência diminui do peso criado e, se ficar dentro de `DIVERGENCIA_MEGA_KG`, a pendência vira **Resolvida** sozinha. Mensagem de sucesso: "Lote L-000123 criado com 1.450,0 kg (código 78290). Diferença restante: 0,0 kg."

**Código RETO (ex.: 1698 H13 RETO):** normalmente o RETO nasce na T13, que já cria o lote RETO e mostra a transferência a fazer no Mega. Se o Fabiano fez a transferência no Mega antes de lançar a T13, aparece uma diferença temporária. A tela mostra o aviso "Código RETO: confira se a T13 deste corte já foi lançada antes de criar o lote". "Criar lote" cria lote tipo RETO sem origem identificada.

**Botão "Não é entrada"** (para o que não é material novo: estorno de baixa no Mega, acerto de inventário feito no Mega, transferência entre códigos etc.):

- Exige o **motivo** escolhido numa lista (Estorno de baixa no Mega / Acerto de inventário no Mega / Transferência entre códigos / Outro) e **justificativa** preenchida, sem mínimo de caracteres (regra geral do §9; Eduardo, 2026-11-17).
- O sistema guarda os kg da diferença **explicada** (data, usuário, motivo, justificativa). A pendência fica **Descartada** e **não volta** na sincronização seguinte (a diferença explicada sai do cálculo). Se depois o Mega subir de novo, só o aumento gera nova pendência.
- A T16 mínima continua mostrando a diferença do código, agora com a etiqueta **"explicada na T15"** e a justificativa (passando o mouse ou expandindo a linha). O destaque vermelho da T16 é só para diferença **não explicada**.
- Pode ser desfeita pelo Admin ("Reabrir"), com justificativa; a pendência volta a Aberta.

**Estados da pendência:** `Aberta` → `Resolvida` (lote criado e diferença dentro da tolerância) | `Descartada` ("Não é entrada") | `Encerrada pelo Mega` (a diferença voltou para dentro da tolerância sem ação, por ex. porque o Mega estornou a NF). Uma pendência encerrada ou descartada fica na lista (filtro "todas") para auditoria.

**Textos de erro e de aviso:**

| Situação | Texto |
|---|---|
| Peso maior que a diferença permitida | "O lote não pode ter mais kg do que o Mega tem a mais (X kg). Informe um peso menor ou confira a diferença." |
| Sem contêiner nem a caixa "sem contêiner" | "Informe o contêiner ou marque "sem contêiner"." |
| Contêiner repetido no mesmo material | "Já existe o lote L-000123 com este contêiner e este material. Confirma que é outra entrada?" (estou ciente) |
| Justificativa vazia | "Escreva a justificativa." (sem mínimo de caracteres, Eduardo, 2026-11-17) |
| Mega fora do ar | "Mega indisponível. Os dados desta lista são da última sincronização (data/hora)." Os botões continuam funcionando com o saldo em cache |
| Pendência já tratada por outro usuário | "Esta pendência já foi tratada por NOME às HH:MM. Atualize a lista." |
| Código novo sem leitura possível da descrição | Ver "Criar lote" |

**Auditoria (T24):** toda criação de lote e todo "Não é entrada" ficam registrados com usuário, código, kg e justificativa. **Dia da carga:** logo depois da carga as pendências devem ser **zero** (cada código do Mega com saldo ganhou o seu lote).

### T16. Conferir estoque com o Mega

**Na F1 entra a versão mínima (decisão de 04/11):** só leitura, com código Mega × soma dos lotes Estoque Mega e destaque quando a diferença passa de `DIVERGENCIA_MEGA_KG` (T23, 5 kg). Os botões "Ver movimentos", "Ajustar lote" e "Marcar como explicada" ficam para a F1.1; na F1, a correção é feita pelo T18 a partir do T05.

Na F1 a T16 mostra também a diferença **explicada na T15** ("Não é entrada"), com a etiqueta e a justificativa, e destaca em vermelho só a não explicada.

Só para lotes **ITU/ITU**, porque o material RJ não tem código do Mega nem saldo no Mega de Itu (§1.4, v3.7: a carga não liga lote RJ a código, então nenhum lote RJ pode entrar na soma por engano).

Colunas: código, descrição, saldo Mega [MEGA], soma dos lotes [CALC], diferença [CALC] e status (OK / Mega maior / Mega menor).

Botões:

- **"Sincronizar agora"**.
- **"Ver movimentos"** (movimentos do sistema e, se acessível, do Mega).
- **"Ajustar lote"**, que abre T18 com a diferença preenchida e exige justificativa.
- **"Marcar como explicada"**, com nota.

A sincronização automática roda **duas vezes por dia, às 6h e às 13h**, e também pode ser pedida a qualquer momento pelo botão **"Sincronizar agora"** **[P04]**.

### T17. Reservas e restrições

| Campo | Origem |
|---|---|
| Lote | [DIGITADO] |
| Tipo | [DIGITADO] Reserva / Restrição |
| Descrição | [DIGITADO], ex.: "Reservado CPR", "Não usar para guilhotinas" |
| Kg reservados | [DIGITADO], só para reserva |
| Validade | [DIGITADO], opcional |

Botões: **"Salvar"**, **"Encerrar reserva"**.

Efeito: toda solicitação ou consumo nesse lote mostra o amarelo "estou ciente". Uma reserva com kg diminui o disponível do lote.

### T18. Ajuste de inventário e estorno

- **Ajuste:** lote [DIGITADO], saldo contado [DIGITADO], diferença [CALC] e justificativa obrigatória [DIGITADO]. **Botão "Ajustar saldo"**: movimento `AJUSTE_INVENTARIO`.
- **Estorno:** o usuário escolhe o movimento a estornar (a partir do T05) e justifica. Estorno de corte do RJ **bloqueado enquanto o corte estiver num COP aberto** (§9.1 item 1). **Botão "Estornar"**: cria o movimento inverso, ligado ao original.

O estorno de corte RJ só é permitido se a solicitação ainda não estiver em COP fechado. Todo ajuste e estorno aparece no relatório de exceções.

### T19. Relatórios

Todos com filtros de período, estoque, liga (por "contém", como na T04, Eduardo, 2026-11-17) e contêiner, e com botão **"Exportar para Excel"**:

1. **Posição de estoque**: por lote ou por item; substitui o Estoque Geral.
2. **RETO e sobras por origem**: kg por liga × bitola original × contêiner. É a dor principal que você descreveu. **A consulta simples já existe na F1** (aba "RETO por origem" da T04); aqui entra o relatório completo (histórico no período, gerado × consumido).
3. **Consumo por OP / cliente / liga**: kg e peças, com a origem.
4. **Rastreio de OP**: para uma OP, todos os lotes, cortes, COPs, SAs e pesos envolvidos.
5. **Rastreio de contêiner**: para onde foi cada kg de um contêiner (OPs, sobras, RETO, saldo).
6. **Exceções**: justificativas de tolerância de 5 % e 20 %, ajustes, estornos e divergências de transporte.
7. **Prazo de corte RJ**: solicitações por faixa de atraso e tempo médio de atendimento.
8. **Conciliação Mega**: histórico das diferenças.
9. **Giro de estoque**: lotes sem movimento há mais de X dias, para apoiar as compras do Renato.
10. **Fechamento mensal do material do RJ** [proposta, a validar com a Inês] (Eduardo, 2026-11-17, DECISOES item 6): ver abaixo.

#### Primeira parte, no ar (v3.31, Eduardo, 2026-12-15: "Faça o que achar necessário para ser analisado pelo setor de controle de matéria-prima")

Menu **Ferramentas → Relatórios**, todos os perfis; a Operação RJ vê só o RJ no Rio (sem o filtro de estoque). Filtros no topo: **período** (de/até, com "Este mês", "Mês passado", "Últimos 90 dias", "Este ano"; padrão: este mês), **estoque**, **liga** (contém) e **contêiner**. Cada aba tem **"Exportar para Excel"** com os mesmos filtros. Regras comuns:

- **Data do movimento = data do fato** (data do corte, da entrada, do movimento importado na carga); sem ela, a do registro, no horário de Brasília (a mesma do fechamento mensal).
- **Categorias** (as colunas do fechamento): Abertura e acertos da carga (o saldo inicial e o ajuste que a carga fez para bater o saldo das planilhas), Entradas (NF e Mega), Corte no RJ (peça cortada), Peça inteira do RJ para Itu (a saída do Rio e o recebimento em Itu: transferência, soma 0 no total), Consumo em OP em Itu, Perda de corte e sucata, Sobra e RETO (sai da origem e entra no lote filho), Ajustes e origem atribuída. O **estorno cai na categoria do movimento que desfaz**, com o sinal contrário.
- **Consumo** = corte no RJ (peça cortada) + consumo em OP em Itu, sem os estornos. A peça inteira mandada a Itu não é consumo até ser cortada lá.

| Aba | O que mostra |
|---|---|
| Visão geral | Estoque de hoje (kg, lotes, R$), consumo, entradas e saldo do período, perda de corte em Itu, cortes fora da tolerância (real × previsto), kg parado e exceções; barras por local, tipo de lote, liga, mais consumidos, consumo por mês e tempo sem movimento |
| Estoque | Posição de hoje: % por local e por tipo (original, sobra, RETO), reservado, valor em R$ (R$/kg do lote; lote filho usa o da origem; lote sem R$/kg fica fora, com os kg mostrados), por liga e as 20 maiores linhas liga × bitola. Substitui o resumo do Estoque Geral (item 1) |
| Movimentações | Saldo inicial + entradas − saídas = saldo final, por categoria e por estoque, com a conferência (tem de dar 0); lista de movimentos (filtro de categoria e OP só na lista) |
| Mais consumidos | Ranking por liga × bitola, liga, cliente, OP ou contêiner: kg, % e % acumulado, **curva ABC** (A = primeiros 80 % do consumo, B = próximos 15 %, C = resto), corte no RJ × consumo em OP, perda, peças, cortes e OPs; consumo por mês (item 3) |
| Perdas e real × previsto | Cortes em Itu por liga: material usado = consumo + sobra + perda, em kg e %, e quantos passaram do `PERDA_CORTE_MAX_PCT`. Real × previsto: corte no RJ (peso real × previsto das peças, tolerância `TOLERANCIA_EXCESSO_PCT` / `TOLERANCIA_FALTA_PCT`) e corte em Itu (consumo pesado × previsto; 8 % no material do RJ, como na T13); corte estornado e corte em Itu sem pesagem (consumo = previsto) ficam fora |
| Lotes parados | Lotes com saldo por tempo sem movimento (até 30, 31–90, 91–180, 181–365, mais de 365 dias) e a lista dos parados há `GIRO_DIAS` (180) ou mais, com valor; o número de dias pode ser trocado na tela (item 9). Ajuste de inventário (inclusive o da carga), estorno e origem atribuída não contam como movimento: não mexem no material |
| Exceções | Pela **data do registro** (como o aviso diário do sino, que abre esta aba no dia): tolerâncias justificadas ("estou ciente"), ajustes de inventário e estornos (fora a carga) e divergências de transporte do recebimento (item 6) |

Ficam para a próxima parte: RETO e sobras no histórico (item 2), rastreio de OP e de contêiner (itens 4 e 5), prazo de corte RJ (item 7), histórico da conciliação (item 8) e o fechamento mensal do RJ (item 10, depois da Inês). **Entra na F1 como exportação Excel** (não precisa de tela nova nem de dado novo além do R$/kg da T06), mas só é programado **depois que a Inês validar o modelo** (P43).

#### Fechamento mensal do material do RJ (modelo para a Inês) [proposta, a validar com a Inês]

**Para que serve:** fechar o mês do material do RJ: quanto havia no início, quanto entrou, quanto saiu e por onde, os ajustes e quanto ficou, **em kg** e, quando o lote tem R$/kg (precificador, T06), **em R$**, com a conferência da conta em cada linha.

**Como se gera:** botão **"Fechamento mensal do RJ (Excel)"**, com a escolha do mês (AAAA-MM), na T04 enquanto o T19 não existe [proposta, P43(d)]. Quem gera: Análise, Estoque Itu e Admin [proposta, P43(d)]. Cada movimento entra no mês pela **data do fato** (data do corte, da entrada, do recebimento; a do movimento importado na carga), no **horário de Brasília**. O arquivo pode ser gerado de novo a qualquer momento; o mês **não é travado** na F1 (lançamento com data retroativa, como o corte de até 7 dias atrás, muda o mês anterior e aparece na nova geração) [proposta, P43(c)].

**Escopo:** todo lote de material RJ (fiscal RJ), separado em **RJ no Rio**, **em trânsito** (cortado ou separado no RJ e ainda não recebido em Itu) e **RJ em Itu** (fiscal RJ, físico Itu: peça inteira, sobra, RETO), com o total [proposta, P43(a)]. O Estoque Mega (Itu) fica de fora: ele fecha no Mega.

**Abas do Excel:**

| Aba | Conteúdo |
|---|---|
| Leia-me | Mês, data e hora da geração, quem gerou, a conta da conferência, o que entra em cada coluna (tabela abaixo) e o aviso de quantos kg estão sem R$/kg |
| Resumo por liga × bitola | Uma linha por material (identidade do §1.4) e por estoque (RJ no Rio / em trânsito / RJ em Itu), com as colunas em kg e, ao lado, em R$ |
| Por contêiner | Uma linha por contêiner × liga × bitola × estoque, com as mesmas colunas; mostra se o contêiner tem precificador anexado (sim/não) |
| Movimentos do mês | Cada movimento: data, estoque, lote, contêiner, liga × bitola, tipo, coluna do fechamento em que caiu, kg, R$/kg, R$, OP, COP, SA, NF, usuário, justificativa |
| Transferências (SA e NF) | A visão fiscal: cada linha de SA cuja NF de transferência é do mês (data e nº da NF, COP, OP, código do SA, contêiner, liga × bitola, **kg do SA**, kg baixado do estoque e a diferença, que na peça inteira é o previsto × o pesado, §2.2 passo 7) |
| Conferência | Linhas em que a conta não fecha, lotes sem R$/kg, o que estava em trânsito no fim do mês, os ajustes e estornos do mês |

**Colunas e de onde vêm (movimentos do sistema, §11):**

| Coluna | Movimentos |
|---|---|
| Saldo inicial | Soma de todos os movimentos do lote com data antes do 1º dia do mês (no mês da carga, a abertura `SALDO_INICIAL` aparece numa coluna "Abertura (carga)") |
| (+) Entradas por NF | `ENTRADA` (T06; T15 não, porque é do Estoque Mega), com o nº da NF no detalhe |
| (−) Saída por corte no RJ | `SAIDA_CORTE_RJ` de peça cortada: sai do RJ e vai para a OP em Itu por SA e NF de transferência |
| (±) Peça inteira do Rio para Itu | `SAIDA_CORTE_RJ` de peça inteira (a barra separada no RJ, − no RJ no Rio) e `RECEBIMENTO_ITU` (+ no RJ em Itu); entre os dois, o kg fica **em trânsito**. No total do RJ soma zero: a barra continua fiscal RJ até ser consumida |
| (−) Consumo em OP em Itu | `CONSUMO_OP` em lote RJ em Itu (peça inteira pesada e Caminho B2) |
| (−) Perda de corte e sucata | `PERDA_CORTE`, `SUCATA` |
| (±) Sobra e RETO | `GERA_SOBRA`, `GERA_RETO`: saem do lote de origem e entram no lote filho; no contêiner somam zero, mas mudam de linha liga × bitola (RETO) |
| (±) Ajustes | `AJUSTE_INVENTARIO` e `ATRIBUIR_ORIGEM`; o `ESTORNO` cai na coluna do movimento que ele desfaz, com o sinal contrário |
| Saldo final | Soma de todos os movimentos do lote até o último dia do mês |
| Conferência | Saldo inicial + entradas − saídas ± demais colunas − saldo final; tem de dar **0**, e a linha que não der fica em vermelho na aba "Conferência" |

**Em R$:** cada coluna × o **R$/kg do lote** (o do precificador, T06; lote filho usa o do lote de origem [proposta, P41(e)]; lote da carga, o "VALOR UNITÁRIO" da ESTOQUE 2026). Lote sem R$/kg: R$ em branco, os kg aparecem em "kg sem R$/kg" e o total em R$ leva a marca "parcial".

**Exemplo fictício (H13 70×610, contêiner CH92XB, R$ 20,00/kg, peça inteira do §2.2 enviada, recebida e cortada no mesmo mês):** saldo inicial 5.000,0 kg (R$ 100.000,00), todo no RJ no Rio; entradas 0; corte no RJ 0; peça inteira do Rio para Itu −1.288,0 no Rio e +1.288,0 em Itu; consumo em OP em Itu −880,0 (R$ 17.600,00); perda de corte −5,0; sobra e RETO −403,0 na linha 70×610 em Itu e +403,0 na linha H13 RETO em Itu; ajustes 0. Saldo final: 3.712,0 kg no Rio, 0 em trânsito, 0 na linha 70×610 em Itu e 403,0 kg de RETO em Itu, total **4.115,0 kg** (R$ 82.300,00). Conferência: 5.000,0 + 0 − 0 + (−1.288,0 + 1.288,0) − 880,0 − 5,0 + (−403,0 + 403,0) = 4.115,0 ✔. Na aba "Transferências", o SA da peça inteira mostra 837,0 kg (previsto, o da NF) × 880,0 kg baixado do estoque: 43,0 kg de diferença, que o SA não corrige (§2.2 passo 7).


### T20. Calculadora de peso

Já existe. Formato (retangular / redondo / anel), liga, medidas e quantidade dão o peso previsto. Ela também confere o peso de balança contra a regra dos 5 %.

### T21 a T24 e T26. Administração (a carga T25 não é tela)

- **T21 Usuários** **[R014, R017]**: criar, editar, desativar e redefinir senha. Na criação: **login no padrão `nome.sobrenome`**, nome completo, e-mail, perfil e planta [DIGITADO]; **senha** [DIGITADO, opcional] e caixa **"Obrigar troca de senha"**. Senha em branco = o sistema gera uma temporária, e a troca no 1º acesso é **sempre** obrigatória (a caixa fica marcada e travada). Senha digitada pelo admin = ele escolhe se obriga a troca. O mesmo vale para "Redefinir senha".
- **T26 Material a chegar** **[P17]**: lista simples por item de MP, com fornecedor, kg, previsão de chegada, situação (pedido / embarcado / chegou / cancelado) e observação [DIGITADO]. Quem usa: Análise (Renato) e Admin; os demais só consultam. Botões "Novo pedido", "Editar", "Marcar como chegou". Aparece na consulta de estoque (T04). Carga inicial: os comentários do Renato no Estoque Geral (ex.: "Pedido EASON 3 tons, prazo final de Nov/2026") vão para a lista de pendências para ele confirmar.
- **T22 Catálogo**: ligas e densidades (já existe); itens de MP com liga, formato, bitola e código Mega (o código só existe no item de Itu; material do RJ não tem código, §1.4); apelidos para interpretar as descrições; **"Unificar itens duplicados"**; **equivalência de ligas** (1.2344 ≈ H13, 1.2379 ≈ D2, 12746 = 1.2746 etc., o Estoque Geral já soma 1.2344 dentro de H13) **[P18]**; campo **"substituído por"** no item (ex.: "SUBSTITUÍDO POR A8 21X203"); **comprimento fixado / múltiplo**; R$/kg por contêiner + bitola **[P16]**.
- **T23 Parâmetros**:

  | Parâmetro | Valor |
  |---|---|
  | Tolerância de pesagem (corte no RJ e lote do Estoque Mega) | 5 % |
  | Tolerância de pesagem do material inteiro do RJ (peça inteira e lote RJ em Itu) | 8 % **[P22(a)]** |
  | Tolerância de sobremetal | 20 % |
  | Tolerância abaixo do previsto | 20 % |
  | Divergência de transporte | 2 % |
  | Espessura da serra | 3 mm |
  | Prazo de confirmação de SA | 48 h |
  | Faixas de atraso | 7 / 15 dias (as mesmas da planilha; prazo real hoje: mediana 6 dias, p90 13) |
  | Horários da sincronização Mega | 6h e 13h **[P04]** |
  | Limite de divergência Mega (T03, T16) | 5 kg por código **[R008]** |
  | Lote sem movimento (giro, T19) | 180 dias **[R008]** |
  | Perda de corte máxima normal (`PERDA_CORTE_MAX_PCT`) | 6 % do peso do material usado (substitui a "margem de 50 % sobre a serra" do R008) **[R024]** |
  | Intervalo de verificação de SA aguardando Mega | 30 min **[R008]** |
  | Aviso de reserva vencendo | 7 dias antes **[R008]** |
  | Janela do SA no Mega (`SA_JANELA_ANTES_DIAS`) | 7 dias antes da data do SA **[P24, 10/11]** |
  | Prazo da pendência do peso real da peça inteira do RJ (`PENDENCIA_PESO_REAL_DIAS`), depois dele bloqueia novas solicitações | 14 dias desde o recebimento do COP (Eduardo, 2026-11-19; era 7) |
  | Regra do RETO, sobra de placa/blooming (T13): espessura limite (`RETO_ESP_LIMITE`) | 50 mm (Eduardo, 2026-11-17) |
  | Regra do RETO: largura máxima até a espessura limite (`RETO_LARG_MAX_ATE_LIMITE`) | abaixo de 200 mm (Eduardo, 2026-11-17) |
  | Regra do RETO: largura máxima acima da espessura limite (`RETO_LARG_MAX_ACIMA`) | abaixo de 250 mm (Eduardo, 2026-11-17) |
  | Tamanho máximo de cada documento anexo (`ANEXO_MAX_MB`) | 10 MB [proposta, P41(c)] |
  | Taxa de custo fixo da listagem para faturamento do SA (`TX_CUSTO_FIXO`, TX.C.FIXO da planilha) | 1,4 (Eduardo, 2026-12-02; a planilha registra as taxas anteriores) |

- **T24 Auditoria**: busca por usuário, ação, período e entidade. Só leitura.
- **T27 Corrigir estoque (v3.22, Eduardo, 2026-11-25)** — só Admin, menu Administração. Serve para a **conferência física**: a lista traz **todos os lotes que não são do Estoque Mega** (RJ no Rio e RJ em Itu: os da carga das planilhas, das entradas por NF, sobras e RETO; o Estoque Mega fica de fora porque vem do Mega), com filtro por estoque, contêiner, liga e texto, e a opção de ver também os esgotados. Colunas: lote, estoque, contêiner, liga, bitola, descrição, tipo, saldo (kg), R$/kg, de onde veio (planilha, aba e linha; NF; lote de origem) e a marca **"corrigido"** (correção feita depois da última carga).
  - **"Corrigir"** abre o lote com **tudo editável** (Eduardo: "quero poder editar tudo que eu quiser"): contêiner (código que já existe ou novo), liga (do catálogo T22), formato e medidas (espessura × largura, diâmetro, comprimento), descrição, local físico (RJ no Rio / RJ em Itu), saldo (kg) e R$/kg. **Não pede justificativa**; há um campo de observação opcional. "Ver o que muda" mostra o antes e o depois; "Gravar correção" grava.
  - **Como grava:** o **saldo** entra como **ajuste de inventário** da diferença (T18; o histórico do lote não some e o saldo continua igual à soma dos movimentos). **Liga, medidas e descrição** valem **só para este lote**: ele passa para um item do RJ com os dados novos (o igual, se já existir; senão um novo); item do Mega nunca muda; a paridade manual (§1.4 item 8) do item antigo só continua se liga, formato e medidas não mudarem. **Contêiner, local físico e R$/kg** mudam no lote. A planta fiscal não muda (o lote não vira Estoque Mega). Tudo fica na auditoria (`LOTE_CORRIGIDO`, antes e depois) e numa nota do lote (T05).
  - **Aviso fixo de busca** (Eduardo, 2026-11-25: "se modificar sem querer esse A8 pode ser que, quando um material for cortado como A8, ele não apareça para ser escolhido"): junto da liga, das medidas e da descrição, a tela lembra que **liga e bitola são a chave da busca** do Pedir corte (T07) e da consulta agrupada (T04), e que comprimento e "múltiplo" são lidos da descrição. Na prévia o aviso repete com o caso concreto ("este lote deixa de aparecer para pedidos de A8 33X105 e passa a aparecer para H13 33X105"). Outros avisos (só informam): local trocado sem COP, lote com pedido de corte em aberto, saldo abaixo do reservado, contêiner novo. Bloqueia: lote do Estoque Mega, liga fora do catálogo, medida faltando para o formato, descrição vazia, nada mudou.
  - **Recarga das planilhas (Eduardo, 2026-11-25):** a carga das planilhas (T25) continua habilitada por enquanto, e **a recarga apaga estas correções** (os lotes são recriados das planilhas). A tela avisa no topo, e a carga avisa no log quantas correções feitas desde a última carga serão apagadas. Quando a carga das planilhas deixar de existir, as correções ficam.
- **T28 Histórico de cortes do RJ (v3.26, Eduardo, 2026-11-27: "uma aba para o administrador com um histórico de liberações de corte do RJ")** — só Admin, menu Administração, só leitura. Lista **todos os cortes registrados no RJ** (cada "liberação de corte"): os lançados no sistema (T10) e os que vieram do **Controle de Corte** na carga (T25), estes marcados "Planilha" com a aba e a linha de origem.
  - **Colunas:** data do corte; OP e cliente (link para o pedido); material, contêiner e lote (com a marca "outro lote que o pedido" quando o RJ usou outro lote); peças; peso real, com o previsto do pedido para essas peças e a diferença em %; COP e situação (**corte pronto** fora de COP, **sem COP** para o corte antigo da planilha liberado sem número de COP com o pedido já concluído, **no COP**, **enviado a Itu**, **recebido em Itu**, **estornado**), com a marca "corrigido no COP" (v3.24); quem lançou (ou a origem na planilha).
  - **Filtros:** período (data do corte), pesquisa por "contém" (OP, cliente, item, material, contêiner, lote, COP, quem lançou), origem (sistema/planilha), situação e "mostrar estornados". Mais recente primeiro, 100 por página. Totais do filtro: cortes, peças e kg (estornados ficam fora da soma), quantos do sistema e da planilha. **"Exportar para Excel"** com o mesmo filtro.
  - **"Histórico"** de cada corte: os dados do corte, as justificativas dadas no lançamento ("estou ciente"), os **movimentos ligados ao corte** (saída do corte, estorno, ajuste da correção no COP; data, kg, lote, quem e justificativa) e as **correções no COP** (antes → depois e motivo).
  - **Recarga (fase de testes):** enquanto a carga das planilhas continuar, a recarga refaz este histórico a partir do Controle de Corte; os cortes lançados no sistema desde a última carga somem (aviso fixo na tela).
- **T25 Carga inicial: não é tela, é linha de comando** (`python -m app.carga`, rodada pelo TÉCNICO no servidor, com as 4 planilhas numa pasta fora do repositório). Gera a prévia e a lista de pendências em Excel para o Fabiano revisar, e só grava com a opção de gravação. Pode ser repetida em homologação (limpa os dados operacionais e recarrega; usuários, auditoria, ligas e parâmetros ficam). Usada na virada (§10).

---

## 6. Notificações

Os avisos aparecem **só no sino do sistema** nesta versão **[P05]**. O e-mail do sistema (Microsoft Graph) é usado apenas para recuperação de senha (T01b).

| Evento | Quem recebe |
|---|---|
| Solicitação enviada ao RJ | Marcelo |
| Solicitação cancelada | Marcelo |
| "Material insuficiente" marcado | Fabiano e Matheus |
| Corte registrado no RJ | Fabiano e Matheus |
| Lote trocado ou dividido pelo RJ no corte | Fabiano e Matheus |
| COP fechado pelo RJ (SA a fazer) | Fabiano, Matheus e Amanda (v3.27) |
| Corte em Itu de material RJ que cria SA: "Corte em Itu da OP X: SA a fazer" (v3.27) | Amanda |
| Código do SA gravado (pela Amanda; Admin na falta dela) em linha que ainda não tem PREÇO/KG: "SA X da OP Y (COP n) gravado: falta o PREÇO/KG" (Eduardo, 2026-12-02; antes saía no fechamento do COP e no corte em Itu, quando o PREÇO/KG ainda não podia ser gravado) | Financeiro (Bruna) |
| COP enviado (em trânsito) | Fabiano e Matheus |
| Divergência no recebimento | Marcelo e Admin |
| SA sem confirmação no Mega após 48 h | Fabiano, Matheus e Admin |
| Peça inteira do RJ sem peso real há mais de 14 dias (novas solicitações bloqueadas) | Fabiano, Matheus e Admin [proposta, P33(d)] |
| Solicitação passou para "Atrasado" (> 15 dias) | Fabiano e Marcelo |
| Exceção de tolerância justificada | Resumo diário para o Admin |
| Divergência de conciliação acima do limite | Fabiano e Renato |
| Reserva vencendo em 7 dias | Quem criou a reserva |
| Falha na sincronização com o Mega | Admin |

---

## 7. O que é lido do Mega

Toda leitura é somente leitura, com o usuário `estoqueack_ro`.

| Dado | Usado em | Quando |
|---|---|---|
| OP: número, item, cliente, quantidade, situação, data de entrega, pedido | T07, T13, T14 | Na hora, ao digitar a OP (consulta direta) |
| Item: código, descrição, UM, NCM | T07, T14, T22 | Na hora |
| MP prevista na estrutura da OP | T07 (informativo) | Na hora |
| Saldo físico e preço médio por código de MP (filial 3) | T15, T16, painel | Sincronização às 6h e às 13h e sob demanda **[P04]** |
| Movimentos de estoque dos códigos de MP (entradas por NF, baixas em OP, transferências para RETO) | T15, T16 | Junto com o saldo, às 6h e às 13h **[P01]** (confirmado: `EST_VW_MOVIMENTOESTOQUE`) |
| SA: código, descrição (marca "INATIVO"), NCM/IPI, carga (entrada por compra na filial 13 ou 3, em peças, com a NF) | T14, confirmação automática | A cada 30 minutos para SAs aguardando e sob demanda |
| Estrutura da OP (`PRO_DEMANDA_DEP`): componentes SA/MP | T07 (informativo), T14 (sugestão do código de SA) | Na hora |

Se o Mega estiver fora do ar, o sistema continua funcionando. Os campos [MEGA] podem ser preenchidos à mão, com o aviso "dado não confirmado no Mega", e a confirmação acontece depois.

---

## 8. Casos fora do normal

| Caso | Como o sistema trata |
|---|---|
| Corte parcial (faltou material) | Marcelo registra as peças cortadas. A solicitação fica *Parcial*, e o restante pode ser cortado depois ou encerrado com justificativa. O Fabiano pode criar outra solicitação com outro lote para o restante |
| Material insuficiente antes do corte | Botão em T09. A solicitação fica *Material insuficiente*, a reserva é liberada e o Fabiano troca o lote (mesma solicitação) ou cancela em T08 **[R003]** |
| OP cancelada no Mega depois do corte | O painel mostra um alerta. O material cortado pode ser **devolvido ao estoque** como sobra do mesmo lote (T13, consumo 0) ou destinado a outra OP (troca de OP com justificativa) |
| Peça cortada errada | Estorno do corte (só se o corte **não estiver num COP aberto**: o Marcelo tira o item do COP aberto e estorna; com COP fechado usa "Reabrir COP"; regra confirmada em 10/11, §9.1 item 1) ou lançamento da peça como sobra ou RETO, mais um novo corte |
| Peso real muito diferente | Regras dos 5 % e 20 % (§9). Tudo fica justificado e aparece no relatório de exceções |
| Divergência no transporte | Registrada em T12. O lote de origem não muda, e a diferença aparece no relatório |
| Mesma OP com mais de um lote | Aceito: uma solicitação por lote, mesmo SA |
| RJ usou outro lote ou dividiu o corte | T10 "Usar outro lote / dividir", com justificativa; uma linha de SA por lote |
| Material sem OP | **Não existe [P15]:** material só é trazido com ordem de produção. Toda solicitação exige OP válida no Mega. Linhas "SEM OP" das planilhas são erro e vão para a lista de pendências da carga |
| Lote com reserva para outro destino | Amarelo, "estou ciente". Se invadir o kg reservado, também amarelo, com justificativa |
| Fabiano ausente | Matheus tem o mesmo perfil. Toda ação registra quem fez |
| Mega fora do ar | Ver §7 |
| Correção de digitação já gravada | Estorno ligado ao original. Nada é apagado |

---

## 9. Regras de validação (resumo consolidado)

| Código | Quando | Nível | Regra |
|---|---|---|---|
| OP_INEXISTENTE | T07, T13 | Bloqueia | OP não existe no Mega |
| OP_ENCERRADA | T07, T13 | Bloqueia | OP encerrada (EN) ou cancelada (CA) |
| OP_NAO_ABERTA | T07, T13, T14 | Aviso | OP ainda não aberta no Mega: Firme planejada, Liberada, Planejada ou Simulada. Só avisa, não bloqueia (decisão do Eduardo, 2026-11-03) |
| SA_INATIVO_MEGA | T14 | "Estou ciente" | Código de SA marcado como INATIVO no Mega; nunca é confirmado |
| SA_NAO_ENCONTRADO_MEGA | T14 | Aviso | Código de SA não existe no Mega |
| SA_PENDENTE | T11 (NF e Enviar) | Bloqueia | Item do COP sem SA confirmado: a NF não pode ser informada nem o COP enviado (NF: Eduardo, 2026-11-18) |
| PRECIFICADOR_PENDENTE | T11 (NF e Enviar), T14 (NF do B2 [proposta, P44]) | Bloqueia | Item sem o R$/kg do precificador na T14: a NF de transferência não pode ser informada nem o COP enviado (Eduardo, 2026-11-18) |
| PESO_REAL_PENDENTE | T07 | Bloqueia | Há peça inteira do RJ com a pendência "Informar o peso real" aberta há mais de 14 dias (`PENDENCIA_PESO_REAL_DIAS`); bloqueia "Enviar ao RJ" (Eduardo, 2026-11-17; quem e como: [proposta, P33]) |
| OP_DUPLICADA | T07 | Justificativa | Já existe solicitação, SA ou **corte em Itu** para a OP (o corte do Estoque Mega, que não tem SA, também conta; o corte com o consumo estornado não conta; Eduardo, 2026-12-02). Não dispara entre as partes gravadas no mesmo pedido nem entre as partes de um consumo misto (T07) |
| BITOLA_MENOR_QUE_PECA | T07 | Bloqueia | A bitola do lote precisa ser **estritamente maior que a peça em todas as medidas** (Eduardo, 2026-11-17: peça 45×600 não recebe lote 45×600; 46×601 serve; redondo: Ø do lote > Ø da peça). Vale na sugestão de lotes (só oferece lote estritamente maior; lote **RETO**, que não tem medida, continua na sugestão com o aviso "RETO sem medida: confira se é maior que a peça." [proposta da COORDENAÇÃO, R072(b)]) e na validação do pedido e do corte RJ com lote trocado; no pedido com mais de um lote, lote a lote. Comprimento: `COMPRIMENTO_MENOR_QUE_PECA` |
| COMPRIMENTO_MENOR_QUE_PECA | T07, T10 (lote trocado) | Bloqueia | Lote com comprimento na descrição (que não seja múltiplo) e peça com comprimento: o comprimento do lote também precisa ser estritamente maior [proposta da COORDENAÇÃO, 2026-11-17, seguida pelo TÉCNICO, R072(a)]. Faixa ou lista de comprimentos vale pelo maior (v3.40) |
| COMPRIMENTO_EM_FAIXA | T07 | Avisa | Lote com faixa de comprimento em que a peça não cabe na menor barra, mas cabe na maior: "O lote tem barras de 2000 a 6000 mm: confira se há barra maior que a peça (3100 mm)." (v3.40) |
| PECAS_ACIMA_OP | T07 | Bloqueia | Pedido com mais de um lote: soma das peças das partes maior que a quantidade da OP (Eduardo, 2026-11-17, balanceamento de peças) |
| PECAS_ABAIXO_OP | T07 | Aviso | Pedido com mais de um lote: soma das peças menor que a quantidade da OP, "faltam X peças" (Eduardo, 2026-11-17) |
| CONSUMO_LOTE_INTEIRO | T07 | Aviso | **Desde a v3.34 (Eduardo, 2026-12-22), só para 1 peça (fim de lote) e para peça inteira.** Saldo disponível do lote menor que o previsto da parte dele; o lote é consumido por inteiro e a parte reserva o saldo todo. **Só informa** (Eduardo, 2026-11-19: provavelmente é material mais perto da peça acabada; usar estoque parado é bom); vale também com um lote só. Saldo que não cobre nem o peso da peça acabada das peças dessa parte continua `SALDO_INSUFICIENTE` [proposta, P39] |
| SOBREMETAL_ACIMA_TOLERANCIA | T07 | Justificativa | Peso previsto (bitola + sobremetal) mais de 20 % acima do peso da peça acabada |
| SALDO_INSUFICIENTE | T07, T10, T13 | Bloqueia | Pedido maior que o saldo do lote. **T07, "Cortar no RJ" com mais de 1 peça (v3.34): diz quantas peças o lote comporta e pede outro lote para as que faltam.** Nos outros casos da T07: Se o saldo cobre ao menos o peso da peça acabada das peças pedidas, vira `CONSUMO_LOTE_INTEIRO` (abaixo) [proposta, P39] |
| USA_SALDO_RESERVADO | T07, T13 | Justificativa | Invade kg reservados para outro destino |
| DESTINACAO_n | T07, T13 | "Estou ciente" | O lote tem reserva ou restrição vigente |
| EXCESSO_TOLERANCIA | T10, T13 | Justificativa | Peso real acima do previsto (bitola escolhida + sobremetal preenchido) em mais de **5 %** (corte no RJ, lote do Estoque Mega) ou mais de **8 %** (peça inteira vinda do RJ e lote RJ em Itu, T13) **[P22(a)]**. Ex.: desvio de serra, espessura da barra maior que a cadastrada |
| BARRA_MAIS_LEVE_QUE_PECA | T10 | Aviso | Peso da barra inteira menor que o peso previsto da peça; só aviso (Eduardo, 2026-11-11, P26(2a)) |
| SA_CODIGO_TROCADO | T14 | Justificativa | Código de SA diferente do já usado para o item da peça acabada |
| ABAIXO_PREVISTO | T10, T13 | Aviso | Peso real mais de 20 % abaixo do previsto |
| SOMA_MAIOR_QUE_LOTE | T13 | Bloqueia | Consumo + sobra maior que o peso do lote |
| Regra do RETO (placa/blooming) | T13 | "Conferi a regra" | Sobra fora da bitola vai para RETO só com E ≤ 50 mm e L < 200 mm, ou E > 50 mm e L < 250 mm (`RETO_ESP_LIMITE`, `RETO_LARG_MAX_ATE_LIMITE`, `RETO_LARG_MAX_ACIMA`, T23); largura no limite ou acima não vai para RETO. O sistema mostra a regra e o operador confirma que validou (Eduardo, 2026-11-17; E × L informados, sobra fora da regra e redondo: [proposta, P35]) |
| PERDA_CORTE_ALTA | T13 | Justificativa | Perda (material usado − consumo − sobra) maior que **6 %** do peso do material usado (`PERDA_CORTE_MAX_PCT`) **[R024]** |
| DIVERGENCIA_TRANSPORTE | T12 | Justificativa | Peso conferido em Itu diferente do enviado em mais de 2 % |
| NF_DUPLICADA | T06 | Bloqueia | NF + fornecedor (+ série, quando informada [proposta, P42(a)]) já lançados |
| NCM_INVALIDO | T06, T15 | Bloqueia | NCM informado sem 8 dígitos (ex.: 7228.30.00; pontos opcionais). Vazio é aceito (NCM opcional [proposta, P42(c)]) |
| CHAVE_NFE_INVALIDA | T06 | Aviso | Chave de acesso da NF-e informada sem 44 dígitos [proposta, P42(a)] |
| ANEXO_TIPO_NAO_ACEITO | T05, T06, T15 | Bloqueia | Arquivo que não é PDF, JPG ou PNG (precificador: também XLS/XLSX) [proposta, P41(c)] |
| ANEXO_GRANDE | T05, T06, T15 | Bloqueia | Arquivo maior que o limite (`ANEXO_MAX_MB`, T23, padrão 10 MB) [proposta, P41(c)] |
| LIGA_DIFERENTE | T07, T10 | T07: "Estou ciente"; T10: Bloqueia | Lote de outra liga que não é equivalente à pedida nem a variação MOD dela **[R024]** |
| LIGA_VARIACAO_MOD | T07 | Aviso | Lote da variação MOD da liga pedida (A8MOD numa OP de A8, e o contrário); na T10 a troca para a variação não bloqueia (v3.20, Eduardo, 2026-11-19) |
| LOTE_TROCADO | T10 | Justificativa | O RJ usou outro lote ou dividiu ("Usar outro lote / dividir") **[R024]** |
| MODO_INCOMPATIVEL | T07 | Bloqueia | Lote em Itu com modo "Cortar no RJ" ou "Trazer peça inteira": a T07 continua no lançamento do corte em Itu (R005; unificada com a T13 em 2026-11-17, v3.14) **[R024]** |
| OP_SITUACAO_DESCONHECIDA, OP_NAO_CONFIRMADA | T07, T13 | Aviso | Situação da OP fora do domínio conhecido, ou OP digitada à mão com o Mega fora do ar **[R024]** |
| DATA_CORTE_INVALIDA | T10, T13 | Bloqueia | A data do corte precisa estar entre hoje e 7 dias atrás **[R024]** |

Toda justificativa (do "estou ciente" e das demais: `EXCESSO_TOLERANCIA`, `PERDA_CORTE_ALTA`, sobremetal, troca de lote, "Não é entrada" etc.) é **obrigatória, mas sem mínimo de caracteres**: só não pode ficar vazia (texto só com espaços conta como vazio). Decisão do Eduardo, 2026-11-17, no teste manual; substitui o mínimo de 10 caracteres. A justificativa fica gravada com o movimento.

---

### 9.1 Regras que estavam só no código (auditoria de 06/11): **confirmadas pelo Eduardo em 10/11 [P24]**

Foram decididas por quem programou, e o **Eduardo confirmou as quatro com "ok" em 2026-11-10** (P24, `carga/respostas.docx`): passam a ser regra da especificação, valendo a coluna "Regra" com as correções da coluna "Proposta padrão", que agora é a decisão. Onde a especificação dizia outra coisa, o texto antigo foi corrigido (§8, T18, §10.7, T07).

| # | Regra no código | O que a especificação dizia | Proposta padrão |
|---|---|---|---|
| 1 | **Estorno de corte do RJ já é bloqueado quando o corte está num COP aberto.** O Marcelo precisa primeiro tirar o item do COP aberto; com COP fechado, usa "Reabrir COP". Estorno de corte que ainda não foi para nenhum COP: livre para o próprio autor | §8 e T18: "estorno se o COP ainda não fechou" | Manter o código (tirar do COP aberto, depois estornar): evita estornar o que o COP já lista. Corrigir o texto de §8 e T18 |
| 2 | **Confirmação do SA pelo Mega** só considera entradas a partir de **7 dias antes da data do SA**, e aceita também a transferência (TPM 76) na filial 3, além da compra na filial 13 ou 3 | T14 e §7: entrada por compra na filial 13 (ou 3), sem janela | Manter; 7 dias vira o parâmetro `SA_JANELA_ANTES_DIAS` na T23 |
| 3 | **CR8MOD é liga distinta** (decisão: o código deixa de ler CR8MOD como CR8; igual ao A8 MOD, a equivalência existe só na paridade da carga) | §10.7 item 1: A8 MOD ≈ A8 só na paridade da carga | **Decidido:** CR8MOD é liga distinta na T07 e aparece em grupo próprio na sugestão de lote. O código precisa ser ajustado (R045). |
| 4 | **"Peça usa a largura inteira":** se `largura acabada + sobremetal ≥ largura da bitola`, o bruto passa a ser a largura da bitola e o sobremetal de largura vira 0; senão, bruto = acabada + sobremetal | T07: "largura da bitola ou acabada + sobremetal" sem dizer quando é qual | Manter, e escrever na T07 exatamente esta frase |

---

## 10. Carga inicial: o que vem de cada planilha

A carga é feita uma vez, pela **linha de comando T25** (não é tela). O sistema gera uma **prévia**, gera uma **lista de pendências** para o Fabiano revisar (itens que não conseguiu interpretar, contêineres sem bitola, totais que não batem) e só importa depois da sua aprovação.

### 10.1 ESTOQUE 2026.xlsx

**Aba "ESTOQUE 2026"** (210 linhas, 38 contêineres): vira os lotes **RJ no Rio** ativos.

| Coluna da planilha | Vai para |
|---|---|
| CONTÊINER | `conteiner.codigo` |
| MATÉRIA PRIMA | Interpretada como liga + bitola (§1.4), **sem código do Mega** (v3.7) (ex.: "H13 50x610x2800-6000" → H13, 50×610, comprimento "2800–6000"; o comprimento informado faz parte da identidade do material, P28(2); sem comprimento aqui, o do HISTORICO do mesmo contêiner só conta se a linha de Itu também tem comprimento e se for um só, P29/P31, §1.4 item 6) |
| VALOR UNITÁRIO | `lote.custo_kg` |
| QUANTIDADE CHAPA/BARRA | `lote.pecas_iniciais` (peças atuais, como referência) |
| PESO INICIAL | **Saldo de abertura de 2026**, não o peso recebido (ex. fictício: abertura 431,5 kg de uma entrada de 1.510 kg). Vira o movimento de abertura do saldo e a **conferência de abertura**; o `lote.peso_inicial_kg` passa a ser a **ENTRADA do packing list** (HISTORICO) do mesmo contêiner e material (Eduardo, 2026-11-17, §10.9). O saldo de hoje não muda |
| Colunas G em diante (consumos) | Um movimento `SAIDA_CORTE_RJ` por célula, com o **nº da OP e a data extraídos do comentário da célula** (ex.: "OP 90011 15/10"). São cerca de 500 comentários e 451 OPs. Comentários com várias OPs ficam ligados a todas. A conferência achou 9 OPs mal digitadas (ex.: "9090123") e 3 "SEM OP"; elas vão para a lista de pendências. **OP que não existe no Mega** entra como **consumo sem OP** (o kg sai do saldo) e fica na lista de pendências (Fabiano e Marcelo, 2026-11-17, §10.9). Comentários na coluna D ("6 PEÇAS / 1 PEDAÇO", pesos por barra) alimentam as peças do lote |
| TOTAL EM ESTOQUE (coluna AN) | **Conferência:** o saldo calculado precisa bater com este valor. Diferenças entram na lista de pendências, já que algumas fórmulas da planilha têm intervalos diferentes |

**Aba "HISTORICO"** (cerca de 1.040 linhas, desde 2017): é o **registro das entradas** (packing list), inclusive dos contêineres ativos (todos os contêineres que estão na ESTOQUE 2026). As saídas não são mantidas ali há anos. Uso na carga: (1) vai para as **notas** do lote ativo como referência (comprimento e peso de cada barra, quando houver; não vira controle por peça **[P14]**); o saldo continua vindo da ESTOQUE 2026; (2) contêineres que não estão mais na ESTOQUE 2026 viram lotes **esgotados** para consulta histórica. Usa DATA DE ENTRADA, CT, DESCRIÇÃO, QUANTIDADE, ENTRADA, consumos, TOTAL EM SUCATA (movimento `SUCATA`), Observações e HISTÓRICO (vai para as notas do lote).

### 10.2 Materia Prima Geral 20out.xlsx

**Aba "Estoque Geral"** (591 itens):

| Coluna | Vai para |
|---|---|
| ITEM (código Mega) | `item_mp.codigo_mega` do item de **Itu** (Estoque Mega). As colunas RJ da mesma linha **não herdam** o código (v3.7, §1.4) |
| DESCRIÇÃO | `item_mp.descricao`, interpretada como liga + bitola. As 140 linhas sem código viram itens só do RJ |
| COMPR. FIXADOS (MM) | `item_mp.comprimento_fixado` |
| ESTOQUE MEGA | Só conferência: o saldo Mega real é lido do Oracle no dia da carga |
| ESTOQUE RJ (no Rio) | Só conferência: comparada, por **liga × bitola**, com a soma dos lotes da ESTOQUE 2026 (vale a ESTOQUE 2026, §10.7 item 5) |
| ESTOQUE RJ (em Itu) | Lotes **RJ em Itu** com `origem_identificada = false` (não se sabe o contêiner), pela liga × bitola da linha e **sem código do Mega** (v3.7) **[P07]**. **Linhas RETO: sub-lotes por bitola de origem lida dos comentários, sempre tipo RETO (§10.8).** Conforme novas entradas e cortes acontecem, os contêineres vão sendo amarrados (botão "Atribuir origem" em T05, com justificativa) |
| OBSERVAÇÕES ("RESERVADO CPR", "não usar para guilhotinas", "SOBRAS"…) | Reservas e restrições (T17) nos lotes do item, revisadas uma a uma. **"Não usar para guilhotinas" é gravado no item** (vale para os lotes de hoje e os que vierem), também nos itens sem lote (Eduardo, 2026-11-17, §10.9) |
| CLIENTES / USO e OBS | `item_mp.observacao_uso` |

**Paridade RJ × Itu (v3.7, §1.4; substitui a ponte por código da P06/P19):** os dois estoques valem e existem em lugares diferentes. O **RJ** é controlado só por planilha, separado por **contêiner** (ESTOQUE 2026 = fonte dos lotes RJ no Rio), e **não tem código do Mega**. **Itu** é controlado no ERP pelo **código Mega**. A carga não liga material RJ a código: ela só classifica cada material (RJ e Itu) por liga × bitola, e o sistema põe na mesma linha o que coincidir. Antes da recarga, a carga gera o **relatório de paridade da planilha inteira** (Eduardo, 2026-11-11, P28(4)): cada material do RJ (ESTOQUE 2026 e colunas RJ do Estoque Geral) com a linha de Itu que bateu (código e descrição) e o motivo: **"liga e bitola iguais"**, **"liga igual, bitola diferente"** (mostra a bitola de Itu mais próxima, só para conferência, nunca junta), **"bitola igual, liga diferente"** (inclui MOD × sem MOD, P28(1)), **"liga e seção iguais, comprimento ou múltiplo diferente"** (P28(2)) ou **"só no RJ"**; e as diferenças de kg entre a ESTOQUE 2026 e a coluna "RJ no Rio" por liga × bitola. O Eduardo e o Fabiano conferem esse relatório antes de importar.

**Aba "estoque atual"** (relatório do Mega de 20/10): não é importada, porque o sistema lê o Mega direto. Serve só para validar as consultas SQL da integração.

**Aba "Quant consider":** não é importada. Era uma conferência manual que o sistema passa a fazer sozinho (T16).

**Lotes do Estoque Mega:** no dia da carga, o sistema lê o saldo de cada código de MP no Mega e cria **um lote ITU/ITU por código com saldo** e `origem_identificada = false`. Códigos RETO (1698 H13 RETO, 5838 A8 RETO, 62622 1.2746 RETO etc.) viram lotes tipo RETO sem origem identificada.

### 10.3 CONTROLE DE CORTE - RIO DE JANEIRO.xlsx

**Aba "CONTROLE - CORTE RJ"** (cerca de 804 linhas desde março/2025): vira o histórico de **solicitações de corte**.

| Coluna | Vai para |
|---|---|
| DATA SOLICITADA, OP, Item, MEDIDA ACABADA, QTD, MP, CT, CLIENTE, INFORMAÇÕES DO CORTE, PRAZO | `solicitacao_corte`. Linhas com "TRAZER…" ficam no modo peça inteira |
| PESO | Peso previsto (quando não for "INFORMAR APÓS CORTE") |
| QTDE PEÇAS CORTADAS, DATA DE LIBERAÇÃO, PESO2 | `liberacao_corte` (peças e peso real) |
| OBSERVAÇÃO ("COP 598"…) | Cria o `cop` e liga o item ao COP. "MAT. INSUFICIENTE" e "EM PROCESSO" viram situação |
| LIBERAÇÃO FEITA / RECEBIDO ACK? | Situação: Cortada / Em trânsito / Concluída. A DATA DE LIBERAÇÃO é a data de envio do COP |

As linhas ainda abertas (Normal, Atenção) entram como solicitações **ativas** na fila do Marcelo. As abas "calculo de peso" e "Planilha1/2/3" não são importadas; a calculadora substitui a primeira. Corte que só aparece na "Planilha1" e não tem cadastro de SA **não aconteceu** e fica de fora (Marcelo, 2026-11-17, §10.9). Na planilha de 17/11 a única linha que só existe na Planilha1 **tem** cadastro de SA: [proposta, P37(a)] (§10.9 A.7).

**Ligação:** o movimento de consumo que vem da ESTOQUE 2026 (OP + contêiner) é ligado à solicitação com a mesma OP + CT. Isso reconstrói a rastreabilidade OP ↔ lote ↔ COP.

### 10.4 ATUAL_PLANILHA_CADASTRO PRODUTOS SEMI ACABADO.xlsx

**Abas de 2016 a 2025** (cerca de 8.300 linhas): vira o histórico de **SA**. Nas abas de 2016 a 2021, o cabeçalho está na 3ª linha.

| Coluna | Vai para |
|---|---|
| DATA, OP, CLIENTE, COD. ITEM, MATERIAL, DIMENSÃO, ORIGEM, QTDE, PESO | `cadastro_sa`, ligado à OP e ao contêiner (ORIGEM) |
| VALOR PRECIFICADOR | `cadastro_sa.valor` |
| COD.MEGA SEMI ACAB., DESCRIÇÃO, NCM, ICMS, IPI | `cadastro_sa`. Também alimentam a **sugestão automática** de SA por item em T14 |
| PEDIDO, NF FIOCERTO/MEDIO VALE (ou NF MEDIO VALE e NF FIOCERTO/BARRA MANSA em 2023), TRANSF. NOTA FISCAL, NF RENAFER, REGULARIZAÇÃO/RIO | Campos de documento do SA. A NF Fio Certo é ligada ao COP da mesma data, quando houver |

O SA histórico com status "Confirmado" é ligado à solicitação de corte da mesma OP + contêiner, quando ela existir. A mesma OP em duas linhas, com NFs diferentes, são **duas remessas** e entram as duas (Fabiano, 2026-11-17, caso conferido na aba 2025).

### 10.5 Revisão e virada

1. Prévia da carga e lista de pendências (catálogo, totais e comentários sem OP), revisadas com o Fabiano.
2. Carga em homologação e conferência dos totais por estoque contra as planilhas.
3. **Sem data fixa [P08]:** a implantação acontece quando o go/no-go estiver atendido e o Eduardo liberar.
4. Dia da virada: carga final, as planilhas param de receber lançamentos e o sistema passa a ser a **fonte da verdade**. Daí em diante vale a conferência semanal (§10.6).
5. Recomendado: **inventário físico** do RJ em Itu e dos RETO para atribuir a origem onde for possível.

### 10.6 Depois da implantação: planilhas só para conferência semanal (decisão de 04/11)

Ninguém lança mais nada nas planilhas no dia a dia; tudo é lançado no sistema (assim não há digitação dupla). Durante as **2 primeiras semanas** depois da implantação, **uma vez por semana** cada dono confere o sistema contra o que ele acompanhava na planilha e contra o físico:

| Quem | Confere | Onde no sistema |
|---|---|---|
| **Marcelo** (RJ) | Saldo por contêiner e bitola do RJ no Rio (o que era a ESTOQUE 2026) e as solicitações e COPs da semana (o que era o Controle de Corte) | T04 (exportar), T09, T11 |
| **Fabiano / Matheus** (Itu) | RJ em Itu e RETO por material (colunas "RJ em Itu" do Estoque Geral), Estoque Mega × saldo do Mega e os SAs da semana (o que era a planilha de SA) | T04 agrupado (exportar), T16, T14 (exportar) |
| **Renato** (análise) | Visão por item para compras (o que era o Estoque Geral) | T04 agrupado (exportar) |
| **Eduardo** | Junta os pontos da semana e decide o que vira correção | — |

Divergência encontrada: corrige-se **no sistema** (T18 ajuste ou estorno, com justificativa) e nunca na planilha. Passadas as 2 semanas sem divergência aberta, as planilhas são arquivadas.

### 10.7 Interpretações usadas na carga (R032, confirmadas pelo FUNCIONAL em 04/11)

1. ~~**Família de liga na paridade RJ ↔ código Mega:** 1.2344 → H13, 1.2379 → D2 e A8 MOD → A8, só para ligar o material ao código Mega na carga.~~ **Substituída (v3.7, §1.4):** a carga não liga mais material RJ a código, então a família de liga deixa de ser usada. Pela P28(1): 1.2344 = H13 e 1.2379 = D2 ficam na mesma linha; MOD é liga diferente. Na T07 continua valendo: **A8 MOD e A8 não são equivalentes** e **CR8MOD é liga distinta de CR8** (P24, 10/11), porque a fábrica distingue os dois (ex.: "90016 deveria ter pedido material A8 comum"); 1.2344 ≈ H13 continua equivalente com "estou ciente" (P18).
2. **Contêiner que saiu da ESTOQUE 2026** vira **lote esgotado** com as entradas do HISTORICO: só consulta, não entra em nenhuma lista de saldo.
3. **Data de consumo sem ano** no comentário ("OP 90011 15/10"): usa-se o ano que dá a data **mais recente que não passe da data da carga**.
4. **Códigos do Mega fora do Estoque Geral e do catálogo (decisão do Fabiano, 04/11):** a regra deixa de ser "só MP de aço". Para **cada** código (aço, inox, não ferrosos, metal duro, peças, microfundidos, calços e fitas), consulta-se o **kardex no Mega**: o código que teve **movimento nos últimos 2 anos** entra no controle (item no catálogo, liga cadastrada e lote Estoque Mega com o saldo do Mega); o que não teve fica fora da carga inicial.
5. **Revisão do BLOCO 1, respondida pelo Fabiano em 04/11** (`carga/revisao_bloco1_fabiano_RESPONDIDO.xlsx`):
   - **Paridade sem múltiplo:** material RJ comum fica na linha do material **comum**, nunca na de um múltiplo ("…X1110MM MULT."), porque o múltiplo é de um comprimento específico. Material RJ que é múltiplo só fica na linha do **mesmo** múltiplo. *(v3.7: vale a regra, mas sem ligar a código; o exemplo antigo "A8 MOD 21x203 → 55322" fica substituído, ver §1.4 item 5.)*
   - **Material do RJ sem igual em Itu** fica numa linha própria ("só no RJ"). *(v3.7: nenhum material do RJ tem código Mega, com ou sem igual em Itu, §1.4.)* As medidas não se juntam: 21x202, 21x203 e 21x204 são materiais diferentes, e o mesmo vale para CR12MoV 22x510 × 22x610 (o D6 19x76,2 × 19,05x76,20 passou a ser o mesmo material por exceção confirmada pelo Fabiano em 2026-11-17, §1.4 item 8). A soma única que existia no Estoque Geral era erro da planilha de Itu.
   - **Total diferente entre a ESTOQUE 2026 e o Estoque Geral:** vale a **ESTOQUE 2026**. A liga × bitola é a mesma, e a diferença foi erro de atualização da planilha de Itu.
   - O prefixo "IMP" na descrição só indica material importado e não entra na comparação.
   - **Ligas novas:** valem as densidades propostas na revisão. "?", "DESCONHECIDA", "OH" e "ASTM" não são liga: a descrição é corrigida na carga.
   - **Restrições:** "não usar para guilhotinas" e "MAT P/ DESFOLHADEIRAS" viram **restrição com "estou ciente"**. "RESERVADO CPR" era só uma observação antiga da planilha: **não entra** no sistema (decisão do Eduardo, 04/11).
   - **Solicitações ativas:** as 4 cortadas já foram enviadas e entram como concluídas. As 8 com material insuficiente ou mais de 1 ano entram canceladas (as OPs estão em `carga/revisao_bloco1_fabiano_RESPONDIDO.xlsx`, fora do repositório). As outras 6 continuam na Fila RJ.
6. **Princípio da paridade e da sugestão (Fabiano, 10/11; regra fechada pelo Eduardo e pelo Fabiano em 11/11, §1.4): o foco é liga × bitola em kg, sem código para o RJ.** Duas linhas são "o mesmo material" quando têm **a mesma liga e a mesma bitola, igualdade exata** (formato e medidas; 21x202, 21x203 e 21x204 são diferentes, 22x510 e 22x610 também, 45X610 ≠ 45X600, Ø55 ≠ Ø54). Quando o par não coincide em liga × bitola, **não se junta**. **Os 7 pares do B04 (mesmo kg, bitola diferente): todos NÃO** (Fabiano, 11/11, `carga/perguntas_fabiano_2026-11-10.txt`); cada lado fica na sua linha. A família de liga para achar o código (v3.5) fica **substituída** (item 1).
7. **Depois da implantação (BLOCO 2):** OPs mal digitadas, SEM OP, cortes sem peso e solicitações sem lote.
8. **Recarga do zero com a regra nova (Eduardo, 2026-11-11, P28(4): ok):** o que está na homologação com código do Mega em material do RJ é refeito pela recarga (a carga apaga e recria lotes, solicitações, COPs e SAs; usuários e parâmetros ficam). Antes de recarregar, o relatório de paridade da planilha inteira (§10.2) vai para o Eduardo e o Fabiano conferirem; a recarga só roda depois do "ok" deles.

### 10.8 O que a carga passa a fazer após a auditoria de 06/11 (decisão do Eduardo, registrada em DECISOES de 2026-11-06)

**1. RETO do "RJ em Itu" em sub-lotes por bitola de origem.** No Estoque Geral, a célula "ESTOQUE RJ (em Itu)" das linhas RETO traz, em comentário, as parcelas com a bitola de onde veio cada sobra (ex.: "381 kg (D2 25X610)"). A carga deixa de criar um lote só "origem não identificada" e passa a:

- ler cada parcela "N kg (liga bitola)" do comentário e criar **um sub-lote RETO por parcela**, estoque RJ em Itu, com a **bitola de origem** da parcela, contêiner "não informado" (classe "só a bitola" da aba "RETO por origem") e o texto do comentário na nota do lote;
- criar **um lote RETO "sem origem"** com o resto: `valor da célula − soma das parcelas` (ex. com números ilustrativos: célula de 1.100 kg com 6 parcelas que somam 1.027 kg gera 6 sub-lotes e 1 lote sem origem de 73 kg);
- **se a soma das parcelas passar do valor da célula**, vale o valor da célula: não quebra, cria o lote único sem origem, guarda o comentário na nota e põe a linha na lista de pendências;
- **parcelas sem bitola** (a célula é só uma conta, ex.: `=840+867+7+432+44+115`) e **linhas RETO sem comentário** ficam num lote único sem origem; as parcelas da conta vão na nota do lote. **Resposta do Fabiano (10/11): "não sei" a bitola das 6 parcelas do 1.2767 RETO** (840, 867, 7, 432, 44 e 115 kg) → o 1.2767 RETO fica **inteiro sem origem**, com a conta na nota do lote;
- **parcela cuja liga é diferente da liga da linha:** carregar como veio, na linha em que está, com a etiqueta REVISAR. **O caso conhecido (D2 36X510 dentro do DC53 RETO) era erro de digitação: a parcela é DC53.** O Fabiano corrigiu na planilha nova **"Materia Prima Geral 05nov"** (decisão de 10/11): a carga passa a usar essa planilha, e as linhas mudam de lugar (ex.: a linha do 1.2767 RETO passa a ser a 524). Nada de regra para esse caso: a carga lê a linha corrigida;
- **RETO do RJ em Itu não se liga a lote de origem por "candidato único"** (decisão do Fabiano, 10/11). Existir um único lote com aquela liga e bitola **não prova** que a sobra veio dele (exemplo: a parcela de 11 kg de D2 45x300 tem o mesmo peso do saldo do lote 45x300, mas esse lote está em "RJ no Rio" e o RETO está em "RJ em Itu": é coincidência). O sub-lote RETO só ganha lote-pai por **regra explícita** ("Atribuir origem" na T05 com justificativa, ou um registro de corte/entrada que ligue as duas pontas). Sem isso, fica **sem lote-pai**, com a **bitola do comentário** (classe "só a bitola") e contêiner "não informado"; o que não tem comentário vai para "Sem origem identificada";
- **conferência da carga:** a soma dos sub-lotes e do lote sem origem de cada linha é igual ao valor da célula (diferença zero).

**2. Todo RETO é lote tipo RETO**, inclusive os do RJ em Itu. Até a v3.3 só o RETO do Estoque Mega era marcado como RETO, e os 6 RETO do RJ em Itu (A8, D2, D6, DC53, H13 e 1.2767) entravam como ORIGINAL, de modo que a consulta "quanto RETO eu tenho" saía com cerca de 10,8 t a menos.

**3. Redondo com comprimento é redondo — e só é redondo se tiver o marcador (decisão do Fabiano, 10/11).** Redondo tem **sempre "RED", "ROUND" ou "Ø" na frente**; medida N×M sem marcador é **chapa**. Fechado: **D6 97X2660 e D6 101X2260 (e as duas parecidas) são chapas**, não redondos, e ficam como chapa largura × comprimento. Para os que têm marcador: Descrições como "D2 Ø90X2425", "IMP-D2 RED 90X2425MM" e "STEEL ROUND BARS 91X2430" são barras **redondas** de diâmetro N e comprimento M (vindo do packing list). A regra do leitor de medidas: **"Ø", "RED" ou "ROUND" seguido de N×M → formato redondo, diâmetro N, comprimento M**; "RED 88,90" (sem comprimento) → redondo 88,9. O comprimento não faz parte da **seção** (o diâmetro é a bitola), mas, quando informado, **diferencia o material** na paridade (P28(2), v3.8, §1.4 item 6). Efeitos esperados: (a) somem os lotes "esgotados" fantasmas do HISTORICO (ex.: "A8MOD 422X2897"), que eram o mesmo redondo lido como chapa; (b) os contêineres ativos deixam de ter lote duplicado e passam a ter a data de entrada do HISTORICO; (c) as 6 solicitações de redondo que não foram importadas passam a entrar; (d) ~~a carga liga o D2 Ø90 do CH95XE ao código 95199 IMP-D2 RED 90X2425~~ **substituído (v3.7, §1.4):** o CH95XE **não recebe o código 95199**; mas **fica na mesma linha** do 95199 (Eduardo, 2026-11-11, P29(a)): a ESTOQUE 2026 traz só "D2 Ø90", e o HISTORICO do CH95XE traz "D2 Ø90×2425mm", que vale; o relatório de paridade marca o caso como "comprimento do HISTORICO". O material do RJ usado em Itu passa pelo cadastro de SA (T14).


### 10.9 Correções antes da recarga do zero (respostas de 2026-11-17)

**Origem:** Eduardo (PENDENCIAS 1–5) e Fabiano/Marcelo (PENDENCIAS 6–19), de `../carga/perguntas_antigas/PENDENCIAS_USUARIOS_2026-11-12.txt` e `../carga/relatorios/paridade_rj_itu_previa_20261112_0904_RESPONDIDO.xlsx` (fora do repositório; OPs e contêineres reais estão lá e em `DECISOES.md` de 2026-11-17). Fecha o R057.

**A. O que a carga passa a fazer sozinha (regra geral, Eduardo):**

1. **Contêiner errado no Controle de Corte:** quando o contêiner (CT) de uma linha do Controle de Corte é diferente do contêiner em que a **mesma OP** aparece como consumo na ESTOQUE 2026 **e** no ORIGEM do cadastro de SA (mesmo material, data próxima), vale o da **ESTOQUE 2026/SA**. A linha deixa de ficar fora da carga (eram 10 solicitações). Se a ESTOQUE 2026 e o SA discordarem entre si: [proposta, P34(d)].
   - **Alcance (carga de 2026-11-17, R062):** a regra do Eduardo é geral e vale para **toda** linha do Controle de Corte nessa condição, não só para as 10 que ficavam fora da carga. Na prévia de 17/11 ela corrigiu **41 linhas** (aba "Contêiner do Corte (B05)" do relatório). O **saldo de hoje não muda**: o kg sai do lote em que a ESTOQUE 2026 registra o consumo; muda só o lote a que a solicitação e o corte ficam ligados, que passa a ser o mesmo do consumo.
   - **"Mesmo material"** compara liga × bitola pelo §1.4, lendo a liga como a ESTOQUE 2026 escreve no mesmo contêiner (o Controle de Corte e o SA escrevem "A8" onde a ESTOQUE 2026 escreve "A8 MOD"; vale a ESTOQUE 2026, §1.4 item 5). Conferido linha a linha: **40 das 41** têm a mesma bitola; **1** não (o Corte escreve A8 21X203, e a ESTOQUE 2026 e o SA mostram o consumo da mesma OP, com o mesmo kg, num **A8 MOD 21x204 múltiplo** de outro contêiner). Pelo texto acima essa linha não estaria na regra (medidas parecidas e múltiplo são materiais diferentes, §1.4): [proposta, P37(b)].
   - **Discordantes (10 linhas, P34(d)):** em **9** o Controle de Corte e o SA dizem o mesmo contêiner e só a ESTOQUE 2026 difere; em **1** as três fontes diferem. Em 8 das 10, o kg do consumo na ESTOQUE 2026 é o PESO2 do Corte (ou difere em menos de 1 kg); nas outras 2 (a mesma OP em duas linhas do Corte), a ESTOQUE 2026 registra bem mais kg que o Corte. Ficam com o contêiner do Corte e na lista de pendências até a resposta da P34(d).
2. **Corte dividido entre contêineres:** quando a ESTOQUE 2026 mostra o consumo da mesma OP em dois contêineres (ex. fictício: 198 kg de um e 452 kg de outro), a solicitação e o corte ficam ligados aos **dois lotes, com o kg de cada um como na ESTOQUE 2026**, e não mais inteiros no primeiro.
3. **Peso inicial = entrada do packing list:** `lote.peso_inicial_kg` = ENTRADA do HISTORICO do mesmo contêiner e material; o "PESO INICIAL" da ESTOQUE 2026 é o saldo de abertura de 2026 e fica como **conferência de abertura** (saldo de abertura − consumos de 2026 = TOTAL EM ESTOQUE). O saldo de hoje não muda. Sem entrada no HISTORICO: [proposta, P34(b)].
4. **"Não usar para guilhotinas" no item:** a restrição fica no **item** (não só nos lotes), inclusive nos 6 itens que hoje não têm lote; todo lote do item, atual ou futuro, pede "estou ciente" (T17).
5. **Faixa de medida da seção = maior valor**, com a faixa anotada na nota do lote (§1.4 item 7).
6. **OP que não existe** nos comentários da ESTOQUE 2026 (os 3 casos do item 18 não foram identificados): **consumo sem OP**, que baixa o saldo, e linha na **lista de pendências** (BLOCO 2, §10.7 item 7).
7. **Abas não importadas:** corte que só existe na "Planilha1" do Controle de Corte, sem cadastro de SA, fica de fora (Marcelo: não aconteceu).
   - **Achado da carga de 17/11 (R062):** das 11 linhas da Planilha1, 10 são cópia de linhas da aba principal (mesma OP, data e contêiner) e entram por ela. A única que só existe na Planilha1 (corte de 2025 no RJ, 50 peças, 98,5 kg) **tem** linha no cadastro de SA (aba 2025: mesma OP, item, material, contêiner, peças e kg). Pela própria regra do Marcelo, então, o corte **aconteceu**: [proposta, P37(a)] importar como solicitação **concluída** (corte no RJ, ligada a esse SA), como as outras linhas de 2025 do mesmo contêiner. O saldo de hoje não muda (corte anterior a 2026, já dentro das "saídas anteriores a 2026" do lote, item 3). Até a resposta, a carga segue o texto acima: não cria a solicitação, e o SA entra como SA histórico sem solicitação.

**B. Arquivo de correções da carga (Eduardo, item 5).** As correções pontuais confirmadas pelo usuário **não mexem na planilha**: entram por um arquivo de correções **fora do repositório**, lido pela carga (o formato é do TÉCNICO). Cada correção traz o que muda, a linha da planilha a que se aplica, **quem confirmou e quando** (vai para a nota do lote e para a auditoria). Tipos:

| Tipo | O que faz | Casos de 2026-11-17 |
|---|---|---|
| Liga | Troca a liga de uma linha | Vale a liga do **HISTORICO** quando o Fabiano confirma: contêiner com 1.2746 na ESTOQUE 2026 e H13 no HISTORICO e no Estoque Geral = **H13**; "D2 FLAT BAR 4,8X600 (múltiplo)" = **CR8**; HISTORICO com descrição "?" = **CR8 12,7X51** (o da ESTOQUE 2026); **"45 C …" = 1.2767**; **"1271 STEEL BARS" = 1.2721**. **A troca vale para todas as linhas do mesmo contêiner e material nas três planilhas** (ESTOQUE 2026, Controle de Corte e cadastro de SA), não só na linha confirmada: é consequência direta da resposta do Fabiano, senão as solicitações desse material ficariam sem lote (R062: no contêiner H13, 5 linhas do Corte e as do SA; os outros materiais do contêiner não mudam). **Efeito na paridade:** com a liga H13, 2 materiais desse contêiner (H13 65X600 e H13 76X610) saem da mesma linha de códigos 1.2746 de Itu e passam a "só no RJ", e o H13 100X610 entra na mesma linha de um código H13 de Itu; o relatório de paridade conferido pelo Fabiano muda nesses 3 (aviso a ele, sem pergunta) |
| Contêiner | Troca o contêiner de uma linha | Vale o contêiner do HISTORICO nos 2 casos conferidos (S5 6X450 e H13 Ø66) |
| Medida | Fixa a medida real que o usuário informou | Linha "H13 50x410-460" = **50×410**, com a faixa anotada (§1.4 item 7) |
| **Paridade manual** (novo) | Põe um material do RJ na **mesma linha** de um código de Itu cuja medida escrita é diferente, **só porque o usuário confirmou** que é o mesmo material (§1.4 item 8). Informa: o material do RJ (descrição e linha da planilha), o código de Itu e quem confirmou. Não dá código do Mega ao lote RJ (§1.4 item 3) e não vale para nenhum outro par. O relatório de paridade marca o caso como **"mesma linha por exceção (paridade manual)"**. Medida do lote: [proposta, P34(a)] | S5 250x320x4970 × S5 250X320; H13 45X610 × H13 46X610; D6 19x76.2 × D6 19,05X76,20 |

**C. Respostas que confirmam a regra, sem correção:** os 80 "mesma linha" do relatório de paridade estão certos; os outros 41 "só no RJ com algo parecido" e os 9 "quase iguais" continuam separados; **material com MOD é distinto** (vale "A8 MOD" da ESTOQUE 2026, §1.4 item 5); **D2 RETO** com comentário que soma mais que a célula = lote único sem origem (o comentário é de um momento passado; §10.8 item 1); **"Cr8 13x510/560/610"** fica **junto**, num lote só, com a **maior** medida, 13X610 (Eduardo, 2026-11-19: lista de medidas na seção vale a maior, como a faixa; a lista fica na nota do lote); na OP 100062 vale o contêiner da ESTOQUE 2026 (CH21K), exceção à P34(d); a mesma OP em duas linhas de SA = duas remessas (§10.4).

**D. Em aberto:** os 1.594 kg de RETO do RJ em Itu da planilha "Materia Prima Geral 10nov" são de 1.2746 (como está na linha) ou de 1.2767? Pergunta ao Fabiano em `../carga/PENDENCIAS_USUARIOS_2026-11-17.txt`; proposta padrão: vale a planilha (1.2746). Também em aberto: P34 (escolhas da carga) e P37 (achados da carga de 17/11).

**E. Sem mudança (R062 item 4):** o comentário do DC53 RETO (parcela D2 36X510) já veio corrigido na planilha de 17/11, e a correção saiu do arquivo de correções (§10.8 item 1 continua valendo).

### 10.10 Atualização diária pelas planilhas: só acrescenta (v3.38, Eduardo, 2026-12-28)

O Eduardo pediu: "todo dia então você atualiza com a mais recente". Enquanto as planilhas continuarem sendo usadas, o sistema recebe todo dia o que está só nelas. **Nunca apaga nem altera o que já existe**: corte, COP, SA, preço, ajuste ou correção feitos no sistema ficam como estão. É diferente da recarga (§10.7 item 8), que apaga e refaz tudo.

**O que entra sozinho** (com as mesmas correções e interpretações da carga, §10.7 a §10.9):

| Na planilha | Entra como | Condição |
|---|---|---|
| ESTOQUE 2026: baixa com OP | Baixa no lote do contêiner + material, ligada ao corte da OP quando ele existir sem baixa. Se a OP da planilha não tem corte no lote, mas há **um único corte do mesmo lote e peso sem baixa**, vale a OP desse corte (OP digitada errada; a da planilha fica na justificativa), desde que a OP da planilha não exista em nenhum outro lugar | A OP não tem nenhuma baixa no sistema, o corte dela não está aberto (nem entra aberto na mesma rodada) nem foi estornado, e o saldo do lote comporta. Corte já registrado no lote com o mesmo peso e sem a baixa libera a baixa mesmo com o pedido ainda aberto (corte parcial). Sem corte da OP no contêiner, o corte de outra OP ou de outro lote só vale se for de até 30 dias da baixa |
| Controle de Corte: OP que o sistema não tem | Solicitação com a situação da planilha; se já cortada, também o corte e o COP. Aberta = Fila RJ | O lote existe no sistema (ou entra junto), a OP não foi trocada (abaixo) e, se aberta, ainda não tem baixa. **Cortada só entra com o peso real (PESO2 ou a baixa, não o previsto) e com a liberação e o número do COP**: antes disso espera ("em andamento"), para o corte não sair num segundo COP com outro SA. Com duas linhas da mesma OP, uma espera a outra; no mesmo contêiner, só o PESO2 diz o peso de cada uma, e cada baixa vai para o corte de peso mais próximo. Linha cancelada não vira corte pelo peso previsto. A baixa não espera |
| Cadastro de SA: linha com código | SA confirmado | A OP não tem SA no sistema e o **corte também veio da planilha**, já em COP fechado. Cada corte recebe um SA só, e a soma das peças dos SAs da OP não passa das peças cortadas. SA que já está no sistema em outra OP (a OP foi corrigida na planilha) não entra. A aba do ano novo é lida sozinha; linha repetida da aba anterior não conta |
| Estoque Geral: código do Mega novo | Item no catálogo (sem saldo; a entrada continua pela T15) | Liga e bitola reconhecidas |
| ESTOQUE 2026: **contêiner novo** | Um lote RJ no Rio por linha, com movimento **Entrada** na data do HISTORICO, R$/kg e peças | **Só depois que alguém conferir os dados e liberar o contêiner**, e só se o contêiner ainda não tem lote do RJ no sistema. Igual (material e peso inicial) a um contêiner com saldo que sumiu da planilha é o mesmo com o código corrigido: não entra, avisa |

**O que nunca entra sozinho e vai para a lista de conferência:** contêiner novo ainda não liberado (com os cortes e SAs dele); material novo num contêiner que já existe; peso diferente para a mesma OP; a mesma baixa com outra OP; **OP trocada** no sistema (T08, T11) ou corrigida nas planilhas depois de lançada: pedido, corte, COP, SA e baixa ficam como estão no sistema; célula com várias OPs quando uma delas já está no sistema; OP sem corte nem SA num lote que tem corte aberto ou baixa de outra OP no sistema (pode ser a mesma, digitada errada); corte estornado no sistema; baixa que o saldo do lote já descontou por ajuste (T18, T27; só a que corresponde ao peso do ajuste, com até 10 % de diferença da balança e data até 10 dias depois dele, porque a digitação atrasa; as outras do lote entram); pedido aberto no Controle de Corte com a baixa já lançada; OP em trânsito de COP já recebido no sistema; baixa da OP em outro lote; baixa maior que o saldo; peso com sinal de menos; consumo sem OP; saldo diferente sem explicação; SA de OP sem corte no sistema (ex.: sobra RETO cortada em Itu e não lançada na T13: só o SA deixaria o saldo sem a baixa). Corte aberto no sistema, SA que o sistema ainda vai gerar e corte sem peso ou sem COP aparecem como "em andamento".

**Baixa corrigida na planilha depois de lançada:** o sistema compara o que a planilha já baixou em cada lote com o que ela tem hoje. OP corrigida (na mesma célula, com qualquer peso), célula dividida em duas ou mais OPs (mesmo que o peso de cada parte não feche o original) e baixa levada para a linha de outro lote não entram de novo; baixa apagada da planilha aparece na lista. Como o movimento é imutável, o acerto é pela T18 ou T27; feito o ajuste, ela deixa de contar.

**Baixa que espera junto com o corte:** baixa em conferência segura também o corte e o SA da mesma OP. Quando a OP está num COP feito no sistema sem ela, foi cortada em Itu ou está cancelada no sistema, a baixa espera: registrar o corte no sistema já dá a baixa.

**A lista mostra também:** pedido a mais de uma OP que já está no sistema (outra linha da mesma OP; não entra sozinho, a não ser quando o pedido anterior da OP foi cancelado no sistema, ou entrou cancelado e a planilha o reativou); linha do Controle de Corte dos últimos 60 dias sem OP ou com material que não existe na ESTOQUE 2026; pedido cancelado na planilha e aberto no sistema, mesmo com outra linha ativa da OP; pedido aberto no sistema cuja linha foi apagada; pedido que mudou de lote; SA a mais que as peças cortadas da OP; corte que na planilha está num COP e no sistema está sem COP; código de SA diferente para a mesma OP; contêiner liberado que não existe na ESTOQUE 2026.

**Casamento:** a linha da ESTOQUE 2026 casa com o lote pelo contêiner, liga × bitola, material e peso inicial (entre linhas iguais, pelas OPs já baixadas), nunca pela ordem das linhas. O SA entra ligado ao corte e ao item do COP do mesmo contêiner, também quando o código do SA só aparece dias depois do corte; com mais de um corte da OP no contêiner, vai para o de mesmas peças e peso.

**Proteções:** prévia antes de gravar; os COPs, os pedidos e os lotes do RJ ficam travados da comparação até a gravação; tudo ou nada; rodar duas vezes não duplica; mais de 60 lançamentos numa rodada é recusado (planilha errada); cada rodada que grava deixa o registro `ATUALIZACAO_PLANILHAS` na auditoria, e o que ela lança traz o arquivo, a linha e a data da atualização. RJ em Itu e Estoque Mega não são atualizados por aqui: o sistema e a sincronização do Mega são a fonte.

---

## 11. Modelo de dados completo

```
usuario ─┬─ sessao
         └─ auditoria (todas as ações)

liga ── liga_equivalente (pares, ex.: 1.2344 = H13; sem MOD = mesma liga na paridade, P28(1)) [P18]
liga ── item_mp ──┐   (item_mp: liga + formato + bitola; código Mega = CM só no item de Itu; substituído por, comprimento fixado) [P06]
(paridade = mesma liga (equivalência sem MOD = mesma liga) + formato + seção normalizada + comprimento informado ou múltiplo, §1.4, v3.8; lote RJ nunca tem CM; a ligação paridade_rj RJ ↔ CM deixa de existir como regra; como guardar fica com o TÉCNICO)
item_mp ── pedido_a_chegar (fornecedor, kg, previsão, situação) [P17]
conteiner ────────┼── lote ──┬── movimento (imutável; estorno aponta para o original)
lote (pai) ───────┘          ├── destinacao (reserva/restrição)
                             └── nota

entrada_nf ── entrada_nf_item ──► lote (cria)
   (entrada_nf: número, série, emissão, data de entrada, emitente/fornecedor, CNPJ, chave NF-e, packing list, DI/DUIMP, observação;
    entrada_nf_item: descrição da NF, NCM, peças, peso líquido, peso bruto, comprimento, R$/kg do precificador, observação; v3.15)
anexo (tipo NF / packing list / precificador / outro, arquivo, tamanho, quem, quando, apagado com justificativa)
   ──► entrada_nf (NF, packing list) / conteiner (precificador) / lote (outro); entra no backup (v3.15; como guardar o arquivo: TÉCNICO)
ordem_producao (cache do Mega)
solicitacao_corte ──► lote, ordem_producao
   └── liberacao_corte (lote usado, peças, peso real, comprimento opcional;
                        várias por solicitação se o RJ trocar/dividir o lote) ──► movimento
cop (aberto → fechado → aguardando NF → enviado → recebido) ── cop_item ──► liberacao_corte
nf_transferencia (número, emitente) ──< cop_item / cadastro_sa (N:N; normalmente 1 NF por COP)
recebimento ──► cop_item (+ lote RJ em Itu criado, se peça inteira)
corte_itu ──► lote (consumo, sobra, lote RETO filho) ──► movimento
cadastro_sa ──► cop_item (Caminhos A e B) / corte_itu (Caminho B2), lote, ordem_producao
   (código SA do item da peça acabada; R$/kg digitado, obrigatório antes da NF desde 2026-11-18 (era opcional, [P16]); exportado_renato_em)
pendencia_mega (entradas a classificar, divergências)
sync_mega (registro das sincronizações)
parametro (tolerâncias, prazos)
notificacao
carga_inicial (log da importação, linha da planilha de origem de cada registro)
```

Todo registro importado guarda **arquivo, aba e linha** de origem. Assim, qualquer número do sistema pode ser rastreado até a célula da planilha que o originou.

---

## 12. Perguntas e respostas

| # | Pergunta | Resposta (Eduardo, 2026-11-03) |
|---|---|---|
| **P01** | Para o material Mega, o sistema pode ler a **tabela de movimentos** do Mega (entradas por NF, baixas em OP, transferências)? Ou lemos só o saldo? | **SIM** (confirmado pelo TÉCNICO, R001): `EST_VW_MOVIMENTOESTOQUE` |
| **P02** | Uma NF por COP? | Na maioria, **uma NF por COP**; pode variar por item (recontagem jan–out/2026: 27 de 38 COPs com uma NF). NF digitada no COP, gravada por linha de SA |
| **P03** | No corte feito no RJ, o peso do SA é o **peso real** do pedaço cortado (PESO2) ou o peso previsto da peça? Na planilha, o SA de 90013 tem 307 kg; o PESO2 ainda estava vazio | **Aceita a proposta:** corte no RJ = peso real; peça inteira = peso previsto (bitola + sobremetal) |
| **P04** | A sincronização diária às 6h é suficiente para o saldo Mega? | **Duas sincronizações automáticas, às 6h e às 13h**, mais o botão "Sincronizar agora" |
| **P05** | Quer **notificação por e-mail**, além do aviso dentro do sistema? Se sim, qual conta envia (SMTP do Microsoft 365)? | **Por enquanto não.** Avisos só no sistema |
| **P06** | A ESTOQUE 2026 soma cerca de 245 t e a coluna "RJ no Rio" cerca de 240 t. Qual vale na carga? | **Os dois estoques valem** (RJ por contêiner, planilha; Itu por CM, ERP). A carga **mescla** e monta a **paridade** material RJ ↔ CM (§10.2). **Parte "RJ ↔ CM" substituída em 2026-11-11 (§1.4):** a paridade é por liga × bitola, sem código para o RJ |
| **P07** | Os 28 t de "RJ em Itu" de hoje: o Fabiano sabe a origem de parte deles? | **Aceita:** "origem não identificada"; os contêineres vão sendo amarrados com as novas entradas |
| **P08** | Período em paralelo de 1 a 2 semanas antes da virada? Qual data alvo? | **Sem data fixa** (Eduardo, 04/11): implanta quando o go/no-go for atendido. Depois da implantação, planilhas só para conferência semanal por 2 semanas (§10.6) |
| **P09** | Para o material Mega, quer usar o sistema para **todo** consumo de MP em Itu, ou só quando houver sobra ou RETO? | **Aceita:** todo consumo de MP em Itu passa pelo sistema |
| **P10** | O Marcelo também precisa ver o estoque RJ em Itu e o Estoque Mega, ou só o RJ no Rio? | **Marcelo vê somente o estoque dele (RJ no Rio)** |
| **P11** | As "peças" (QUANTIDADE CHAPA/BARRA) devem ser controladas desde já junto com o kg, ou só como informação? | **Aceita:** peças só como informação; controle em kg por lote |
| **P12** | Algum relatório além dos 9 de T19 que o Renato usa hoje? | **Por hora, não** |
| **P13** | A ordem é mesmo **corte RJ → SA em Itu → NF de transferência do RJ → envio do COP**? Quem emite a NF (Fio Certo / Médio Vale) precisa do código de SA antes? Nas planilhas, 78 % dos SAs foram feitos antes da liberação do COP | **SIM.** O cadastro de SA é feito **com as informações do COP**: corte → COP fechado → SA → NF → envio |
| **P14** | Controlar **cada barra/chapa** do lote (comprimento e peso do packing list), pelo menos para chapas e blocos grossos? Hoje a peça inteira já é escolhida pelo comprimento ("TRAZER 01 PEÇA H13 45X610X3905") e o PESO2 é o peso do packing list | **Não controlar peça por peça.** Comprimento como **campo opcional** (vem hoje por WhatsApp; preencher sempre demanda tempo e mão de obra) |
| **P15** | O que é "SEM OP" na ESTOQUE 2026 (ex.: 1.460 kg de H13 75×610 / CH94XD)? | **Material sem OP não existe.** A premissa para trazer material é ter OP; "SEM OP" nas planilhas é erro (lista de pendências) |
| **P16** | De onde vem o **R$/kg** do valor precificador do SA? Não é o "valor unitário" da ESTOQUE 2026 | **Manual.** Outras pessoas preenchem o R$/kg; o sistema não calcula, só guarda o que for digitado |
| **P17** | Incluir **"Material a chegar"** (os pedidos de importação que o Renato anota em comentários, ex.: "Pedido EASON 3 tons, prazo final de Nov/2026")? | **Aceita:** lista simples por item (fornecedor, kg, previsão, situação), aparece na consulta de estoque → T26 |
| **P18** | **1.2344 e H13** (e outras equivalências) podem ser usados um no lugar do outro numa OP? | **Aceita:** compatíveis com selo "liga equivalente" e "estou ciente". **Atualizada pela P28(1) (2026-11-11):** equivalência sem MOD (1.2344 = H13, 1.2379 = D2) vale como a mesma liga, mesma linha, sem "estou ciente"; MOD é liga diferente |
| **P19** | **Confirmar a P06:** os dois estoques valem (RJ por contêiner na planilha, Itu por código no Mega) e a carga liga cada material RJ a um código Mega. | ~~Confirmada (Eduardo, 2026-11-10, "ok"): a carga liga o material RJ a um código Mega, exceto os "só no RJ".~~ **Substituída (Eduardo e Fabiano, 2026-11-11, B04):** os dois estoques continuam valendo, mas o material RJ **não** recebe código do Mega; paridade por liga + bitola exatamente iguais, Itu e RJ na mesma linha (§1.4) |
| **P20** | Parâmetros que o sistema usa e que ninguém escolheu: divergência com o Mega **5 kg**, giro de estoque **180 dias**, verificação de SA no Mega a cada **30 min**, aviso de reserva **7 dias** antes. | **Confirmados (Eduardo, 2026-11-10)**: divergência com o Mega 5 kg, giro 180 dias, verificação de SA no Mega a cada 30 min, aviso de reserva 7 dias antes (T23) |
| **P21** | Importar **todo o histórico** na carga e **não ter aprovador humano** (a validação é automática, com "estou ciente" e justificativa no lugar de uma aprovação). | **Confirmados (Eduardo, 2026-11-10)**: histórico inteiro na carga e sem aprovador humano |
| **P22** | Dois acréscimos à regra do Matheus: (a) **material que vem inteiro do RJ**, como se calcula o peso previsto e qual a tolerância; (b) com **vários códigos de SA** para o mesmo item, qual vale. | **(a) Regra diferente da proposta (Eduardo e Matheus, 2026-11-10):** o peso é calculado pela peça acabada (espessura = a da barra, se maior; demais dimensões + 5 mm; ex.: barra 21x600, peça 18x200x1000 → 21x205x1005 × qtde), com oscilação de **até 8 %**, porque a espessura real da barra pode ser maior que a cadastrada (22 a 23,5 mm). Não é "sem comparar o peso" (§2.2, T13, §9). **(b)** vale o SA mais recente; em tese cada item só tem um código de SA (conversa com a Amanda) |
| **P23** | "Lembrar minha senha" virou **"Manter conectado"** (sessão de 30 dias, o sistema não guarda a senha). | **Confirmado (Eduardo, 2026-11-10)**: "Manter conectado", sessão de 30 dias |
| **P24** | As 4 regras do §9.1 que estão só no código (estorno com COP aberto, janela de 7 dias do SA, CR8MOD, largura inteira). | **Confirmadas as 4 regras (Eduardo, 2026-11-10)**: estorno só fora de COP aberto; janela de 7 dias do SA vira parâmetro `SA_JANELA_ANTES_DIAS`; **CR8MOD é liga distinta**; regra da largura inteira na T07 (§9.1) |
| **P25** | Escolhas minhas na T15 mínima e na consulta "RETO por origem" (06/11): (a) a consulta é **aba da T04**; (b) "Criar lote" com **código novo** cria o item do catálogo pela descrição (bloqueia se não conseguir ler); (c) peso do lote **não passa da diferença + 5 kg**; (d) **"Não é entrada"** exige motivo da lista + justificativa e a diferença fica explicada na T16; (e) parcelas de RETO sem bitola ficam num lote só até o Fabiano responder. | **Aceitas as cinco escolhas (Eduardo, 2026-11-10)**: aba da T04; código novo cria item pela descrição; peso do lote até a diferença + 5 kg; "Não é entrada" com motivo + justificativa; parcelas sem bitola num lote só (o Fabiano respondeu "não sei" nas 6 parcelas do 1.2767 RETO: fica sem origem) |
| **P26** | (1) Consumo de **Itu e RJ na mesma OP**: opção A (dois registros ligados pela OP, F1) ou opção B (uma solicitação com linhas por lote, depois)? (2) Na peça inteira vinda do RJ: aviso se a **barra pesar menos que a peça prevista**; **SA complementar** do que passar do previsto (até 8 %); manter o pedido de justificativa de sobremetal acima de 20 % mesmo na peça inteira? (3) Redondo: mesma lógica da P22(a) (Ø da barra, comprimento + 5 mm)? | **Respondida (Eduardo, 2026-11-11):** (1) **opção A, na F1** (T07); (2b) ~~**não** gerar SA complementar: "o peso inicial que ele tem na planilha em tese veio da NF, é com ele que vamos controlar"~~ **substituída pela P27 (2026-11-11):** o peso pesado substitui o previsto (§2.2, T13); (2c) **mantida** a justificativa de sobremetal acima de 20 % na peça inteira; (3) **sim**, mesma lógica para o redondo. (2a) **sim**, aviso `BARRA_MAIS_LEVE_QUE_PECA` na T10, só aviso, não bloqueia |
| **P27** | A frase da P26(2b) ("é com o peso inicial que vamos controlar", sem SA complementar) vale também para o **Caminho B2**? (a) corte de sobra/RETO RJ em Itu para outra OP; (b) novo corte da mesma barra para a mesma OP (ex. fictício: OP 90001, 200 kg + 120 kg); (c) peça inteira com consumo **acima de 8 %**. | **Respondida (Eduardo, 2026-11-11), muda a P26(2b):** na peça inteira, o **peso pesado em Itu substitui o previsto** (ex. fictício 837 → 880 kg), também acima de 8 % (com justificativa), e o lote RJ em Itu fica com o que sobra de fato (408 kg). (a) **SA normal**, e o Fabiano precisa poder fazer SA a partir de sobra/RETO RJ em Itu com os dados dele, não do Marcelo; (b) **SA normal**. Como os kg a mais vão ao Mega e a sobra sem OP: **P30** |
| **P28** | Paridade por liga × bitola (§1.4): (1) ligas equivalentes (1.2344 × H13, 1.2379 × D2, A8 MOD × A8, CR8MOD × CR8) ficam na mesma linha? (2) o comprimento faz parte da identidade (D2 Ø90 × D2 Ø90X2425)? (3) a mesma medida escrita de jeitos diferentes conta como igual? (4) recarga do zero, com o relatório de paridade conferido antes? | **Respondida (Eduardo, 2026-11-11):** (1) **MOD é liga diferente** (A8 MOD ≠ A8, CR8MOD ≠ CR8); **1.2344 = H13 e 1.2379 = D2 na mesma linha** (diferente da proposta); (2) **comprimento informado diferencia** o material, e o múltiplo também (contrário à proposta); (3) **sim**; (4) **ok**. Aplicada no §1.4, T04, T07, §10 |
| **P29** | Comprimento na identidade do material (P28(2)): (a) quando a ESTOQUE 2026 não tem comprimento mas o HISTORICO do mesmo contêiner tem (ex.: CH95XE "D2 Ø90" × HISTORICO "D2 Ø90×2425mm"), vale o do HISTORICO? (b) faixa de comprimento igual = mesma linha? | **Respondida (Eduardo, 2026-11-11):** (a) **sim**, vale o do HISTORICO (o 2425 também está na planilha de controle geral), e o relatório de paridade marca o caso; **CH95XE = 95199**, mesma linha (diferente da proposta); (b) **sim** |
| **P30** | (1) Peça inteira do RJ pesada em Itu acima do previsto (ex. fictício: SA e NF com 837 kg, pesado 880 kg): como os 43 kg chegam ao Mega? (2) Sobra RJ em Itu **sem OP**: como o Fabiano a deixa disponível no estoque de Itu antes de existir OP? | **Respondida (Eduardo, 2026-11-12):** (1) **nenhuma das opções propostas:** depois do corte em Itu fica uma **pendência do Fabiano para informar o peso real**; o estoque usa o peso real; ~~o **SA é corrigido** para o peso real; o previsto fica **só na NF**~~ **substituído (Eduardo, 2026-11-17, P32):** o SA não é corrigido no Mega, SA e NF ficam com o previsto, sem NF complementar (§2.2 passo 7, T13, T14); (2) **opção B:** nada na F1; a sobra aguarda a OP e então segue o B2 |
| **P31** | O comprimento que vem só do HISTORICO (P29(a)) conta na paridade em qualquer caso? | **Respondida (Eduardo, 2026-11-12):** só conta quando a **linha de Itu também tem comprimento** na descrição; senão é ignorado (fica como informação do lote); com vários comprimentos no HISTORICO, ignora (§1.4 item 6) |
| **P32** | Pendência da peça inteira do RJ (P30(1)): (1) o que acontece se o Fabiano não informar o peso real ou não corrigir o SA no Mega? (2) quando o sistema considera o SA corrigido? | **Respondida (Eduardo, 2026-11-17, PENDENCIAS itens 1 e 2):** (1) **bloqueia** novas solicitações enquanto houver pendência com mais de 7 dias (parâmetro), diferente da proposta "só aviso"; detalhes em P33; (2) **não se aplica: o SA não é corrigido no Mega** (o código de SA é sempre o mesmo); o peso real só ajusta o peso baixado do estoque. Saem "Corrigir no Mega", a instrução de correção e "Corrigido no Mega" (§2.2 passo 7, T03, T13, T14) |
| **P33** | Bloqueio pela pendência do peso real (P32(1)): (a) quem fica bloqueado? (b) de quando contam os 7 dias? (c) o que bloqueia? (d) quem é avisado? (e) e a peça que não vai mais ser cortada? | **Aberta, Eduardo.** Proposta padrão (já escrita na T07): (a) **todos que criam solicitação** (Estoque Itu, Fabiano e Matheus, e Admin), sem liberação pelo Admin, porque a pendência é do estoque de Itu; (b) do **recebimento do COP** (T12), a única data que o sistema conhece antes da T13; (c) só **"Enviar ao RJ"** na T07 (inclusive a parte RJ do consumo misto); rascunho, "Cortar em Itu", T13 e as outras telas seguem; mensagem "Há N peça(s) inteira(s) do RJ sem peso real há mais de 14 dias (…). Informe o peso real em Registrar corte em Itu para voltar a enviar solicitações."; (d) aviso cinza na T07 antes de vencer e, ao vencer, sino para Fabiano, Matheus e Admin; (e) "Encerrar pendência" no Painel, com justificativa, pelo Estoque Itu ou Admin |
| **P34** | Escolhas minhas na carga de 2026-11-17 (§10.9): (a) na **paridade manual**, o lote do RJ mantém a própria medida (ex.: H13 45X610) para o peso previsto e o corte, e só a linha do agrupamento (T04, T07, relatório) é a do código de Itu? (b) lote sem ENTRADA no HISTORICO: peso inicial = "PESO INICIAL" da ESTOQUE 2026 e linha na lista de pendências? (c) "Cr8 13x510/560/610" junto = **um lote 13x510** (o padrão do arquivo de pendências), com as três larguras na nota, e não 13x610 pela regra do maior valor? (d) contêiner do Controle de Corte quando a ESTOQUE 2026 e o SA discordam entre si: fica o do Controle de Corte, na lista de pendências? (e) a regra do maior valor vale só para a seção (espessura, largura, Ø); a faixa de comprimento segue a P29(b)? | **Aberta, Eduardo** (a e c com o Fabiano). Proposta padrão: **sim** nos cinco itens. (d) com a evidência da carga de 17/11 (R062, §10.9 A.1): 10 linhas, 9 com Corte = SA e só a ESTOQUE 2026 diferente; o Fabiano confere a lista (aba "Pendências", tipo `CONTEINER_DISCORDANTE`) |
| **P35** | Regra do RETO (Eduardo, 2026-11-17, T13): (a) vale em todo lançamento de sobra (Itu e RJ)? (b) o operador informa E e L da sobra e marca "conferi a regra"; dentro da regra, vai para RETO? (c) sobra que não vai para RETO e não está mais na bitola vira lote novo com a medida nova, filho do de origem? (d) no redondo a regra não se aplica (o operador escolhe)? | **Aberta, Eduardo.** Proposta padrão: **sim** nos quatro itens; (a) na prática só a T13 lança sobra hoje (no RJ no Rio não existe RETO, T10 sem mudança) |
| **P36** | Quem informa o código do SA no sistema, agora que a Amanda cadastra o SA no Mega (Eduardo, 2026-11-17)? (a) a Amanda, com usuário próprio? (b) com qual perfil? | **(a) Respondida (Eduardo, 2026-11-17, DECISOES item 4):** o pessoal de SA (**Amanda**) gera o SA e informa o código, que o Fabiano vê na T12; o Estoque Itu e o Admin continuam podendo (o Estoque Itu deixou de poder em 2026-12-07). **(b) Respondida (Eduardo, 2026-12-07):** perfil novo **Cadastro de SA**; só a Amanda e o Admin gravam o código |
| **P37** | Achados da carga de 17/11 (R062, §10.9): (a) a única linha que só existe na Planilha1 tem cadastro de SA (mesma OP, item, material, contêiner, 50 peças, 98,5 kg): pela regra do Marcelo o corte aconteceu; importar como solicitação concluída, ligada ao SA, sem mudar o saldo? (b) linha do Controle de Corte cujo material (A8 21X203) difere do da ESTOQUE 2026 e do SA da mesma OP (A8 MOD 21x204 múltiplo, mesmo kg, outro contêiner): vale contêiner **e** material da ESTOQUE 2026/SA, com a linha na lista de pendências? | **Aberta** ((a) Marcelo; (b) Fabiano). Proposta padrão: **sim** nos dois. Até a resposta, a carga segue a spec como está ((a) não importa; (b) a carga já trocou o contêiner pela regra do §10.9 A.1; o TÉCNICO confere a qual lote do contêiner a solicitação ficou ligada) |
| **P38** | Detalhes dos ajustes de 2026-11-17 (v3.14) que são escolha minha: (a) filtro de liga por "contém": maiúsculas e minúsculas não importam e o filtro também acha as ligas equivalentes sem MOD (filtrar "H13" traz os lotes 1.2344, que já ficam na mesma linha, §1.4)? (b) consumo misto Itu + RJ na mesma OP: primeiro "Enviar ao RJ" e a tela continua no lançamento da parte de Itu; se o corte em Itu ainda não foi feito, lança depois pela T07 (mesma OP), sem `OP_DUPLICADA`? (c) "Instrução de processo" com várias opções: na Fila RJ e na lista impressa aparecem todas as marcadas, na ordem da lista, seguidas do texto livre? (d) pesquisa em "Cortes a fazer no RJ": procura por "contém" em OP, item, cliente, MP, contêiner e instrução, e a lista impressa sai com a pesquisa aplicada? | **Aberta, Eduardo.** Proposta padrão: **sim** nos quatro. Até a resposta, a spec segue as propostas (T04, T07, T09) |
| **P39** | Uso parcial de mais de um lote (Eduardo, 2026-11-17): (a) o lote menor pode ser consumido por inteiro mesmo com saldo menor que o previsto da parte dele ("estou ciente" `CONSUMO_LOTE_INTEIRO`): até onde? (b) vale também quando o pedido tem **um lote só** (fim de lote)? (c) a soma das peças × quantidade da OP compara só o pedido atual, não avisa "faltam" na peça inteira (quantidade de barras) e não compara sem a quantidade da OP, na edição de rascunho e na troca de lote? | **Aberta, Eduardo** (propostas da COORDENAÇÃO e leituras do TÉCNICO, que o código já segue). Proposta padrão: (a) continua **erro** (`SALDO_INSUFICIENTE`) se o saldo do lote não cobrir nem o **peso da peça acabada** (sem sobremetal) das peças pedidas desse lote; (b) **sim**; (c) **sim** (T07, §9) |
| **P40** | Detalhes do uso parcial de mais de um lote (T07, v3.15) que são escolha minha: (a) no balanceamento automático, "lote menor" = o de menos kg disponíveis e "peças que comporta" = quantas peças cabem no disponível pelo peso previsto por peça (no mínimo 1); com três lotes ou mais, do menor para o maior, e o maior fica com o restante? (b) na Fila RJ, na lista impressa, na T08 e no T19, cada parte mostra a marca "OP dividida" com as outras partes (bitola, contêiner, peças, estoque)? | **Aberta, Eduardo.** Proposta padrão: **sim** nos dois. Até a resposta, a spec segue as propostas |
| **P41** | Documentos anexos e precificador (Eduardo, 2026-11-17): (a) o que é o **precificador do contêiner**: a planilha ou o documento de custo da importação, que dá o **R$/kg de cada material** do contêiner? (b) o R$/kg é **por item** (cada liga × bitola do contêiner tem o seu, como o "VALOR UNITÁRIO" da ESTOQUE 2026) ou um só para o contêiner inteiro? (c) arquivos PDF, JPG e PNG (o precificador também XLS/XLSX), até 10 MB cada, sem limite de quantidade? (d) apagar um anexo pede justificativa e só esconde (o arquivo fica na auditoria e no backup; o Admin restaura)? (e) a NF e o packing list ficam ligados à entrada, o precificador ao contêiner, e o lote filho (sobra, RETO, peça inteira em Itu) mostra os documentos e o R$/kg do lote de origem? | **Aberta, Eduardo** ((a) e (b) talvez com o Renato ou a Inês). Proposta padrão: (a) **sim**: anexo do documento + R$/kg digitado a partir dele; (b) **por item**; (c), (d) e (e) **sim**. Até a resposta, a spec segue as propostas (T05, T06, T15) |
| **P42** | Entrada por NF enriquecida (T06, T15, Eduardo, 2026-11-17): (a) entram também **série**, **chave de acesso da NF-e** (44 dígitos) e **CNPJ** do emitente, opcionais, e a série passa a fazer parte da regra de NF duplicada? (b) entra o nº da **DI/DUIMP** da importação? (c) os campos novos (NCM, packing list, peso bruto, R$/kg) são **opcionais**, para não travar a entrada quando o documento ainda não chegou? (d) o que não mexe no saldo (série, chave, datas, emitente, NCM, R$/kg, observações) pode ser **completado depois** no T05, com auditoria, e o resto continua só por estorno? (e) na T15, o que o Mega não trouxer (emitente, série, packing list, DI) é digitado pelo Fabiano, opcional? | **Aberta, Eduardo** (com o Marcelo). Proposta padrão: **sim** nos cinco. Até a resposta, a spec segue as propostas |
| **P43** | Fechamento mensal do material do RJ (modelo do T19 item 10) [a validar com a Inês]: (a) o escopo é todo o material **fiscal RJ** (RJ no Rio, em trânsito e RJ em Itu, separados, com o total), sem o Estoque Mega? (b) as colunas (saldo inicial, entradas por NF, corte no RJ, peça inteira do Rio para Itu, consumo em OP em Itu, perda e sucata, sobra e RETO, ajustes, saldo final, conferência), as abas (resumo por liga × bitola, por contêiner, movimentos, transferências SA/NF, conferência) e o R$ pelo R$/kg do precificador servem para a Inês? (c) na F1 o mês **não é travado** (gerar de novo mostra os lançamentos retroativos)? (d) o botão fica na T04 e quem gera é Análise, Estoque Itu e Admin? A Inês terá usuário (Análise) ou recebe o arquivo? | **Aberta, Eduardo, para levar à Inês.** Proposta padrão: **sim** em (a) a (d); a Inês recebe o arquivo do Renato até ter usuário. Entra na F1 como exportação Excel **depois** da validação; até lá, nada é programado |
| **P44** | R$/kg do precificador obrigatório (Eduardo, 2026-11-18), detalhes que são escolha minha: (a) a mesma trava vale para a **NF só fiscal do corte em Itu (B2)** na T14 (SA confirmado + R$/kg antes de informar a NF)? (b) "SA feito" = SA **Confirmado** (código conferido no Mega), não só "Aguardando Mega"? (c) R$/kg igual a zero conta como não preenchido? (d) depois da NF, o R$/kg pode ser corrigido mas não apagado? | **Aberta, Eduardo.** Proposta padrão: **sim** em (a) a (d); já está assim no sistema. |
