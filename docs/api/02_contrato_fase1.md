# Contrato da API: Fase 1 (especificação v3)

Escrito em 2026-11-03 pelo chat TÉCNICO (BACKEND 2), em resposta ao R022 e para o FRONTEND montar as telas do R023. As convenções (sessão, CSRF, erros, paginação, **prévia `/validar` + gravação com `confirmacoes`**) são as do `01_contrato_api.md` §1 e continuam valendo. A referência executável é o OpenAPI em `/api/docs` (homologação).

Situação: ✅ no ar (commit `e9fe723` em diante) · 📋 contrato definido, ainda não implementado.

## 0. O que muda em relação ao contrato v1

- **Códigos com sufixo.** Quando a mesma validação aparece em mais de um lote da mesma ação, o 2º lote em diante vem com sufixo: `LOTE_TROCADO#2`, `SALDO_INSUFICIENTE#3`. Mande a confirmação com o código **exatamente como veio**.
- **Erros novos:** `400` = ação impossível no estado atual (ex.: cancelar uma solicitação já cortada), com `detail` pronto para mostrar. `409` continua sendo "validação pendente", com o corpo do `/validar`.
- **Perfis:** a API já aplica a matriz §4.1. Perfil sem permissão recebe `403`. **Operação RJ** só enxerga RJ no Rio: em `GET /api/lotes` o filtro `estoque` é forçado para `RJ_NO_RIO`, e lotes de outros estoques respondem `404`.
- **Reservado** (`reservado_kg` em lotes) agora soma as reservas de T17 **e** o peso previsto ainda não cortado das solicitações *Enviadas* e *Parciais*.

## 1. T07 Nova solicitação ✅

### Passo 2: `GET /api/lotes/compativeis` ✅

Parâmetros: `liga` (obrigatório), `formato` (`RETANGULAR`/`REDONDO`), `espessura`, `largura`, `diametro`, `comprimento`, `quantidade`, `estoque` (opcional). Resposta paginada `{ itens: [...], total }` (como `GET /api/lotes`). Traz lotes da liga, **da variação MOD** (spec v3.20, Eduardo, 2026-11-19, confirmado nos dois sentidos: A8 traz A8MOD e A8MOD traz A8; CR8 ↔ CR8MOD; `variacao_mod: true` → selo, também no grupo e nos lotes do grupo; `liga_equivalente: false` nesses) **e das ligas equivalentes** (`liga_equivalente: true` → selo), cuja bitola é **estritamente maior** que a medida acabada em todas as medidas (Eduardo, 2026-11-17: peça 45x600 não recebe lote 45x600; 46x601 serve; redondo: Ø do lote > Ø da peça; com `comprimento` e lote com comprimento na descrição, que não seja múltiplo, o comprimento do lote também precisa ser maior [proposta]; faixa de comprimento, como `2000-6000`, vale pelo maior valor e `aviso_medida` traz o aviso quando a peça não cabe na menor barra, spec v3.40) e com disponível > 0. Cada item tem os campos de `GET /api/lotes` mais `peso_previsto_kg`, `peso_peca_kg`, `sobremetal_pct` (estimados com 5 mm), `substituido_por_id` e `multiplo` (null = material comum; `"1110"` = múltiplo de 1.110 mm). `aviso_medida` (2026-11-17): texto para lote RETO, que não tem medida ("RETO sem medida: confira se é maior que a peça."), null nos demais [proposta]. Ordem: menor sobremetal, depois o mais antigo.

**Sugestão por liga × bitola (spec v3.5, 2026-11-11, R045/R046)** ✅. Parâmetro novo opcional `peso_necessario_kg` (o peso previsto do passo 3). A resposta ganha `grupos` (a lista `itens` continua igual):

```json
{ "grupos": [ { "chave": "H13|RETANGULAR|33X105|", "liga": "H13", "formato": "RETANGULAR", "bitola": "33X105",
    "multiplo": null, "liga_equivalente": false, "peso_previsto_kg": 82.7, "sobremetal_pct": 17.8,
    "peso_necessario_kg": 120.0, "total_disponivel_kg": 140.0, "falta_kg": 0.0, "sobra_kg": 20.0,
    "so_um_estoque": false, "frase": "Necessário 120,0 kg × disponível 140,0 kg: sobra 20,0 kg",
    "estoques": { "ITU": { "disponivel_kg": 40.0, "lotes": [ { "id": 3, "codigo": "L-000003", "estoque": "ESTOQUE_MEGA",
                                                                "conteiner": null, "codigo_mega": 78290, "tipo": "ORIGINAL",
                                                                "saldo_kg": 40.0, "reservado_kg": 0.0, "disponivel_kg": 40.0,
                                                                "indicadores": {} } ] },
                  "RJ_NO_RIO": { "disponivel_kg": 100.0, "lotes": [ ... ] } } } ] }
```

- Grupo = **liga e bitola exatas** (mesmo formato e medidas; 21x202 e 21x203 nunca se juntam), **o mesmo comprimento informado e o mesmo múltiplo** (P28, 2026-11-11: D2 Ø90 ≠ D2 Ø90X2425). `chave` é o texto da linha (ex.: `"H13 33X105"`); o código do Mega não entra. **1.2344 = H13, 1.2379 = D2 e as outras equivalências sem MOD da T22 (ex.: 12746 = 1.2746) ficam no mesmo grupo e contam como a mesma liga** (P28(1), 2026-11-12): `liga_equivalente: false`, sem selo nem "estou ciente" (`LIGA_EQUIVALENTE` não aparece na T07); só equivalência com MOD (que não junta grupo) vem com `liga_equivalente: true`. O grupo só tem `liga_equivalente: true` se todos os lotes forem equivalentes. Cada lote do grupo traz `liga`, `liga_equivalente` e `descricao`. `ITU` junta Estoque Mega e RJ em Itu (cada lote traz `codigo_mega`); `RJ_NO_RIO` lista por contêiner. Estoque sem lote vem com `lotes: []`.
- A8MOD e **CR8MOD** são ligas distintas (P24, P28): nunca entram no grupo de A8/CR8. `codigo_mega` dos lotes vem só no Estoque Mega (o RJ não tem código, spec v3.7 §1.4).
- `peso_necessario_kg` ausente → usa o `peso_previsto_kg` estimado do grupo. `falta_kg`/`sobra_kg` = necessário − total disponível. Nada é escolhido sozinho: a tela deixa marcar lotes de um ou dos dois estoques (ver "Consumo misto").

### Passos 3 e 4: `POST /api/solicitacoes/validar` e `POST /api/solicitacoes` ✅

```json
{ "op": 100592, "liga": "H13",
  "medida": { "formato": "RETANGULAR", "espessura": 30, "largura": 100, "comprimento": 250 },
  "itens": [ { "lote_id": 12, "modo": "CORTAR_RJ", "quantidade": 12,
               "sobremetal_comprimento_mm": 5, "sobremetal_largura_mm": null,
               "bruto": null, "comprimento_barra_mm": null,
               "instrucao": null, "instrucao_processo": "Retificar espessura" } ],
  "prazo": "2026-12-09", "observacao": null,
  "op_manual": null, "enviar": true, "confirmacoes": {} }
```

- `modo`: `CORTAR_RJ` ou `TRAZER_INTEIRA`. Lote em Itu → `MODO_INCOMPATIVEL` (ERRO): a tela usa "Registrar corte em Itu agora" (T13, §5) **[R005]**.
- `sobremetal_*` em branco usam os parâmetros (5 mm). `sobremetal_largura_mm` em branco = o sistema decide: se a peça usa a largura inteira da bitola, 0; senão, 5.
- `bruto` (opcional): dimensões brutas editadas pelo usuário. Em branco, o sistema calcula (bitola + sobremetal).
- `instrucao_processo` (até 300 caracteres): texto livre; várias opções juntas separadas por `"; "` (ex.: `"Retificar espessura; Usar sobras"`). As 4 opções rápidas somam 66 caracteres.
- `instrucao` em branco = sugerida: `"12 PEÇAS COM 255MM COMPRIMENTO"` ou `"TRAZER 01 PEÇA H13 70X610X3905"`.
- `op_manual`: `{ item_codigo, item_descricao, cliente }`, só quando o Mega está fora do ar (aparece `OP_NAO_CONFIRMADA`, ALERTA).
- `liga`: liga pedida. Lote de liga equivalente → `LIGA_EQUIVALENTE` (CIENCIA) **[P18]**.
- `enviar: false` grava rascunho sem exigir justificativas. `enviar: true` exige o `ok`.
- Um item = uma solicitação. Dois lotes para a mesma OP = dois itens no mesmo POST.
- **Peças que cabem no lote** (spec v3.34, Eduardo, 2026-12-22): em `CORTAR_RJ` com `quantidade` > 1, previsto maior que o saldo → `SALDO_INSUFICIENTE` (**ERRO**, "O lote L-… tem 232,0 kg e comporta só 6 das 8 peças (…)", `dados {saldo_kg, solicitado_kg, pecas, pecas_cabem, faltam, por_peca_kg}`), e `resultado.frase` diz quantas cabem em vez de prometer o corte. `GET /api/lotes/compativeis` manda em cada item `medida_bitola` (`{espessura, largura, diametro}`, null no RETO) e `densidade`, para a tela refazer a conta quando o sobremetal muda.
- **Lote consumido por inteiro** (Eduardo, 2026-11-17; desde a v3.34 só com `quantidade` = 1 ou em `TRAZER_INTEIRA`): saldo do lote menor que o previsto da parte dele, mas que cobre o peso da peça acabada sem sobremetal (`peso_peca_kg` das peças desse lote) → `CONSUMO_LOTE_INTEIRO` (CIENCIA, "O lote L-… será consumido por inteiro (41,5 kg); previsto 44,3 kg.", `dados {saldo_kg, previsto_kg, reserva_kg}`); a solicitação grava `peso_previsto_kg` = saldo do lote, que é o que fica reservado e a base da tolerância do peso real no corte. Não cobre nem a peça acabada → `SALDO_INSUFICIENTE` (ERRO) [proposta, P39]. Vale com um ou vários lotes. Cada item de `resultado.efeitos` ganha `reserva_kg` e `consome_lote_inteiro`; a frase diz "consumido por inteiro: X kg (previsto Y kg)".
- **Peças × quantidade da OP** (Eduardo, 2026-11-17): soma das `quantidade` dos itens do POST maior que a quantidade da OP no Mega → `PECAS_ACIMA_OP` (ERRO, "A soma das peças (51) passa da quantidade da OP (50)."); menor → `PECAS_ABAIXO_OP` (ALERTA, "Faltam N peça(s) da OP (x de y)."), só quando todos os itens são `CORTAR_RJ` (em `TRAZER_INTEIRA` a quantidade é de barras). Compara só o pedido atual (não desconta outras solicitações da mesma OP, que já geram `OP_DUPLICADA`); sem quantidade da OP (Mega fora do ar), não compara; edição de rascunho e troca de lote não comparam.
- **`consumo_misto`** (bool, padrão false; spec v3.5 T07, P26 opção A, decisão do Eduardo de 2026-11-11) ✅: marca que a OP também consome lote de **Itu**. A parte do RJ é esta solicitação (modo `CORTAR_RJ`/`TRAZER_INTEIRA`); a parte de Itu **não** entra no POST: a tela abre a T13 ("Registrar corte em Itu agora") com a mesma OP, o lote de Itu, `previsto_kg` da parte e `consumo_misto: true`. A segunda parte não gera `OP_DUPLICADA` quando a primeira foi marcada (registro sem a marca continua gerando). `OP_DUPLICADA` olha solicitações, SAs e cortes em Itu da OP (desde 2026-12-02 também o corte do Estoque Mega, que não tem SA; corte com o `CONSUMO_OP` estornado não conta): "Já existe solicitação, SA ou corte em Itu para esta OP." A conta "faltam X kg para a OP" fica na tela, com o quadro de sugestão (aviso, não bloqueia).

