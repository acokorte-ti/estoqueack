/**
 * Caminho B pelas telas: peça inteira do RJ trazida para Itu, cada passo com o perfil que faz o trabalho:
 *   i1. Pedir corte com o lote RJ no Rio 70×610, modo "Trazer peça inteira" → Enviar ao RJ (Estoque Itu)
 *   i2. Cortes a fazer no RJ → Registrar corte com o peso da barra inteira (Operação RJ)
 *   i3. Montar envio (COP) → adicionar a barra → Fechar COP (Operação RJ)
 *   i4. Cadastro de SA com o peso previsto: código (Cadastro de SA), PREÇO/KG (Financeiro), confirmação de teste (Admin)
 *   i5. Informar NF e Enviar o COP (Operação RJ)
 *   i6. Receber em Itu: a barra vira lote RJ em Itu e a solicitação fica "Aguardando corte em Itu"
 *   i7. Painel "Peças inteiras do RJ aguardando peso real" → Informar peso real (corte em Itu com o consumo pesado)
 *       → pendência resolvida, solicitação concluída e o lote RJ em Itu fica com o resto da barra
 * Os passos dependem um do outro: rodam em série e param no primeiro que falhar.
 */
import { CT_RJ_70, OP_PECA_INTEIRA as OP, SA_OP_PECA_INTEIRA as SA, aviso, entrar, expect, irPeloMenu, kgBr, kgDoTexto,
  semErroDeCampo, semPendencias, test } from "./apoio";

test.describe.configure({ mode: "serial" });

const BARRA = 1288;          // peso da barra inteira separada no RJ
const PERDA = 5;             // perda de corte em Itu
const estado = { previsto: 0, consumo: 0, urlSolicitacao: "", cop: "", loteItu: "" };