Resposta do `/validar` (`resultado`):

```json
{ "frase": "OP 100592: 12 peça(s), 82,7 kg previstos do lote L-000012 (H13 33X105 / CH33K), sobremetal 17,8 %. O peso previsto fica reservado no lote.",
  "efeitos": [ { "lote": "L-000012", "lote_id": 12, "material": "H13 33X105", "conteiner": "CH33K",
                 "modo": "CORTAR_RJ", "quantidade": 12,
                 "bruto": { "espessura": 33, "largura": 105, "diametro": null, "comprimento": 255 },
                 "sobremetal_largura_mm": 0, "usa_largura_inteira": true, "comprimento_corte_mm": 255,
                 "peso_peca_kg": 70.2, "peso_previsto_kg": 82.70, "sobremetal_pct": 17.8,
                 "instrucao": "12 PEÇAS COM 255MM COMPRIMENTO", "saldo_kg": 1000.0 } ],
  "op": { "numero": 100592, "item_codigo": 777, "item_descricao": "...", "cliente": "...", "pedido": "1-4521",
          "situacao": "AB", "confirmada_mega": true } }
```

Ocorrências possíveis: `OP_INEXISTENTE`, `OP_ENCERRADA`, `OP_SITUACAO_DESCONHECIDA` (ALERTA), `OP_NAO_CONFIRMADA` (ALERTA), `OP_DUPLICADA`, `MODO_INVALIDO`, `MODO_INCOMPATIVEL`, `LOTE_SEM_SALDO`, `DIMENSOES_INCOMPLETAS`, `BITOLA_MENOR_QUE_PECA` (desde 2026-11-17 também quando a bitola é **igual** à peça em alguma medida: "A bitola precisa ser maior que a peça em todas as medidas."), `COMPRIMENTO_MENOR_QUE_PECA` (ERRO, 2026-11-17 [proposta]: lote com comprimento na descrição igual ou menor que o da peça; faixa vale pelo maior), `COMPRIMENTO_EM_FAIXA` (ALERTA, spec v3.40: a peça só cabe nas barras maiores do lote), `SOBREMETAL_ACIMA_TOLERANCIA`, `SALDO_INSUFICIENTE`, `USA_SALDO_RESERVADO`, `DESTINACAO_n`, `LIGA_EQUIVALENTE`, `LIGA_DIFERENTE` (CIENCIA, ver R024), `ITEM_SUBSTITUIDO` (ALERTA, com `dados.substituto_id`).

Gravou: `201` com `{ "solicitacoes": [ <detalhe> ] }`. O detalhe e o item da lista (§2) trazem `consumo_misto`: `null` ou `{ "itu_kg": 40.0, "rj_kg": 100.0, "texto": "OP com consumo misto: Itu 40,0 kg + RJ 100,0 kg" }` (RJ = peso real já cortado das solicitações marcadas da OP, ou o previsto enquanto não cortadas; Itu = consumo dos cortes em Itu marcados da OP). O Excel de solicitações ganha a coluna "Consumo misto".

### Rascunho

- `PUT /api/solicitacoes/{id}`: mesmo corpo, **um** item, só em `RASCUNHO`. `enviar: true` envia.
- `POST /api/solicitacoes/{id}/enviar` `{ confirmacoes }`: envia o rascunho como está.
- Excluir rascunho = `POST /api/solicitacoes/{id}/cancelar`.

## 2. T08 Solicitações ✅

`GET /api/solicitacoes?situacao=ENVIADA&situacao=CORTADA_PARCIAL&op=&cliente=&liga=&conteiner=&de=&ate=&somente_atrasadas=` (paginado; `liga` por "contém", como em `/api/lotes`). Situações: `RASCUNHO`, `ENVIADA`, `MATERIAL_INSUFICIENTE`, `CORTADA_PARCIAL`, `CORTADA`, `EM_COP`, `SA_PRONTO`, `EM_TRANSITO`, `AGUARDANDO_CORTE_ITU`, `CONCLUIDA`, `CANCELADA`. Operação RJ não vê rascunhos.

Item da lista:

```json
{ "id": 7, "numero": "S-000007", "data": "2026-11-03", "op": 100592, "item_codigo": 777, "item_descricao": "...",
  "cliente": "...", "pedido": "1-4521", "op_confirmada_mega": true,
  "lote": { "id": 12, "codigo": "L-000012", "liga": "H13", "bitola": "33X105", "conteiner": "CH33K",
            "estoque": "RJ_NO_RIO" },
  "modo": "CORTAR_RJ", "quantidade": 12, "pecas_cortadas": 0, "peso_previsto_kg": 82.7, "peso_real_kg": null,
  "reserva_kg": 82.7, "prazo": "2026-12-09", "instrucao": "...", "instrucao_processo": null,
  "situacao": "ENVIADA", "encerrada_saldo_pendente": false, "motivo": null,
  "dias_em_aberto": 0, "atraso": "NORMAL", "cops": [], "enviada_em": "...", "consumo_misto": null }
```

`atraso`: `NORMAL` (até 7 dias), `ATENCAO` (até 15), `ATRASADO` ou `null` (fora das situações Enviada/Parcial/Material insuficiente).

`GET /api/solicitacoes/{id}`: o item acima mais `medida_acabada`, `sobremetal_*`, `bruto`, `peso_peca_kg`, `sobremetal_pct`, `comprimento_barra_mm`, `observacao`, `confirmacoes`, `cortes[]` (`id, lote, lote_id, pecas, peso_real_kg, comprimento_barra_mm, data_corte, estornado, cop, cop_item_id`) e `sas[]`.

Ações (Estoque Itu):

| Botão | Endpoint | Quando |
|---|---|---|
| Cancelar | `POST /{id}/cancelar` `{ motivo }` | Rascunho, Enviada, Material insuficiente, sem corte |
| Trocar lote [R003] | `POST /{id}/trocar-lote/validar` e `POST /{id}/trocar-lote` `{ lote_id, confirmacoes }` | Material insuficiente → volta Enviada com nova reserva |
| Encerrar com saldo pendente [R004] | `POST /{id}/encerrar` `{ justificativa }` (não vazia; sem mínimo desde 2026-11-17) | Parcial → Cortada, libera a reserva do restante |
| Trocar OP [R007] | `POST /{id}/trocar-op` `{ op, justificativa }` | Resposta traz `avisos[]` ("ajustar o SA no Mega") se o SA já estava confirmado |
| Duplicar | `POST /{id}/duplicar` | Cria um rascunho igual (`201`) |

## 3. T09 Fila RJ e T10 Registrar corte ✅

- `GET /api/fila-rj` (Operação RJ e Estoque Itu): lista de itens no formato do §2, Enviadas e Parciais, por prazo. O item traz `em_processo` (bool, v3.28). Desde 2026-12-15 (v3.32) o `lote` do item traz também `saldo_kg` (saldo em estoque do lote, para a folha impressa).
- `POST /api/solicitacoes/{id}/em-processo` `{ em_processo: true | false }` (Operação RJ; v3.28): marca ou desmarca; devolve o item do §2. Repetir o mesmo valor não dá erro. Só com a solicitação `ENVIADA`; senão, 400. Trocar lote e trocar OP voltam a `false`.
- `POST /api/solicitacoes/{id}/material-insuficiente` `{ observacao }` (≥ 10, Operação RJ).
- `POST /api/solicitacoes/{id}/corte/validar` e `POST /api/solicitacoes/{id}/corte` (Operação RJ):

```json
{ "linhas": [ { "lote_id": 12, "pecas": 8, "peso_real_kg": 55.0, "comprimento_barra_mm": null },
              { "lote_id": 31, "pecas": 4, "peso_real_kg": 27.6 } ],
  "data_corte": "2026-11-03", "observacao": null, "confirmacoes": {} }
```

Várias linhas = "Usar outro lote / dividir". Ocorrências: `SITUACAO_INVALIDA`, `DATA_CORTE_INVALIDA` (hoje até 7 dias atrás), `PECAS_ACIMA_SOLICITADO` (ALERTA), `LOTE_FORA_DO_RJ`, `SALDO_INSUFICIENTE`, `BITOLA_MENOR_QUE_PECA`/`COMPRIMENTO_MENOR_QUE_PECA` (lote trocado; bitola estritamente maior desde 2026-11-17), `LIGA_DIFERENTE` (ERRO no corte), `LOTE_TROCADO` (CIENCIA; o Fabiano é avisado), `DESTINACAO_n`, `EXCESSO_TOLERANCIA` / `ABAIXO_PREVISTO` (só no modo corte, sobre o previsto proporcional às peças, **5 %**; **peça inteira não tem faixa de 5 % nem de 8 % aqui**). **Peça inteira:** `BARRA_MAIS_LEVE_QUE_PECA` (ALERTA, não bloqueia; P26 item 2a, decisão do Eduardo de 2026-11-11) quando o peso da barra é menor que o previsto da peça (proporcional às peças): "A barra (800,0 kg) pesa menos do que a peça prevista (837,0 kg); confira a pesagem ou a bitola." `resultado.efeitos[]` traz `antes_kg`/`depois_kg` por lote e `resultado.previsto_kg`. Gravou: `201` com o detalhe da solicitação.

## 4. T11 COP ✅ (Operação RJ altera; Estoque Itu e Análise consultam)

| Ação | Endpoint |
|---|---|
| Lista | `GET /api/cops?situacao=` |
| Próximo número | `GET /api/cops/proximo-numero` → `{ numero }` |
| Cortes prontos (fora de COP) | `GET /api/cops/cortes-prontos` → `[{ liberacao_id, solicitacao_id, op, cliente, material, lote, modo, pecas, peso_kg, data_corte }]` |
| Novo COP | `POST /api/cops` `{ numero?, observacao? }` |
| Detalhe | `GET /api/cops/{id}` |
| Adicionar cortes | `POST /api/cops/{id}/itens` `{ liberacao_ids: [] }` (só Aberto) |
| Remover item | `DELETE /api/cops/{id}/itens/{item_id}` (só Aberto) |
| Fechar COP [P13] | `POST /api/cops/{id}/fechar` → gera uma linha de SA por item e avisa Itu |
| Reabrir | `POST /api/cops/{id}/reabrir` `{ justificativa }` (só sem SA confirmado; apaga as linhas de SA ainda não confirmadas) |
| Excluir (2026-11-25, spec v3.23) | `POST /api/cops/{id}/excluir` `{ motivo? }` → `204`. Só quem criou o COP (`criado_por_id`) ou Admin; os demais `403`. Só `ABERTO` ou `FECHADO` sem SA confirmado, senão `400`. Apaga os itens (os cortes voltam a `cortes-prontos`) e as linhas de SA não confirmadas; recalcula as solicitações; avisa o Estoque Itu (`COP_EXCLUIDO`) se estava fechado; auditoria `COP_EXCLUIDO` |
| Editar item (2026-11-25, spec v3.24) | `POST /api/cops/{id}/itens/{item_id}/validar` (prévia) e `PATCH /api/cops/{id}/itens/{item_id}` `{ op?, pecas?, peso_kg?, motivo?, confirmacoes }` → COP com itens. Campo ausente ou null = não muda. Operação RJ e Admin; só COP `ABERTO` (gravar com outro estado: `400`). Ocorrências: `SEM_MUDANCA`, `SALDO_INSUFICIENTE`, `OP_INEXISTENTE`/`OP_ENCERRADA` (ERRO); `OP_DUPLICADA` e as de tolerância do peso (CIENCIA); `OP_TROCADA`, `SA_CONFIRMADO`, `AJUSTE_SALDO`, `PECAS_ACIMA_SOLICITADO`, `SOLICITACAO_PARCIAL`, `OP_NAO_ABERTA` (ALERTA). A OP muda na solicitação inteira; a diferença de peso vira `AJUSTE_INVENTARIO` com `liberacao_id` (não estornável: `estornavel=false` no extrato, `400` no estorno); avisa o Estoque Itu (`CORTE_CORRIGIDO`); auditoria `COP_ITEM_EDITADO` |
| NF | `POST /api/cops/{id}/nf` `{ numero, emitente?: "FIO_CERTO", data?, item_ids? }` (lançamento novo só Fio Certo desde 2026-11-17; omitido = `FIO_CERTO`; outro valor → 422. NFs já gravadas com `MEDIO_VALE`, `OUTRO` ou o texto da carga continuam aparecendo como vieram); sem `item_ids` vale para todos ("NF diferente para itens selecionados" = com `item_ids`). **Desde 2026-11-18 (spec v3.16 T11):** 400 se algum item alvo não tem SA `CONFIRMADO` ou não tem `rs_kg` > 0 na T14 (mensagem com quantos faltam de cada) |
| Enviar | `POST /api/cops/{id}/enviar/validar` e `POST /api/cops/{id}/enviar` (`SA_PENDENTE`, `PRECIFICADOR_PENDENTE` (2026-11-18), `NF_PENDENTE`, `COP_NAO_FECHADO`; todos ERRO, com `dados.itens`) |

COP: `{ id, numero, situacao, data, fechado_em, enviado_em, qtd_itens, peso_total_kg, nfs[], observacao, criado_por_id, criado_por, itens[] }` (`criado_por_id`/`criado_por`: quem abriu, desde 2026-11-25; `null` no COP da carga). `situacao`: `ABERTO`, `FECHADO`, **`AGUARDANDO_NF`** (derivada: fechado com todos os SAs confirmados **e** com `rs_kg` > 0, 2026-11-18; o aviso `COP_SA_PRONTO` ao RJ sai quando o COP chega nesse ponto, pela confirmação do último SA ou pelo último R$/kg), `ENVIADO`, `RECEBIDO_PARCIAL`, `RECEBIDO`. Item: `{ id, liberacao_id, solicitacao_id, op, item_codigo, cliente, material, conteiner, lote, modo, pecas, peso_kg, situacao (EM_COP/EM_TRANSITO/RECEBIDO), sa: {id, situacao, sa_codigo, rs_kg, valor_precificador}|null (`rs_kg`/`valor_precificador` desde 2026-11-18; `null` sem R$/kg), nf, peso_conferido_kg, lote_itu_id, divergencias[] }`.

## 5. T12 Receber COP ✅ (Estoque Itu)

- `GET /api/recebimentos`: COPs Enviados e Recebidos parcial.
- `POST /api/cops/{id}/receber/validar` e `POST /api/cops/{id}/receber`: `{ itens: [{ cop_item_id, peso_conferido_kg? }], confirmacoes }`. Diferença acima de 2 % → `DIVERGENCIA_TRANSPORTE_<cop_item_id>` (CIENCIA, não bloqueia). Item não enviado continua em trânsito e o COP fica `RECEBIDO_PARCIAL`. Peça inteira cria o lote **RJ em Itu** filho (`itens[].lote_itu_id`) e a solicitação fica *Aguardando corte em Itu*; peça cortada fica *Concluída*.
- `POST /api/cops/{id}/divergencias` `{ cop_item_id, tipo: FALTANDO|DANIFICADO|PESO_DIFERENTE, pecas?, kg?, observacao }` → `201`. Avisa o RJ e o Admin.

## 6. T13 Corte em Itu ✅ (Estoque Itu)

- `GET /api/cortes-itu/sugestao?op=` → `{ lote_id, lote }`: peça inteira recebida para a OP.
- `POST /api/cortes-itu/validar` e `POST /api/cortes-itu`:

```json
{ "op": 100508, "lote_id": 5, "consumo_kg": 104.5, "sobra_kg": 12, "sobra_na_bitola": false, "pecas": 128,
  "peso_usado_kg": 117, "previsto_kg": null, "data_corte": null, "observacao": null, "op_manual": null,
  "confirmacoes": {} }
```

- `consumo_kg` **opcional** (2026-12-02): `null` = vale o previsto (`previsto_kg` ou o da solicitação da peça inteira); `resultado.consumo_kg` diz o que vai baixar e `resultado.consumo_pelo_previsto` (bool) se veio do previsto (a frase começa com "Consumo da OP sem pesagem: vale o peso previsto, X kg."; a tolerância não é conferida). Sem consumo e sem previsto → `CONSUMO_OBRIGATORIO` (ERRO).
- `peso_usado_kg`: peso do material antes do corte (barra/pedaço usado). Em branco = saldo do lote. **Perda = usado − consumo − sobra.**
- `previsto_kg`: vem do T07 "Registrar corte em Itu agora". Para a peça inteira recebida, o sistema usa o previsto da solicitação.
- No `resultado`: `perda_kg`, **`perda_pct`** (% do material usado), **`perda_max_pct`** (parâmetro `PERDA_CORTE_MAX_PCT`, 6), **`perda_max_kg`**, **`peso_usado_kg`** (2026-11-04, R024; `perda_esperada_kg` saiu), `previsto_kg`, `gera_sa` (lote fiscal RJ que não é o 1º corte da peça inteira da mesma OP), `instrucao_mega` (lote Mega: "Baixar 105,0 kg do código 78290 na OP 100508. Transferir 12,0 kg do código 78290 para o código 1698 (IMP-H13 RETO).").
- **Tolerância (spec v3.5, P22(a))** ✅: lote **fiscal RJ em Itu** (peça inteira recebida, sobra e RETO RJ em Itu) usa `TOLERANCIA_EXCESSO_RJ_INTEIRO_PCT` (**8 %**); lote do **Estoque Mega** usa `TOLERANCIA_EXCESSO_PCT` (5 %). `resultado.tolerancia_excesso_pct` diz qual valeu; `EXCESSO_TOLERANCIA` tem `dados.limite_pct` e `dados.limite_de` e a mensagem termina com "Limite: 8 % para material do RJ." (ou "5 % para lote do Estoque Mega"). Redondo segue a mesma regra (Ø da barra, comprimento + 5 mm). **Não há SA complementar** do excesso na peça inteira (P26 2b): o SA da peça inteira continua com o previsto.
- **`consumo_misto`** (bool, padrão false) no corpo: parte de Itu de uma OP com consumo Itu + RJ (ver §1). Volta em `resultado.consumo_misto` e no 201.
- Ocorrências: `OP_INEXISTENTE`, `OP_ENCERRADA`, `OP_NAO_CONFIRMADA`, `LOTE_FORA_DE_ITU`, `PESO_INVALIDO`, `SALDO_INSUFICIENTE`, `EXCESSO_TOLERANCIA`, `ABAIXO_PREVISTO`, `SOMA_MAIOR_QUE_LOTE`, `PERDA_CORTE_ALTA` (CIENCIA quando a perda passa de `PERDA_CORTE_MAX_PCT` % do material usado; `dados`: `perda_kg`, `perda_pct`, `limite_kg`, `limite_pct`), `USA_SALDO_RESERVADO`, `DESTINACAO_n`, `DATA_CORTE_INVALIDA`.
- Gravou: `201` com `{ id, op, lote, consumo_kg, sobra_kg, perda_kg, lote_reto: {id, codigo}|null, sa_id, instrucao_mega, ... }`.

### 6.1 Regra do RETO na sobra ✅ (2026-11-17, R063, spec v3.13 T13 e §9; propostas padrão da P35; migração 0010)

Vale quando `sobra_kg > 0` e `sobra_na_bitola: false` (sobra na bitola continua no lote, nada muda). Campos novos no corpo:

```json
{ "sobra_na_bitola": false, "sobra_espessura_mm": 40, "sobra_largura_mm": 200,
  "sobra_diametro_mm": null, "sobra_vai_para_reto": null, "conferi_regra_reto": true }
```

- **Placa/blooming** (lote `RETANGULAR` ou `RETO`): `sobra_espessura_mm` (E) e `sobra_largura_mm` (L) obrigatórios. E ≤ `RETO_ESP_LIMITE` (50) e L < `RETO_LARG_MAX_ATE_LIMITE` (200), ou E > 50 e L < `RETO_LARG_MAX_ACIMA` (250) → **RETO** (como antes: lote RETO filho, `GERA_RETO`, transferência no "Fazer no Mega"); senão → **lote novo** com a medida E × L (tipo `SOBRA`, mesma liga e contêiner, filho do lote de origem, movimento `GERA_SOBRA`, no mesmo estoque). E e L valem como digitados (E > L só avisa).
- **Redondo:** a regra não se aplica [P35(d)]. `sobra_vai_para_reto` obrigatório (true = RETO; false = lote novo com `sobra_diametro_mm`, obrigatório nesse caso).
- **`conferi_regra_reto: true`** obrigatório (caixa "Conferi a regra do RETO") nos dois casos. Sem sobra fora da bitola o campo é ignorado; `null` ou ausente vale como caixa não marcada (2026-12-01: `null` dava 422 e travava todo corte em Itu sem sobra fora da bitola).
- Ocorrências novas: `MEDIDA_SOBRA_OBRIGATORIA` (ERRO), `SOBRA_DESTINO_OBRIGATORIO` (ERRO, redondo sem escolha), `REGRA_RETO_NAO_CONFERIDA` (ERRO, caixa desmarcada), `REGRA_RETO` (ALERTA, placa: texto da regra + resultado; `dados.destino`), `MEDIDA_SOBRA_INVERTIDA` (ALERTA, E > L).
- `resultado.regra_reto` (null sem sobra fora da bitola), para a tela mostrar a regra e o resultado **antes de gravar**:

```json
{ "aplicavel": true, "formato": "PLACA", "limites": { "esp_limite_mm": 50, "larg_max_ate_limite_mm": 200,
  "larg_max_acima_mm": 250 }, "espessura_mm": 40, "largura_mm": 200, "diametro_mm": null,
  "destino": "LOTE_NOVO", "vai_para_reto": false,
  "texto_regra": "Regra do RETO: espessura até 50 mm → largura abaixo de 200 mm; espessura acima de 50 mm → largura abaixo de 250 mm.",
  "texto_resultado": "Sobra 40 × 200 mm: largura de 200 mm ou mais (espessura até 50 mm) → não vai para RETO; vira lote novo com a medida da sobra.",
  "conferida": true }
```

  `formato`: `PLACA` | `REDONDO` (`aplicavel: false`). `destino`: `RETO` | `LOTE_NOVO` | null (faltam dados).
- `resultado.frase` diz o lote novo ("Novo lote H13 40X200 com 12,0 kg (sobra fora da regra do RETO), origem …"); `efeitos` ganha `(novo lote H13 40X200)`.
- **Estoque Mega, lote novo:** `instrucao_mega` só tem a baixa na OP (sem transferência). O lote novo não tem código próprio: `codigo_mega` dele (em `/api/lotes`) é o do lote de origem, e o saldo conta nesse código na T16 e na T15 (o kg continua nesse código no Mega). O próximo corte desse lote baixa do mesmo código.
- `201` ganha: `lote_sobra: {id, codigo, bitola}|null`, `sobra_destino` (`RETO` | `LOTE_NOVO` | null), `sobra_espessura_mm`, `sobra_largura_mm`, `sobra_diametro_mm`.
- Parâmetros novos da T23 (§10): `RETO_ESP_LIMITE` = 50, `RETO_LARG_MAX_ATE_LIMITE` = 200, `RETO_LARG_MAX_ACIMA` = 250 (mm; `PATCH /api/parametros/{chave}`, só Admin).