test.describe("Peça inteira do RJ pelas telas (i)", () => {
  test("i1. Pedir corte com o lote RJ no Rio, modo Trazer peça inteira, e Enviar ao RJ", async ({ page }) => {
    await entrar(page, "estoque");
    await irPeloMenu(page, "Pedir corte");
    await page.getByLabel("Nº da OP").fill(String(OP));
    await page.getByRole("button", { name: "Buscar OP" }).click();
    await expect(page.getByRole("region", { name: `OP ${OP}` })).toContainText("CLIENTE FICTICIO");
    await page.getByLabel("Liga").selectOption("H13");
    await expect(page.getByLabel("Espessura (mm)")).toHaveValue("60");
    await page.getByRole("button", { name: "Continuar: escolher lote" }).first().click();
    await page.getByRole("checkbox", { name: new RegExp(CT_RJ_70) }).check();
    await page.getByRole("button", { name: "Continuar: dados do corte" }).first().click();

    const corte = page.getByRole("region", { name: /^Corte do lote/ });
    await corte.getByRole("radio", { name: "Trazer peça inteira" }).check();
    await expect(corte.getByLabel("Quantidade de peças")).toHaveValue("1");
    await page.getByRole("button", { name: "Continuar: revisar" }).first().click();

    await expect(page.getByText("Tudo certo. Pode enviar ao RJ.")).toBeVisible();
    const linha = page.getByRole("row").filter({ hasText: CT_RJ_70 });
    estado.previsto = kgDoTexto(await linha.getByRole("cell").nth(4).textContent());
    expect(estado.previsto).toBeGreaterThan(0);
    await page.getByRole("button", { name: "Enviar ao RJ" }).first().click();
    await aviso(page, "Enviada ao RJ.");
    await semErroDeCampo(page);
    await page.getByRole("main").getByRole("listitem").getByRole("link").first().click();
    await expect(page.getByRole("heading", { level: 1 })).toContainText(`OP ${OP}`);
    estado.urlSolicitacao = new URL(page.url()).pathname;
  });

  test("i2. Cortes a fazer no RJ: Operação RJ registra o peso da barra inteira", async ({ page }) => {
    await entrar(page, "rj");
    await irPeloMenu(page, "Cortes a fazer no RJ");
    await page.getByRole("button", { name: new RegExp(`^OP ${OP}`) }).click();
    await page.getByRole("link", { name: "Registrar corte" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(`Registrar corte · OP ${OP}`);
    await expect(page.getByText(/Peça inteira: informe o peso da barra inteira separada/)).toBeVisible();
    await page.getByLabel("Peso real de balança (kg)").fill(kgBr(BARRA));
    await page.getByRole("button", { name: "Conferir corte" }).click();
    // a barra é maior que a peça: não passa pela faixa de 5 % (a tolerância de 8 % é no corte em Itu)
    await expect(page.getByText("Peso dentro da tolerância.")).toBeVisible();
    await page.getByRole("button", { name: "Confirmar corte" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(`Corte registrado · OP ${OP}`);
    await semErroDeCampo(page);
  });

  test("i3. Montar envio (COP) com a barra e Fechar COP", async ({ page }) => {
    await entrar(page, "rj");
    await irPeloMenu(page, "Montar envio (COP)");
    await page.getByRole("button", { name: "Novo COP" }).click();
    const novo = page.getByRole("dialog", { name: "Novo COP" });
    const numero = novo.getByRole("textbox").first();
    await expect(numero).not.toHaveValue("");
    estado.cop = await numero.inputValue();
    await novo.getByRole("button", { name: "Criar COP" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(`COP nº ${estado.cop}`);
    await page.getByRole("button", { name: "Adicionar cortes prontos" }).click();
    const adicionar = page.getByRole("dialog", { name: /Adicionar cortes prontos/ });
    await expect(adicionar.getByRole("checkbox", { name: new RegExp(`OP ${OP}`) })).toBeChecked();
    await adicionar.getByRole("button", { name: "Incluir 1 corte(s)" }).click();
    await aviso(page, "1 corte(s) incluído(s) no COP.");
    await page.getByRole("button", { name: "Fechar COP" }).click();
    await page.getByRole("dialog", { name: `Fechar COP ${estado.cop}` }).getByRole("button", { name: "Fechar COP" }).click();
    await aviso(page, "COP fechado. Itu foi avisado para fazer os SAs.");
    await semErroDeCampo(page);
  });

  test("i4a. Cadastro de SA com o peso previsto: perfil Cadastro de SA grava o código", async ({ page }) => {
    await entrar(page, "sa");
    await irPeloMenu(page, "Cadastro de SA");
    const cartao = page.getByRole("article", { name: `OP ${OP}` });
    await expect(cartao).toContainText(`${kgBr(estado.previsto)} kg`);       // SA com o previsto, não a barra
    await expect(cartao.getByRole("textbox", { name: /Código do SA/ })).toHaveValue(String(SA));
    await cartao.getByRole("button", { name: `Gravar o código do SA da OP ${OP}` }).click();
    await aviso(page, `Código ${SA} gravado na OP ${OP}.`);
    await semErroDeCampo(page);
  });

  test("i4b. Cadastro de SA: Financeiro grava o PREÇO/KG e baixa a listagem", async ({ page }) => {
    await entrar(page, "financeiro");
    await irPeloMenu(page, "Cadastro de SA");
    const cartao = page.getByRole("article", { name: `OP ${OP}` });
    await cartao.getByRole("textbox", { name: /PREÇO\/KG/ }).fill("12,50");
    // Bruna, 2026-12-10 (spec v3.30): gravar não baixa; a listagem sai pelo botão do topo do COP
    await cartao.getByRole("button", { name: `Gravar o PREÇO/KG da OP ${OP}` }).click();
    await aviso(page, `PREÇO/KG gravado na OP ${OP}.`);
    const baixou = page.waitForEvent("download");
    await page.getByRole("button", { name: /^Baixar listagem para faturamento do COP \d+$/ }).click();
    expect((await baixou).suggestedFilename()).toMatch(/^listagem_faturamento_COP_\d+_\d{8}_\d{4}\.xlsx$/);
    await semErroDeCampo(page);
  });

  test("i4c. Cadastro de SA: Admin confirma o SA pelo botão de teste", async ({ page }) => {
    await entrar(page, "admin");
    await irPeloMenu(page, "Cadastro de SA");
    await page.getByRole("article", { name: `OP ${OP}` }).getByRole("button", { name: /^Confirmar SA \(teste\)/ }).click();
    await aviso(page, `SA ${SA} da OP ${OP} confirmado em teste`);
    await semErroDeCampo(page);
  });

  test("i5. Informar NF e Enviar o COP", async ({ page }) => {
    await entrar(page, "rj");
    await irPeloMenu(page, "Montar envio (COP)");
    await page.getByRole("link", { name: estado.cop, exact: true }).click();
    await expect(page.getByText(/SAs confirmados em Itu: 1 de 1 · PREÇO\/KG: 1 de 1 · NF informada: 0 de 1/)).toBeVisible();
    await page.getByRole("button", { name: "Informar NF" }).click();
    const nf = page.getByRole("dialog", { name: `NF de transferência do COP ${estado.cop}` });
    await nf.getByLabel("Nº da NF").fill(`P${estado.cop}`);
    await nf.getByRole("button", { name: "Informar NF" }).click();
    await page.getByRole("button", { name: "Enviar", exact: true }).click();
    const enviar = page.getByRole("dialog", { name: `Enviar COP ${estado.cop}` });
    await semPendencias(enviar);
    await enviar.getByRole("button", { name: "Enviar COP" }).click();
    await aviso(page, "COP enviado.");
    await semErroDeCampo(page);
  });

  test("i6. Receber em Itu: a barra vira lote RJ em Itu, aguardando o corte", async ({ page }) => {
    await entrar(page, "estoque");
    await irPeloMenu(page, "Receber em Itu");
    await page.getByRole("listitem").filter({ hasText: `COP ${estado.cop}` })
      .getByRole("button", { name: "Conferir e receber" }).click();
    await page.getByRole("button", { name: "Conferir recebimento" }).click();
    await page.getByRole("button", { name: "Confirmar recebimento" }).click();
    await aviso(page, `Peça inteira da OP ${OP} virou lote RJ em Itu.`);
    await semErroDeCampo(page);
    await page.goto(estado.urlSolicitacao);
    await expect(page.getByText("Aguardando corte em Itu", { exact: true }).first()).toBeVisible();
  });

  test("i7. Painel → Informar peso real: corte em Itu com o consumo pesado conclui a peça inteira", async ({ page }) => {
    await entrar(page, "estoque");
    await irPeloMenu(page, "Para fazer agora");
    const tarefa = page.getByRole("listitem").filter({ has: page.getByRole("heading", { name: "Peças inteiras do RJ aguardando peso real" }) });
    await expect(tarefa).toContainText(String(OP));
    await tarefa.getByRole("link", { name: /Informar peso real/ }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText("Registrar corte em Itu");
    await expect(page.getByText(`Peça inteira do RJ aguardando peso real`, { exact: false }).first()).toBeVisible();
    const cartao = page.locator(".cartao-lote, section").filter({ hasText: CT_RJ_70 }).first();
    estado.loteItu = /L-\d{6}/.exec((await cartao.textContent()) ?? "")?.[0] ?? "";
    expect(estado.loteItu, "código do lote RJ em Itu").toBeTruthy();

    // peso real 5 % acima do previsto (dentro dos 8 % do material do RJ); a sobra fica no lote (mesma bitola)
    estado.consumo = Math.round(estado.previsto * 1.05 * 10) / 10;
    const sobra = Math.round((BARRA - estado.consumo - PERDA) * 10) / 10;
    await page.getByLabel(/Consumo da OP \(kg, balança\)/).fill(kgBr(estado.consumo));
    await page.getByLabel("Sobra (kg, balança)").fill(kgBr(sobra));
    await page.getByText("Peso do material usado, data e observação").click();
    await page.getByLabel("Peso do material usado (kg)").fill(kgBr(BARRA));
    await expect(page.getByRole("radio", { name: "Sim, fica no lote" })).toBeChecked();
    await page.getByRole("button", { name: "Conferir corte" }).first().click();
    await expect(page.getByRole("button", { name: "Confirmar corte em Itu" }).first()).toBeVisible();
    await semPendencias(page);
    await page.getByRole("button", { name: "Confirmar corte em Itu" }).first().click();
    await expect(page.getByRole("heading", { name: `Corte em Itu registrado · OP ${OP}` })).toBeVisible();
    await aviso(page, `Consumo ${kgBr(estado.consumo)} kg, sobra ${kgBr(sobra)} kg, perda ${kgBr(PERDA)} kg.`);
    await aviso(page, "Peso real informado: a pendência da peça inteira saiu do Painel.");
    await expect(page.getByText("Pedido de SA criado")).toHaveCount(0);   // o SA é o do COP, com o previsto
    await semErroDeCampo(page);

    await page.goto(estado.urlSolicitacao);
    await expect(page.getByText("Concluída", { exact: true }).first()).toBeVisible();
    await page.goto(`/estoque/${Number(estado.loteItu.slice(2))}`);
    await expect(page.locator(".saldos")).toContainText(`Saldo${kgBr(sobra)} kg`);
    await irPeloMenu(page, "Para fazer agora");
    await expect(page.getByRole("heading", { name: "Peças inteiras do RJ aguardando peso real" })).toHaveCount(0);
  });
});