## 7. T14 SA ✅ (Estoque Itu altera os dados; Cadastro de SA grava o código; Financeiro grava o `rs_kg`; Operação RJ e Análise consultam; §16.9)

- `GET /api/sas?situacao=&origem=&op=&cop=&nao_exportados=&de=&ate=`: `de`/`ate` (AAAA-MM-DD, 2026-12-16, aba Confirmados) filtram pela `data` do SA, inclusive; também em `/api/exportar/sas.xlsx`. Sem filtro, traz os não confirmados. A resposta tem `cops_aguardando_sa[]` (para o topo da tela) e `itens[]`:

```json
{ "id": 3, "origem": "COP", "situacao": "PENDENTE", "data": "2026-11-03", "op": 100592, "cliente": "...",
  "item_codigo": 777, "item_descricao": "...", "pedido": "1-4521", "material": "H13", "dimensao": "33X105",
  "conteiner": "CH33K", "quantidade": 12, "peso_kg": 85.0, "rs_kg": null, "valor_precificador": null, "tx_custo_fixo": 1.4,
  "sa_codigo": 50001, "sa_codigo_sugerido": 50001, "sa_novo": false, "outros_codigos": [39294],
  "sa_descricao": "...", "ncm": "...", "icms": "...", "ipi": "...", "nf": { "numero": "556", "emitente": "FIO_CERTO" },
  "cop": { "id": 1, "numero": 601, "situacao": "FECHADO" }, "solicitacao_id": 7, "lote_id": 12,
  "exportado_renato_em": null, "alterado_apos_exportar": false, "atrasado": false }
```

- `PATCH /api/sas/{id}` com `rs_kg` > 0 em SA `PENDENTE`/`PREPARADO` (código ainda não gravado; SA da carga não entra) → **400** "Grave primeiro o código do SA: o PREÇO/KG só pode ser gravado depois dele." (2026-12-02). O aviso `SA_AGUARDANDO_PRECIFICADOR` ao Financeiro sai quando o código é gravado (antes: no fechamento do COP e no corte em Itu).
- `valor_precificador` = PREÇO/KG (`rs_kg`) × `tx_custo_fixo` × peso ÷ quantidade, em centavos; `tx_custo_fixo` é a taxa gravada no SA junto com o PREÇO/KG (sem ela, a da T23 `TX_CUSTO_FIXO`) (2026-12-02).
- `ncm`, `ipi` e `sa_descricao` vazios são preenchidos pelo cadastro do produto no Mega no `POST /codigo` e na verificação de 30 min, mesmo antes da entrada da carga (2026-12-29).
- `sa_novo: true` → linha "SA novo – cadastrar no Mega". `atrasado: true` → vermelho (48 h sem confirmação).
- `avisos[]` (R026, v3.1; aviso cinza, não bloqueia): `{ codigo, nivel: "ALERTA", mensagem, … }`. `NF_DIFERENTE_MEGA` (NF informada ≠ NF da entrada do SA no Mega; traz `nf`, `nf_mega`) e `IPI_DIFERENTE_MEGA` (IPI do histórico ≠ IPI do NCM no Mega; traz `ipi`, `ipi_mega` em %). `IPI_DIFERENTE_MEGA` também aparece como ALERTA no `/codigo/validar`; `NF_DIFERENTE_MEGA` também no `/cops/{id}/enviar/validar` (com `dados.itens`).
- **SA só fecha com o precificador (spec v3.19, 2026-11-19):** a linha só vira `CONFIRMADO` com o SA achado no Mega **e** `rs_kg` > 0 (fora `origem: "CARGA"`). Achado no Mega sem `rs_kg`, fica `AGUARDANDO_MEGA` com `"sa_no_mega": true`; o `PATCH` que grava o `rs_kg` fecha a linha na hora (sem ler o Mega de novo) e devolve `situacao: "CONFIRMADO"`. Campos novos em cada item: `sa_no_mega` (bool) e `precificador_obrigatorio` (bool, `false` só no histórico da carga). Gravar outro código apaga o que o Mega disse do anterior. Desde 2026-12-15 (v3.32): `lote_codigo` (texto) e `lote_sem_origem` (bool: o lote veio da carga sem origem e o SA ainda está sem `conteiner`); `POST /api/lotes/{id}/atribuir-origem` preenche o `conteiner` dos SAs do lote que estavam sem.
- `PATCH /api/sas/{id}` `{ rs_kg, sa_descricao, ncm, icms, ipi, pedido, quantidade, peso_kg }` (Estoque Itu: tudo menos `rs_kg`, que dá **403**; Financeiro: só `rs_kg`; Admin: tudo; Análise e Cadastro de SA: 403; confirmado: só `rs_kg`). **`rs_kg` é obrigatório antes da NF** (spec v3.16): com NF já informada, ou com a linha `CONFIRMADO` (v3.19), `rs_kg: null`/`0` → 400 (corrigir pode, apagar não).
- Vista por COP (2026-11-18): a T14 filtra com `cop=<número do COP>` e agrupa no frontend por `cop.numero` (linhas sem `cop` = corte em Itu / B2).
- `POST /api/sas/preparar` `{ ids }` → Preparado.
- `POST /api/sas/{id}/codigo/validar` e `POST /api/sas/{id}/codigo` `{ sa_codigo, confirmacoes }`: `SA_CODIGO_TROCADO` (CIENCIA) se diferente do sugerido. Fica *Aguardando Mega* e o sistema já tenta confirmar. **Quem pode (2026-12-07, spec v3.27):** só **Cadastro de SA** (a Amanda) e Admin; Estoque Itu e Análise: 403.
- `GET /api/mega/sas?texto=` ("Buscar no Mega", 2026-12-10, spec v3.29; qualquer perfil logado, só leitura) → `{ itens: [{ codigo, descricao, data_cadastro, ativo, item_codigo }], limite: 50 }`. Lista os produtos do Mega com descrição "SA …" que contêm o `texto` (maiúscula e minúscula tanto faz; acento conta). Texto só com números é o código do item: os SAs daquele item vêm primeiro, depois os mais recentes (`data_cadastro` = `PRO_DT_INCLUSAO`, `YYYY-MM-DD` ou `null`). `item_codigo` = item lido do fim da descrição ("CÓD.3105", "CÓD. 3105", "COD.3105", "CÓD 3105", "- 3105"; `null` se não houver); `ativo: false` quando a descrição tem "INATIVO". Texto com menos de 2 caracteres → **400**. Mega fora do ar → **503** `{ detail, pode_digitar: true }`.
- `POST /api/sas/verificar` `{ ids? }` ("Verificar no Mega agora") → `{ verificados, confirmados, falta_precificador, erro }` (`confirmados` = fechados agora; `falta_precificador` = achados no Mega que esperam o `rs_kg`).
- `POST /api/sas/nf` `{ ids, numero, emitente?, data? }` (`emitente` só `FIO_CERTO`, padrão): NF só fiscal do caminho B2 (linhas `CORTE_ITU`). Desde 2026-11-18 [proposta, P44(a)]: 400 se alguma linha não está `CONFIRMADO` ou não tem `rs_kg` > 0.
- 📋 F1.1: "Exportar pedidos selecionados" e "Exportar SAs novos para o Renato" (Excel, layout da planilha de SA).

### 7.1 Ferramenta de teste "Confirmar SA (teste)" ✅ (2026-11-17, COORDENAÇÃO; só fora de produção)

Para o teste manual dos caminhos A e B na homologação, onde o SA não recebe carga real no Mega (TPM 1, filial 13) e a linha ficaria em *Aguardando Mega*.

- **Ligada só com `MODO_TESTE=true` no `.env` e `APP_ENV` diferente de `prod`** (padrão: desligada). Em produção, ou com a chave ausente, a rota responde **404** (igual a rota inexistente) e não aparece no OpenAPI.
- `GET /api/saude` → `{ "status": "ok", "modo_teste": true|false }` e `GET /api/auth/eu` (e a resposta do login) ganham `"modo_teste": true|false`. O FRONTEND mostra o botão **"Confirmar SA (teste)"** na T14 só se `modo_teste` for `true` **e** o perfil for ADMIN.
- `POST /api/sas/{id}/confirmar-teste` `{ "sa_codigo": 50001 }` (opcional; obrigatório se a linha ainda não tem código) — só **ADMIN** (outro perfil: 403). Aceita linha `PENDENTE`, `PREPARADO` ou `AGUARDANDO_MEGA`; já `CONFIRMADO` → 400. Dá o SA como achado no Mega sem ler o Mega e segue igual à confirmação real: com `rs_kg` > 0 fecha (`CONFIRMADO`); sem ele fica `AGUARDANDO_MEGA` com `sa_no_mega: true` até o `PATCH` do `rs_kg` (v3.19) (recalcula a solicitação; aviso `COP_SA_PRONTO` quando todos os SAs do COP ficam prontos). Grava auditoria `SA_CONFIRMADO_TESTE` com `"confirmacao": "confirmação de teste"` e o login do usuário. Resposta: a linha do SA (formato acima) com `"confirmacao_teste": true` (nas outras linhas, `false`), para a tela marcar "(teste)".

## 8. T06 Entrada por NF ✅ (Operação RJ)

- `GET /api/conteineres?busca=` (lista para o campo contêiner) e `GET /api/entradas-nf`.
- `POST /api/entradas-nf/validar` e `POST /api/entradas-nf`:

```json
{ "numero": "12345", "data": "2026-11-03", "fornecedor": "EASON", "conteiner": "CH50XY",
  "itens": [ { "liga": "H13", "formato": "RETANGULAR", "espessura": 50, "largura": 610, "diametro": null,
               "descricao_nf": "...", "pecas": 4, "peso_kg": 9000, "comprimento": "2800-6000", "custo_kg": null } ],
  "confirmacoes": {} }
```

`comprimento` (opcional) faz parte da identidade do material (P28(2), R053(3), 2026-11-12): com comprimento (`"2425"`, faixa `"2800-6000"`, "mm" e espaços ignorados), o lote vai para o item "<liga> <bitola>X<comprimento>" (linha própria na T04/T07, `chave_material` com o comprimento); sem comprimento, para o item sem comprimento.

Ocorrências: `NF_DUPLICADA`, `SEM_ITENS`, `LIGA_DESCONHECIDA#n`, `BITOLA_INCOMPLETA#n`, `PESO_TEORICO_DIFERENTE#n` (ALERTA, > 20 %). Gravou: `201` com `{ id, numero, fornecedor, data, conteiner, itens: [{ lote_id, ... }] }`; cada item vira um lote RJ no Rio.

## 9. T17, T18 e T05 ✅

- `POST /api/lotes/{id}/destinacoes` `{ tipo: RESERVA|RESTRICAO, descricao, kg?, validade? }` (Estoque Itu, Análise) e `POST /api/destinacoes/{id}/encerrar`.
- `POST /api/lotes/{id}/ajuste/validar` e `POST /api/lotes/{id}/ajuste` `{ saldo_contado_kg, justificativa }` (Estoque Itu; justificativa não vazia, sem mínimo desde 2026-11-17, vazia → 400).
- `POST /api/movimentos/{id}/estorno` `{ justificativa }` (1 a 500 caracteres desde 2026-11-17; Estoque Itu; Operação RJ só o próprio corte). Corte RJ só antes de entrar em COP; o estorno do corte devolve a solicitação para Enviada/Parcial.
- `POST /api/lotes/{id}/atribuir-origem` `{ conteiner, lote_pai_id?, justificativa }` (Estoque Itu) **[P07]**.

## 10. T23 Parâmetros e notificações ✅

- `GET /api/parametros` → `[{ chave, valor, tipo, descricao, atualizado_em }]`; `PATCH /api/parametros/{chave}` `{ valor }` (Admin).
- Migração **0008** (2026-11-11) cria `TOLERANCIA_EXCESSO_RJ_INTEIRO_PCT` = 8 (T13, material inteiro do RJ, P22(a)) e `SA_JANELA_ANTES_DIAS` = 7 (confirmação do SA no Mega a partir de N dias antes da data do SA, P24; antes fixo no código).
- `GET /api/notificacoes?somente_nao_lidas=` → `{ itens: [{ id, tipo, texto, link, criado_em, lida }], nao_lidas }`; `POST /api/notificacoes/{id}/lida`; `POST /api/notificacoes/lidas`. O `link` aponta para a rota de tela sugerida (`/fila-rj?solicitacao=7`, `/sa?cop=601`, `/cops/1`, `/recebimentos/1`, `/solicitacoes/7`).

## 10.1 Mega: sincronização e OP ✅ (2026-11-03, chat BANCO E TESTES)

- `POST /api/mega/sincronizar` (Estoque Itu, Análise, Admin) → `{ estoque: <sync>, sa: <sync> }`; `409` se já houver uma rodando. `<sync>` = `{ id, tipo: ESTOQUE|SA, gatilho: AGENDADA|MANUAL, situacao: OK|ERRO, iniciado_em, terminado_em, ultimo_lancamento, detalhes }`.
- `GET /api/mega/sincronizacoes?limite=20` → `{ ultima_ok, itens[] }` (para "Mega atualizado em …").
- `GET /api/mega/op/{n}`: também `pedido`, `cliente_codigo`, `tipo`, `estrutura[]` (R027).
- `GET /api/mega/sas?texto=`: busca de SA no cadastro do Mega (§7, 2026-12-10).

## 11. T03 Painel com pendências ✅ (2026-11-04)

`GET /api/painel/pendencias` (todos os perfis; o Admin recebe todos os grupos). A barra de estoque continua em `GET /api/painel/resumo`.

```json
{ "perfil": "ESTOQUE",
  "grupos": { "ESTOQUE": [ { "codigo": "SA_SEGURANDO_COP", "titulo": "SAs pendentes segurando COP no RJ",
                             "quantidade": 1, "nivel": "ALERTA", "link": "/sa", "itens": [ { ... } ] } ] },
  "atrasos": { "NORMAL": 5, "ATENCAO": 1, "ATRASADO": 1 },
  "divergencias_mega": { "quantidade": 3, "limite_kg": 5 },
  "ultima_sincronizacao": { "terminado_em": "2026-11-04T13:00:41-03:00", "situacao_ultima_tentativa": "OK" } }
```

- `nivel`: `ALERTA` (destacar) ou `NORMAL`; com `quantidade` 0 vem sempre `NORMAL`. `itens` traz no máximo 10 (o `link` abre a lista completa). A ordem dos grupos é a ordem de exibição.
- **ESTOQUE** (Fabiano, Matheus): `SA_SEGURANDO_COP` (itens `{cop_id, cop, sas_pendentes, precificador_pendentes, itens, fechado_em}`; desde 2026-11-18 o COP fica aqui até ter SA confirmado **e** R$/kg em todos os itens, sempre no topo), `COP_EM_TRANSITO` (COPs no formato da lista do §4), `PECA_INTEIRA_AGUARDANDO_CORTE` e `MATERIAL_INSUFICIENTE` (solicitações `{id, numero, op, cliente, quantidade, prazo, situacao, atraso, dias_em_aberto, material, conteiner}`), `SA_SEM_CONFIRMACAO` (`{id, op, situacao, sa_codigo, criado_em}`, passou do prazo de 48 h).
- **OPERACAO_RJ** (Marcelo): `FILA_CORTE` (por prazo), `FILA_CORTE_ATRASADA`, `CORTES_FORA_DE_COP` (formato de `cortes-prontos`), `COP_ABERTO`, `COP_AGUARDANDO_SA`, `COP_AGUARDANDO_NF`.
- **CADASTRO_SA** (Amanda, §16.9): `SA_SEM_CODIGO`.
- **FINANCEIRO** (Bruna, §16.6): `SA_SEM_PRECIFICADOR`.
- **ANALISE** (Renato): `RESERVA_VENCENDO` (`{destinacao_id, lote_id, lote, tipo, descricao, kg, validade}`, próximos 7 dias), `DIVERGENCIA_MEGA` (itens da T16), `EXCECOES_SEMANA` (`{movimento_id, lote_id, tipo, kg, op, codigos, justificativa, usuario, criado_em}`).
- `atrasos`: solicitações Enviadas, Parciais e com Material insuficiente por faixa (7 / 15 dias). `divergencias_mega.quantidade` vem `null` para a Operação RJ (não enxerga o Estoque Mega).
- **Entradas Mega a classificar (T15)** ainda não existem (F1.1): o grupo não aparece.

## 12. T16 Conciliação com o Mega, versão mínima ✅ (2026-11-04, só leitura)

`GET /api/conciliacao?somente_divergentes=false` (Estoque Itu, Análise, Admin):

```json
{ "limite_kg": 5, "ultima_sincronizacao": "2026-11-04T13:00:41-03:00",
  "totais": { "codigos": 403, "ok": 400, "mega_maior": 2, "mega_menor": 1, "saldo_mega_kg": 219453.8,
              "soma_lotes_kg": 219441.3 },
  "itens": [ { "codigo": 78290, "descricao": "IMP-H13 24X62MM", "saldo_mega_kg": 5210.0, "soma_lotes_kg": 5198.0,
               "diferenca_kg": 12.0, "status": "MEGA_MAIOR", "lotes": 1 } ] }
```

- **`totais` são sempre de todos os códigos** (2026-11-17, R065(2)); `somente_divergentes=true` só filtra `itens`.
- Lote `SOBRA` de medida nova da T13 (§6.1) conta no código do lote de origem.
- Só códigos do catálogo (`item_mp` com código Mega) e só lotes do **Estoque Mega** (ITU/ITU). `diferenca_kg` = Mega − lotes. `status`: `OK` (|diferença| ≤ `DIVERGENCIA_MEGA_KG`), `MEGA_MAIOR`, `MEGA_MENOR`. Ordem: divergentes primeiro, maior diferença primeiro.
- O saldo do Mega é o da última sincronização (06h, 13h ou "Sincronizar agora"); mostrar `ultima_sincronizacao` no topo.
- 📋 F1.1: "Ver movimentos", "Ajustar lote" e "Marcar como explicada".

## 13. Exportações em Excel ✅ (2026-11-04)

Respondem um arquivo `.xlsx` (download direto; `Content-Disposition: attachment`). Mesmos filtros e mesma visibilidade das telas.

| Botão | Endpoint | Filtros |
|---|---|---|
| T04 "Exportar para Excel" (por lote) | `GET /api/exportar/lotes.xlsx` | os de `GET /api/lotes` |
| T04 (agrupado por liga × bitola, 2026-11-11) | `GET /api/exportar/lotes-agrupado.xlsx` (colunas "Liga × bitola" e "Código(s) Itu") | os de `GET /api/lotes` |
| T08 "Exportar" | `GET /api/exportar/solicitacoes.xlsx` | os de `GET /api/solicitacoes` |
| T14 "Exportar pedidos selecionados" | `GET /api/exportar/sas.xlsx?ids=3&ids=4` | `ids`, ou os de `GET /api/sas` |
| T14 "Exportar para Excel" da aba Confirmados (2026-12-16, spec v3.33) | `GET /api/exportar/listagem-faturamento.xlsx?situacao=CONFIRMADO&de=2026-12-15&ate=2026-12-15` (`listagem_faturamento_<AAAAMMDD>_...xlsx`; período `<de>_a_<ate>`; com `cop`, `COP_<n>`) | Sem `sa`: as OPs do filtro (`situacao`, padrão CONFIRMADO; `origem`, `cop`, `op`, `de`, `ate`), por data e COP, no layout da listagem; com `sa`, como antes |
| T14 "Baixar listagem para faturamento" (2026-12-02; botão do COP desde 2026-12-10, spec v3.30: gravar o PREÇO/KG não baixa mais) | `GET /api/exportar/listagem-faturamento.xlsx?sa=3` (`listagem_faturamento_COP_<n>_<AAAAMMDD_HHMM>.xlsx`; sem COP, `..._OP_<op>_...`) | `sa`: qualquer SA do COP; a listagem traz todos os SAs do COP dele. Mesmos perfis do `sas.xlsx`; SA que o perfil não vê dá 404 |

O de SA sai no **layout da planilha de SA** (DATA, OP, CLIENTE, COD. ITEM, MATERIAL, DIMENSÃO, ORIGEM, QTDE, PESO, VALOR PRECIFICADOR, COD.MEGA SEMI ACAB., DESCRIÇÃO, NCM, ICMS, IPI, PEDIDO, NF) mais COP e situação. 📋 F1.1: "Exportar SAs novos para o Renato" com a marca de exportado.

## 14. Avisos automáticos do sino ✅ (2026-11-04)

Gerados pelo agendador (a cada 5 min), **uma vez por documento**, e lidos em `GET /api/notificacoes`. Tipos novos: `SA_SEM_CONFIRMACAO` (Estoque Itu e Admin, passou de 48 h), `SOLICITACAO_ATRASADA` (Estoque Itu e Operação RJ, passou de 15 dias), `RESERVA_VENCENDO` (quem criou a reserva, 7 dias antes; `link` = `/lotes/{id}?destinacao={id}`) e `RESUMO_EXCECOES` (Admin, a partir das 07h, exceções do dia anterior; `link` = `/relatorios/excecoes?dia=AAAA-MM-DD`).

## 15. T15 Entradas Mega a classificar (mínima) ✅ (2026-11-06, migração 0007)

Perfis: lista e detalhe = Estoque Itu, Análise, Admin; criar lote e "Não é entrada" = Estoque Itu e Admin; reabrir = só Admin; Operação RJ recebe 403 em tudo.

A pendência é **por código Mega** e nasce/atualiza/fecha na sincronização (6h, 13h, "Sincronizar agora"): `diferença = saldo Mega − lotes ITU/ITU − explicadas`; acima de `DIVERGENCIA_MEGA_KG` há uma pendência ABERTA. Código que só o Mega tem ("Código novo") só entra se teve entrada (ED) na janela de 120 dias copiada do Mega.

| Endpoint | O que faz |
|---|---|
| `GET /api/entradas-mega?situacao=ABERTA\|RESOLVIDA\|DESCARTADA\|ENCERRADA\|TODAS&busca=` | `{itens, total, limite_kg, abertas, mega_indisponivel, aviso, ultima_sincronizacao}`; ordem: mais antiga primeiro |
| `GET /api/entradas-mega/{id}` | uma pendência |
| `GET /api/entradas-mega/motivos` | `[{codigo, descricao}]` do "Não é entrada" |
| `POST /api/entradas-mega/{id}/criar-lote/validar` e `POST .../criar-lote` | padrão prévia/gravação (§1.5) |
| `POST /api/entradas-mega/{id}/nao-e-entrada` | `{motivo, justificativa}` |
| `POST /api/entradas-mega/{id}/reabrir` | `{justificativa}` (Admin, só Descartada). Se já houver outra ABERTA do mesmo código (0008: só uma por código), a reaberta vira ENCERRADA e os kg voltam para a aberta |

Item da lista: `id, codigo, descricao, situacao, saldo_mega_kg, soma_lotes_kg, diferenca_kg, criado_em` (1ª sincronização em que apareceu = "há quanto tempo"), `ultima_entrada {nf, data, kg, tpm}` (null se não houver), `etiquetas` (`CODIGO_NOVO`, `CODIGO_RETO`), `aviso` (só código RETO), `item {id, liga, formato, bitola, criado_pela_t15}` ou, no código novo, `item_sugerido {legivel, liga, formato, bitola, mensagem}` para o operador conferir, e nas tratadas `motivo`, `motivo_descricao`, `justificativa`, `tratada_por`, `tratada_em`.

**criar-lote** (corpo): `peso_kg` (>0), `conteiner` **ou** `sem_conteiner: true`, `pecas?`, `data_entrada?` (padrão: data da NF no Mega; não pode ser futura), `nf?` (padrão: NF do Mega), `observacao?`, `confirmacoes`. Ocorrências: ERRO `PESO_ACIMA_DA_DIFERENCA` ("O lote não pode ter mais kg do que o Mega tem a mais (X kg). Informe um peso menor ou confira a diferença."), `CONTEINER_OBRIGATORIO`, `CONTEINER_FORMATO`, `DATA_FUTURA`, `ITEM_ILEGIVEL` ("Não consegui ler liga e bitola desta descrição. Peça ao Admin para cadastrar o item no Catálogo (T22)."), `PENDENCIA_TRATADA`; CIENCIA `CONTEINER_REPETIDO` (já existe lote ativo com o mesmo contêiner e material; exige justificativa em `confirmacoes`). A prévia traz em `resultado`: `diferenca_kg`, `diferenca_restante_kg`, `peso_sugerido_kg`, `nf`, `data_entrada` e, no código novo, `item_novo {liga, formato, bitola}`. Gravação: lote ITU/ITU, ATIVO, movimento `ENTRADA` (estornável), `origem_identificada = false` sem contêiner, tipo RETO se o item é RETO; código novo cria o item com `criado_pela_t15 = true`. Peso menor que a diferença mantém a pendência ABERTA com o resto; dentro de `DIVERGENCIA_MEGA_KG` vira RESOLVIDA. Resposta 201: `{lote {id, codigo, peso_kg}, pendencia, diferenca_restante_kg, mensagem}` (mensagem: "Lote L-000123 criado com 1.450,0 kg (código 78290). Diferença restante: 0,0 kg.").

**nao-e-entrada**: `motivo` = `ESTORNO_BAIXA_MEGA | ACERTO_INVENTARIO_MEGA | TRANSFERENCIA_CODIGOS | OUTRO`; `justificativa` não vazia, sem mínimo desde 2026-11-17 (400 "Escreva a justificativa."). A pendência vira DESCARTADA e os kg ficam como diferença explicada (não volta; só o aumento posterior gera nova pendência). Pendência já tratada: 400 "Esta pendência já foi tratada por NOME às HH:MM. Atualize a lista."

Estados: `ABERTA`, `RESOLVIDA`, `DESCARTADA`, `ENCERRADA` (o Mega voltou à tolerância sem ação). Desde a 0008 (R044) o banco garante: estados e motivos só da lista (CHECK) e **uma** ENTRADA ABERTA por código (índice único parcial).

**Painel e T16.** `GET /api/painel/pendencias` ganha `entradas_mega_a_classificar {quantidade}` (null para Operação RJ) e, no grupo ESTOQUE, a pendência `ENTRADA_MEGA_A_CLASSIFICAR` (link `/entradas-mega`). Cada item de `GET /api/conciliacao` ganha `explicada_na_t15` (bool), `explicada_t15_kg`, `diferenca_nao_explicada_kg` e `explicacoes [{pendencia_id, kg, motivo, motivo_descricao, justificativa, usuario, em}]`; `diferenca_kg` continua sendo a total e `status` (OK / MEGA_MAIOR / MEGA_MENOR) é calculado sobre a **não explicada**: vermelho só para ela.

## 16. Aba "RETO por origem" da T04 ✅ (2026-11-06)

`GET /api/lotes/reto-por-origem` (todos os perfis; Operação RJ com o estoque travado em `RJ_NO_RIO`). Filtros: `estoque`, `liga` (repetível; cada valor por "contém", sem diferenciar maiúscula), `bitola_origem` (texto, ex. `45x610`), `bitola_de`/`bitola_ate` (1ª medida da bitola de origem), `conteiner`, `codigo_mega`, `com_saldo` (padrão true), `incluir_sobras` (padrão false: só RETO), `criado_de`/`criado_ate`.

Resposta: `{ligas [{liga, bitolas [{bitola_origem, total_kg, conteineres [{conteiner, conteiner_texto ("não informado" se só a bitola), estoque, classe, lotes, saldo_kg, reservado_kg, disponivel_kg, lotes_detalhe [{id, codigo, saldo_kg}]}]}], sem_origem {texto: "Sem origem identificada", lotes, saldo_kg, reservado_kg, disponivel_kg, por_estoque, lotes_detalhe} | null, totais}], totais, lotes [um por lote], vazio, mensagem_vazio, estoque_travado}`. `totais` = `{com_origem_kg, so_bitola_kg, sem_origem_kg, total_kg, lotes, reservado_kg, disponivel_kg}`; o `total_kg` geral é a soma dos saldos dos lotes RETO nos filtros (bate com a T04 filtrada por formato RETO). Classes: `COMPLETA` (bitola e contêiner da raiz da árvore), `SO_BITOLA` (medida anotada na carga, contêiner "não informado"; desde 2026-11-11 a medida vem **normalizada** no formato da bitola do cadastro, R044: "IMP-D2 25X610MM" → `25X610`, "30,5x610" → `30,5X610`, liga diferente da do lote fica na frente, `D2 36X510`; faixa "45x510~610" fica em maiúsculo sem espaço), `SEM_ORIGEM` (linha própria por liga, nunca somada a uma bitola). Para Operação RJ: `mensagem_vazio = "Nenhum RETO no RJ no Rio"`.

Excel: `GET /api/exportar/reto-por-origem.xlsx` (mesmos filtros), duas abas "Resumo" e "Lotes"; as 2 primeiras linhas trazem a data/hora e os filtros usados.

## 16.1 Visibilidade da Operação RJ [P10] ✅ (2026-11-06)

- `GET /api/painel/resumo`: para Operação RJ só vem `baldes.RJ_NO_RIO` (as chaves `ESTOQUE_MEGA` e `RJ_EM_ITU` não existem) e `total_kg` é só dele.
- `GET /api/painel/pendencias`: para Operação RJ, `divergencias_mega.quantidade` e `entradas_mega_a_classificar.quantidade` = null, `ultima_sincronizacao` vem com valores null.
- `GET /api/lotes/{id}/arvore`: filhos que não são do RJ no Rio (ex.: sobra e RETO em Itu) não aparecem, nem os saldos; a raiz é o ancestral mais alto ainda visível.
- T14: `GET /api/sas`, `GET /api/sas/{id}` e `/api/exportar/sas.xlsx` só devolvem SAs de itens de COP; SA de corte em Itu (B2) dá 404 no detalhe.

## 16.2 Pendência do peso real da peça inteira do RJ e bloqueio `PESO_REAL_PENDENTE` ✅ (2026-11-17, R058, R060, spec v3.11 §2.2 passo 7, T07, §9; migração 0009)

A pendência "Informar o peso real" = solicitação **`AGUARDANDO_CORTE_ITU`** (peça inteira do RJ recebida no COP, T12) que ainda não teve a T13 e não foi encerrada; `pendencia_id` = id da solicitação. Conta do **recebimento do COP** (`cop_item.recebido_em`), prazo `PENDENCIA_PESO_REAL_DIAS` (T23, padrão 7) [proposta, P33(b)]; vencida = mais de N dias. O SA da peça inteira **não é corrigido** (fica com o previsto, como a NF): não existe "Corrigir no Mega". Formato combinado com o FRONTEND no R060.

- **Painel (§11), grupo ESTOQUE:** o card `PECA_INTEIRA_AGUARDANDO_CORTE` ("Peças inteiras do RJ aguardando peso real") traz só as pendências abertas, mais antiga primeiro, com `limite_dias` e `vencidas`; `nivel` = `ALERTA` quando há vencida; `link` = `/corte-itu`. Cada item (além dos campos de solicitação do §11):

```json
{ "pendencia_id": 31, "solicitacao_id": 31, "op": 90010, "lote_id": 77, "lote": "L-000077", "material": "H13 70X610",
  "conteiner": "CH92XB", "cop": 601, "recebido_em": "2026-11-03", "dias": 14, "dias_desde_recebimento": 14,
  "vence_em": "2026-11-10", "vencida": true }
```

  `lote_id` = lote RJ em Itu da peça (o que a T13 usa: `/corte-itu?op={op}&lote_id={lote_id}&peso_real=1`).
- `GET /api/pendencias-peso-real` (todos; Operação RJ recebe lista vazia, P10): `{dias_limite, bloqueado, quantidade, vencidas, bloqueia_a_partir_de, mensagem, aviso, itens: [<item acima>]}`. `mensagem` (com vencida): "Há N peça(s) inteira(s) do RJ sem peso real há mais de 7 dias (ex.: OP 90010, H13 70X610, recebida em 03/11). Informe o peso real em Registrar corte em Itu para voltar a enviar solicitações."; `aviso` (sem vencida): "N peça(s) inteira(s) do RJ aguardando peso real; a partir de DD/MM, novas solicitações ficam bloqueadas.".
- **T07:** `POST /api/solicitacoes/validar` com `enviar: true`, `POST /api/solicitacoes` com `enviar: true`, `PUT …/{id}` com `enviar: true` e `POST …/{id}/enviar` trazem `PESO_REAL_PENDENTE` (**ERRO**, ninguém libera, nem o Admin; `dados: {quantidade, solicitacao_id, op, lote_itu_id}`) quando há vencida. Com `enviar: false` (rascunho) ou antes do prazo vem `PESO_REAL_AGUARDANDO` (**ALERTA**, não bloqueia) com a mensagem/aviso. Trocar lote, T13 e o resto seguem liberados.
- `POST /api/pendencias-peso-real/{pendencia_id}/encerrar` `{ "justificativa": "OP cancelada pelo cliente" }` (Estoque Itu e Admin; 1 a 500 caracteres, senão 422; sem mínimo desde 2026-11-17) → `200` `{solicitacao_id, encerrada_em, encerrada_por, justificativa}`. A solicitação continua `AGUARDANDO_CORTE_ITU` (a T13 ainda pode ser feita), mas sai da pendência e não bloqueia mais; auditoria `PESO_REAL_PENDENCIA_ENCERRADA`. Já encerrada ou não aguardando o peso real → `400`.
- **T13:** o `201` de `POST /api/cortes-itu` ganha `pendencia_peso_real_resolvida` (true quando o corte foi da peça inteira recebida: a solicitação fica Concluída e sai do Painel).
- **Sino (§14):** tipo novo `PESO_REAL_PENDENTE`, uma vez por peça, quando vence: Estoque Itu e Admin; `link` = o da T13 acima.
- **T23:** parâmetro novo `PENDENCIA_PESO_REAL_DIAS` (NUMERO, 7), em `GET /api/parametros` como os outros.

## 16.3 Restrição gravada no item e paridade manual ✅ (2026-11-17, §10.9, migração 0009)

- `item_mp.restricao_uso` (carga, B09): todo **lote novo** do item (T06, T13 sobra/recebimento, T15) já nasce com a destinação `RESTRICAO` com esse texto (pede "estou ciente" na baixa, como as outras). Nada muda na API: a destinação aparece em `GET /api/lotes/{id}` como as criadas na T17.
- `item_mp.paridade_item_id` (carga, paridade manual, §1.4 item 8): o lote RJ mantém a própria descrição e medida, mas `chave_material` (T04 agrupado e sugestão da T07) é a do item de Itu indicado. Os itens de `GET /api/lotes` ganham `paridade_manual` (bool) e a linha de `GET /api/lotes/agrupado` também (true quando algum lote da linha está nela por exceção: "mesma linha por exceção", R060). Os itens de `/api/lotes` ganham `codigo_paridade` (código de Itu indicado) e `codigos_itu` da linha agrupada passa a incluí-lo, também quando o código não tem lote com saldo no Estoque Mega (2026-11-17, R065(4)).

## 16.4 Entrada enriquecida e documentos anexos (2026-11-19, R074–R076, spec v3.15 T05, T06, T15, "Documentos anexos"; migração 0012)

Segue as propostas padrão P41 e P42 (pendências itens 7 e 8) até o Eduardo responder.

**Banco (0012).** `entrada_nf` ganha `origem` (`T06` | `T15` | `T05`), `serie`, `data_emissao`, `cnpj`, `chave_nfe`, `packing_list`, `di_duimp`, `observacao`; `numero`, `fornecedor` e `conteiner_id` passam a aceitar vazio (T15 sem NF, lote da carga completado no T05); sai a chave única (numero, fornecedor): o `NF_DUPLICADA` é conferido pelo serviço, com a série. `entrada_nf_item` ganha `ncm`, `peso_bruto_kg`, `observacao` (o R$/kg é o `custo_kg` que já existia). Tabelas novas `anexo` (metadados, ligado a **uma** de: entrada, contêiner ou lote; apagar = esconder) e `anexo_arquivo` (o conteúdo, `bytea`). O arquivo fica **no banco**: o backup diário (`pg_dump`) e o externo levam os anexos e a restauração os traz de volta, sem volume novo. Parâmetro T23 `ANEXO_MAX_MB` (NUMERO, 10).

### T06 (`POST /api/entradas-nf/validar` e `POST /api/entradas-nf`)

Campos novos no corpo (todos opcionais, menos `data_emissao`); `data` continua sendo a **data de entrada** (chegada no RJ):

```json
{ "numero": "12345", "serie": "1", "data_emissao": "2026-11-10", "data": "2026-11-12", "fornecedor": "EASON",
  "cnpj": "12.345.678/0001-90", "chave_nfe": "3526 1112 …(44 dígitos)", "conteiner": "CH50XY", "packing_list": "PL-889",
  "di_duimp": "26/1234567-8", "observacao": "texto livre",
  "itens": [ { "liga": "H13", "formato": "RETANGULAR", "espessura": 50, "largura": 610, "diametro": null,
               "descricao_nf": "...", "ncm": "7228.30.00", "pecas": 4, "peso_kg": 9000, "peso_bruto_kg": 9120,
               "comprimento": "2800-6000", "custo_kg": 42.5, "observacao": null } ],
  "confirmacoes": {} }
```

Ocorrências novas: `EMISSAO_FUTURA` (ERRO), `DATA_FUTURA` (ERRO, entrada futura), `ENTRADA_ANTES_DA_EMISSAO` (ALERTA), `CHAVE_NFE_INVALIDA` (ALERTA, chave sem 44 dígitos), `NCM_INVALIDO#n` (ERRO, NCM sem 8 dígitos; pontos opcionais; vazio é aceito). `NF_DUPLICADA` agora olha número + fornecedor + série (se uma das duas não tiver série, conta como a mesma NF). NCM e CNPJ são gravados só com os dígitos. `GET /api/entradas-nf` (só as da T06) e o 201 devolvem os campos novos do cabeçalho e dos itens; cada item traz também `lote` (código) e `material` ("H13 50X610") para o link "Ver lote".

- `GET /api/entradas-nf/fornecedores` → `[{ "fornecedor": "EASON", "cnpj": "12345678000190" | null }]` (os já usados, para a lista do campo).
- `GET /api/entradas-nf/ultimo-ncm?liga=H13&formato=RETANGULAR&espessura=50&largura=610` (ou `diametro=`) → `{ "ncm": "72283000" | null }`: NCM da última entrada do mesmo material, para o campo [SUGERIDO].

### T15 (`POST /api/entradas-mega/{pid}/criar-lote/validar` e `…/criar-lote`)

Campos novos opcionais: `fornecedor`, `serie`, `ncm`, `packing_list`, `di_duimp`, `custo_kg` (R$/kg). Ocorrência nova `NCM_INVALIDO` (ERRO). Os dados ficam numa `entrada_nf` com `origem: "T15"` ligada ao lote criado (aparecem no T05). O NCM é [DIGITADO] (leitura do NCM do produto no Mega fica para depois). Anexos: depois do 201, enviar para `POST /api/lotes/{lote.id}/anexos`.

### T05 "Entrada e documentos"

`GET /api/lotes/{id}/entrada` (quem vê o lote):

```json
{ "lote_id": 41, "da_origem": "L-000123",
  "origem": "T06",
  "entrada": { "id": 3, "numero": "12345", "serie": "1", "data_emissao": "2026-11-10", "data_entrada": "2026-11-12",
               "fornecedor": "EASON", "cnpj": "12345678000190", "chave_nfe": "…", "conteiner": "CH50XY",
               "packing_list": "PL-889", "di_duimp": "26/1234567-8", "observacao": null },
  "item": { "descricao_nf": "...", "ncm": "72283000", "pecas": 4, "peso_kg": 9000, "peso_bruto_kg": 9120,
            "comprimento": "2800-6000", "custo_kg": 42.5, "observacao": null },
  "carga": null,
  "custo_kg": 42.5,
  "pode_completar": true,
  "anexos": [ { "id": 7, "tipo": "NF", "descricao": null, "nome_arquivo": "nf_12345.pdf", "content_type": "application/pdf",
                "tamanho_bytes": 482133, "ligado_a": "ENTRADA", "da_origem": "L-000123", "usuario": "Marcelo Teixeira",
                "criado_em": "…", "apagado": false, "apagado_por": null, "apagado_em": null, "justificativa": null } ] }
```

- `da_origem`: código do lote de origem quando o lote é filho (sobra, RETO, peça inteira em Itu): entrada, item, R$/kg e anexos vêm da origem; `null` no lote original.
- `origem`: `T06` | `T15` | `T05` (completado depois) | `CARGA` | `null`. No lote da carga sem entrada, `entrada` e `item` vêm `null` e `carga` traz `{ "documento", "data_entrada", "custo_kg", "pecas", "peso_kg", "arquivo", "aba", "linha" }`.
- `custo_kg`: R$/kg que vale para o lote (o do item da entrada, senão o do lote, senão o da origem).
- `pode_completar`: `false` no lote filho (completar no lote de origem).
- `anexos`: os da entrada (NF, packing list e o "outro" anexado na T06), os do contêiner (precificador) e os do lote e da origem; o mais novo primeiro. `ligado_a`: `ENTRADA` | `CONTEINER` | `LOTE`. Apagados só aparecem para o Admin (`apagado: true`, com quem, quando e a justificativa).

`PATCH /api/lotes/{id}/entrada` "Completar dados da entrada" (quem vê o lote; só no lote original). Corpo com **só os campos que mudam**: `numero`, `serie`, `data_emissao`, `data_entrada`, `fornecedor`, `cnpj`, `chave_nfe`, `packing_list`, `di_duimp`, `observacao`, `descricao_nf`, `ncm`, `peso_bruto_kg`, `custo_kg`, `observacao_item`. Contêiner, liga, bitola, peso líquido, peças e comprimento **não** entram (estorno, T18). Sem entrada (lote da carga, T15 antigo), cria uma com `origem: "T05"`. Grava auditoria `ENTRADA_COMPLETADA` (antes e depois). Responde o mesmo corpo do GET com `avisos: ["…"]` (ex.: chave sem 44 dígitos). 400: NCM sem 8 dígitos, data futura, lote filho, nada para mudar.

### Anexos

- **Enviar:** `POST /api/lotes/{id}/anexos?tipo=NF&nome=nf_12345.pdf&descricao=` ou `POST /api/entradas-nf/{id}/anexos?…`, com o **arquivo puro no corpo** (`Content-Type` do arquivo; sem multipart) e o header CSRF. `tipo`: `NF` | `PACKING_LIST` | `PRECIFICADOR` | `OUTRO` (`descricao` obrigatória no `OUTRO`, até 120). Onde fica ligado: pelo lote, NF e packing list vão para a entrada do lote de origem (se não houver, para o lote de origem), precificador para o contêiner (sem contêiner, para o lote de origem) e outro para o próprio lote; pela entrada, precificador vai para o contêiner da entrada e o resto para a entrada. 201 com o anexo (formato acima). 400 com a mensagem: `ANEXO_TIPO_NAO_ACEITO` ("Envie PDF, JPG ou PNG (no precificador, também XLS ou XLSX)."; confere extensão **e** conteúdo), `ANEXO_GRANDE` ("O arquivo tem X MB; o limite é 10 MB. Escaneie com resolução menor ou divida o PDF."), arquivo vazio, descrição faltando.
- **Abrir / baixar:** `GET /api/anexos/{id}/arquivo` (abre no navegador) e `GET /api/anexos/{id}/arquivo?baixar=true` (baixa). Só com sessão (cookie); Operação RJ só abre anexo de lote do RJ no Rio. Apagado: 404, menos para o Admin.
- **Apagar:** `POST /api/anexos/{id}/apagar` `{ "justificativa": "…" }` (quem vê o lote; justificativa não vazia): sai da lista, fica no banco, no backup e na auditoria (`ANEXO_APAGADO`). **Restaurar:** `POST /api/anexos/{id}/restaurar` (Admin; auditoria `ANEXO_RESTAURADO`). Ambos respondem o anexo.

### T04 e Excel

- Itens de `GET /api/lotes` (e `GET /api/lotes/{id}`): `custo_kg` (o R$/kg que vale: o do lote, senão o da origem), `indicadores.anexo` (bool: o lote, a entrada, o contêiner ou a origem têm anexo) e `indicadores.precificador` (bool: tem precificador).
- `GET /api/exportar/lotes.xlsx`: colunas novas "R$/kg", "Valor R$" (saldo × R$/kg), "Tem precificador" e "Anexos".

## 16.5 Respostas das pendências de 18/11 (2026-11-19, spec v3.18; migração 0013)

- **T23:** `PENDENCIA_PESO_REAL_DIAS` passa a 14 (a 0013 só troca se ainda estiver em 7).
- **T07:** `CONSUMO_LOTE_INTEIRO` passa de CIENCIA para **ALERTA** (só informa; não pede justificativa). A reserva continua com o saldo todo.
- **T13:** lote **redondo** com sobra fora da bitola → ERRO `SOBRA_REDONDO_NA_BITOLA` (a sobra fica no lote). `sobra_vai_para_reto` e `sobra_diametro_mm` deixam de ser usados.
- **T14:** `POST /api/sas/nf` (NF só fiscal do B2) passa para a **Operação RJ** (e Admin); o Estoque Itu recebe 403. `GET /api/sas` da Operação RJ passa a trazer também as linhas `origem: CORTE_ITU`.
- **Anexos (§16.4):** `tipo` aceita só `NF`, `PACKING_LIST`, `OUTRO` (o precificador não é anexo); arquivos só PDF, JPG e PNG. Anexo antigo `PRECIFICADOR` continua aparecendo. Sai `indicadores.precificador` e a coluna "Tem precificador" do Excel.

## 16.6 Perfil Financeiro (2026-11-23, spec v3.21; migração 0014)

- `perfil` aceita `FINANCEIRO` (`POST/PATCH /api/usuarios`; a 0014 alarga o `ck_usuario_perfil`). Nome na tela: "Financeiro".
- **Grava:** só `PATCH /api/sas/{id}` com `rs_kg` (outros campos do corpo são ignorados). Informar código, preparar, verificar no Mega, NF do B2, COP, solicitação, reserva e ajuste: `403`.
- **Consulta:** `GET /api/sas`, `/api/sas/{id}`, `/api/exportar/sas.xlsx`, `/api/cops`, `/api/cops/{id}`, e o que é de todos os perfis (lotes, solicitações, entradas por NF, calculadora). Não vê `/api/conciliacao`, `/api/entradas-mega` nem `/api/recebimentos`.
- **Painel:** grupo `FINANCEIRO` com `SA_SEM_PRECIFICADOR` (o Admin também recebe): itens `{id, op, cliente, material, dimensao, peso_kg, sa_codigo, situacao, sa_no_mega, cop, origem, criado_em}` dos SAs sem R$/kg (fora os da carga), primeiro os `sa_no_mega` (só falta o R$/kg para fechar); `nivel` `ALERTA` se houver algum `sa_no_mega`; campo extra `no_mega` (quantos). `link` `/sa`.
- **Sino:** `SA_AGUARDANDO_PRECIFICADOR` ao fechar o COP (`link` `/sa?cop=<número>`) e ao registrar corte em Itu de lote fiscal RJ que cria SA (`link` `/sa`).

## 16.7 T27 Corrigir estoque, só Admin (2026-11-25, spec v3.22; sem migração)

- `GET /api/admin/estoque?estoque=RJ_NO_RIO|RJ_EM_ITU&conteiner=&liga=&busca=&com_saldo=true`: todos os lotes de planta fiscal RJ (o Estoque Mega fica de fora), sem paginação, na ordem da T04. Cada item tem os campos do `GET /api/lotes` e mais `item_id`, `espessura`, `largura`, `diametro`, `comprimento_fixado`, `planta_fiscal`, `local_fisico`, `documento_entrada`, `origem_carga` (`{arquivo, aba, linha}` ou `null`), `corrigido` (bool) e `corrigido_em` (correção manual depois da criação do lote, isto é, desde a última carga). Resposta `{itens, total}`. Outros perfis: `403`.
- `POST /api/admin/lotes/{id}/correcao/validar` e `POST /api/admin/lotes/{id}/correcao`: corpo com os campos que mudam (campo ausente não muda; `null` limpa os opcionais `conteiner`, `comprimento_fixado`, `custo_kg`): `conteiner`, `liga` (código do catálogo), `formato` (`RETANGULAR`/`REDONDO`/`RETO`), `espessura`, `largura`, `diametro`, `comprimento_fixado`, `descricao`, `local_fisico` (`RJ`/`ITU`), `saldo_kg` (≥ 0), `custo_kg`, `observacao` (opcional) e `confirmacoes` (não há CIENCIA: só ALERTA e ERRO). A prévia traz `ocorrencias` e `resultado.frase` + `resultado.efeitos` (`[{campo, rotulo, antes, depois}]`). A gravação devolve `{lote: <item da lista>, movimento_id}` (`movimento_id` do `AJUSTE_INVENTARIO` quando o saldo muda; senão `null`).
- **ALERTA:** `LIGA_ALTERADA`, `MEDIDA_ALTERADA` (com o antes e o depois da busca do Pedir corte), `LINHA_ALTERADA` (a chave liga × bitola × comprimento × múltiplo mudou só pela descrição), `DESCRICAO_ALTERADA`, `LOCAL_ALTERADO` (sem COP), `CONTEINER_NOVO`, `SOLICITACAO_ABERTA`, `AJUSTE_SALDO`, `SALDO_ABAIXO_RESERVADO`. **ERRO:** `LOTE_ESTOQUE_MEGA`, `LIGA_INEXISTENTE`, `MEDIDA_FALTANDO`, `DESCRICAO_VAZIA`, `SEM_MUDANCA`.
- Grava `AJUSTE_INVENTARIO` (observação ou "Correção manual do estoque (Admin)" no movimento), troca o item do lote por um item sem código Mega com os dados novos (reusa o igual), auditoria `LOTE_CORRIGIDO` e nota no lote.
- A carga (`python -m app.carga`) avisa no log quantas `LOTE_CORRIGIDO` desde a última carga a recarga vai apagar.

## 16.8 T28 Histórico de cortes do RJ, só Admin (2026-11-27, spec v3.26; sem migração)

- `GET /api/admin/cortes-rj?de=&ate=&op=&busca=&origem=SISTEMA|PLANILHA&situacao=…&estornados=true&pagina=1&por_pagina=100` (só Admin; os demais `403`): `{ itens, total, pagina, por_pagina, totais: {cortes, pecas, peso_real_kg, estornados, sistema, planilha}, periodo: {de, ate} | null }`. Cada item: `id` (liberação), `data_corte`, `registrado_em`, `registrado_por`, `origem` + `origem_nome` + `origem_ref` (aba/linha da planilha), `solicitacao_id`, `solicitacao`, `op`, `cliente`, `item_descricao`, `modo`, `lote_id`, `lote`, `liga`, `bitola`, `conteiner`, `lote_trocado`, `pecas`, `peso_real_kg`, `previsto_kg`, `diferenca_pct`, `comprimento_barra_mm`, `observacao`, `cop`, `cop_id`, `situacao` (`CORTE_PRONTO` = fora de COP e esperando COP, como em `cortes-prontos`; `SEM_COP` = fora de COP com a solicitação já concluída ou em trânsito, corte antigo da carga; `EM_COP`, `EM_TRANSITO`, `RECEBIDO`, `ESTORNADO`) + `situacao_nome`, `estornado`, `corrigido`. Ordem: data do corte, mais recente primeiro. Totais sem os estornados.
- `GET /api/admin/cortes-rj.xlsx` com os mesmos filtros: planilha com a lista inteira.
- `GET /api/admin/cortes-rj/{id}`: o item + `confirmacoes` do lançamento, `movimentos` (todos os movimentos com `liberacao_id` = o corte: `tipo`, `tipo_descricao`, `kg`, `lote`, `data`, `registrado_em`, `usuario`, `justificativa`, `da_carga`) e `correcoes` (auditorias `COP_ITEM_EDITADO` do item do COP: `quando`, `usuario`, `antes`/`depois` com `op`, `cliente`, `pecas`, `peso_kg`, `motivo`). `404` se não existe.

## 16.9 Perfil Cadastro de SA (2026-12-07, spec v3.27; migração 0016)

- `perfil` aceita `CADASTRO_SA` (`POST/PATCH /api/usuarios`; a 0016 alarga o `ck_usuario_perfil`). Nome na tela: "Cadastro de SA".
- **Grava:** só `POST /api/sas/{id}/codigo` (e a prévia `/validar`). O resto da T14 (`PATCH`, preparar, verificar, NF do B2), COP, solicitação, reserva e ajuste: `403`.
- **Consulta:** o mesmo que o Financeiro (§16.6).
- **Painel:** grupo `CADASTRO_SA` com `SA_SEM_CODIGO` (o Admin também recebe): SAs `PENDENTE`/`PREPARADO` fora os da carga, itens no formato do `SA_SEM_PRECIFICADOR`; `nivel` `ALERTA`; `link` `/sa`.
- **Sino:** `COP_FECHADO` (junto com o Estoque Itu) e `SA_AGUARDANDO_CODIGO` no corte em Itu que cria SA (`link` `/sa`).

## 16.10 T19 Relatórios, primeira parte (2026-12-15, spec v3.31; sem migração)

Só leitura, todos os perfis (§4.1); a Operação RJ fica travada no RJ no Rio (o `estoque` enviado é ignorado). Filtros comuns: `estoque` (`ESTOQUE_MEGA`|`RJ_NO_RIO`|`RJ_EM_ITU`), `liga` ("contém"), `conteiner`. Período: `de`, `ate` (padrão: dia 1 do mês até hoje, Brasília) ou `dia` (de = até = dia; link do aviso `RESUMO_EXCECOES`). `de` depois de `ate`: `400`. Cada rota JSON tem a mesma com `.xlsx` (mesmos filtros; abas descritas na spec T19).

- `GET /api/relatorios/resumo`: `estoque` {totais, por_estoque, por_tipo, por_liga}, `periodo` {saldo_inicial_kg, saldo_final_kg, entradas_kg, consumo_kg, perda_kg, ajustes_kg, sobra_reto_gerada_kg, movimentos, categorias}, `mais_consumidos` (10), `consumo_por_mes`, `aproveitamento_itu`, `real_previsto`, `limites`, `giro`, `excecoes`.
- `GET /api/relatorios/estoque` (sem período): `totais` {kg, lotes, reservado_kg, disponivel_kg, reservado_pct, valor_rs, kg_sem_custo}, `por_estoque`, `por_tipo`, `por_liga` (com `por_estoque`), `maiores_linhas` (20). Cada parte: kg, pct, lotes, valor_rs.
- `GET /api/relatorios/movimentacoes` (+ `categoria`, `op`, `pagina`, `por_pagina` ≤ 500): `saldo_inicial`/`saldo_final` {total_kg, por_estoque}, `entradas_kg`, `saidas_kg`, `liquido_kg`, `conferencia_kg` (tem de ser 0), `categorias` [{categoria, nome, movimentos, entrada_kg, saida_kg, liquido_kg, por_estoque}] e a lista paginada (`itens`, `total`; mais recente primeiro; `categoria` e `op` filtram só a lista). Categorias: `ABERTURA`, `ENTRADA`, `CORTE_RJ`, `TRANSFERENCIA`, `CONSUMO_OP`, `PERDA`, `SOBRA_RETO`, `AJUSTE`.
- `GET /api/relatorios/consumo` (+ `agrupar` = `liga_bitola`|`liga`|`cliente`|`op`|`conteiner`): `total_kg`, `perda_kg`, `pecas`, `por_mes`, `itens` [{chave, nome, consumo_kg, corte_rj_kg, consumo_op_kg, perda_kg, perda_pct, pecas, cortes, ops, pct, pct_acumulado, classe A|B|C}].
- `GET /api/relatorios/perdas`: `limites`, `aproveitamento_itu` {ligas, total} [{cortes, usado_kg, consumo_kg, sobra_kg, perda_kg, *_pct, acima_limite}], `real_previsto` {total (com `sem_pesagem_itu`), por_origem, por_liga, casos [{origem CORTE_RJ|CORTE_ITU, data, op, lote, previsto_kg, real_kg, diferenca_kg, diferenca_pct, limite_pct, situacao ACIMA|ABAIXO|OK}]}.
- `GET /api/relatorios/giro` (+ `dias`, padrão `GIRO_DIAS`; sem período): `faixas`, `parado_kg`, `parado_pct`, `lotes_parados`, `parado_valor_rs`, `itens` (lotes parados, maior saldo primeiro, com `ultimo_movimento` e `dias_parado`).
- `GET /api/relatorios/excecoes` (pela data do registro): `resumo` {TOLERANCIA, AJUSTE, ESTORNO, DIVERGENCIA, ajuste_kg}, `itens` (movimento + `tipo_excecao`, `ocorrencias` [{codigo, justificativa}]), `divergencias`.

## 17. Ainda não implementado

📋 F1.1: tratamento da T16 (ver movimentos, ajustar, marcar como explicada), T19 Relatórios (fechamento mensal do RJ, rastreio de OP e de contêiner, prazo de corte RJ, histórico da conciliação), T26, exportação para o Renato com marca, PDFs (romaneio do COP, ficha do lote). A **impressão da Fila RJ (T09)** usa `GET /api/fila-rj`; se faltar campo, o FUNCIONAL indica e eu acrescento.
