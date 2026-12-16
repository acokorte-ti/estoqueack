/**
 * Caminho do material do RJ, de ponta a ponta pelas telas, cada passo com o perfil que faz o trabalho:
 *   a. Entrada por NF (Operação RJ) → lote RJ no Rio
 *   b. Pedir corte com esse lote → Enviar ao RJ (Estoque Itu)
 *   c. Cortes a fazer no RJ → Registrar corte (Operação RJ)
 *   d. Montar envio (COP) → adicionar o corte → Fechar COP (Operação RJ)
 *   e. Cadastro de SA: código (Cadastro de SA), R$/kg (Financeiro), "Confirmar SA (teste)" (Admin)
 *   f. Informar NF e Enviar o COP (Operação RJ)
 *   g. Receber em Itu (Estoque Itu) → solicitação concluída
 * Os passos dependem um do outro (o lote do "a" é o do pedido do "b" e assim por diante): rodam em série e param no
 * primeiro que falhar.
 */
import { OP_RJ, SA_OP_RJ, aviso, entrar, expect, irPeloMenu, kgBr, kgDoTexto, semErroDeCampo, semPendencias, test } from "./apoio";

test.describe.configure({ mode: "serial" });

const sufixo = String(Date.now() % 100000).padStart(5, "0");
const estado = {
  nfEntrada: `E2E${sufixo}`,
  nfTransferencia: `T${sufixo}`,
  conteiner: `TSTNF${sufixo}`,
  pesoEntrada: 800,
  urlLote: "",
  urlSolicitacao: "",
  previsto: 0,
  pesoReal: 0,
  cop: "",
  urlCop: "",
};

test.describe("Caminho do RJ pelas telas (a–g)", () => {
  test("a. Entrada por NF (RJ): Operação RJ lança a NF e nasce um lote RJ no Rio", async ({ page }) => {
    await entrar(page, "rj");
    await irPeloMenu(page, "Entrada por NF (RJ)");
    await page.getByRole("button", { name: "Nova entrada" }).click();

    await page.getByLabel("Nº da NF").fill(estado.nfEntrada);
    // emissão = data de entrada que a tela já sugere (hoje no relógio do navegador): não depende do dia
    const entrada = await page.getByLabel("Data de entrada (chegada no RJ)").inputValue();
    await page.getByLabel("Data de emissão da NF").fill(entrada);
    await page.getByLabel("Emitente / fornecedor").fill("FORNECEDOR FICTICIO");
    await page.getByLabel("Contêiner").fill(estado.conteiner);

    const item = page.getByRole("region", { name: "Item 1" });
    await item.getByLabel("Liga").selectOption("H13");
    await item.getByLabel("Descrição como na NF").fill("H13 50x610 TESTE");
    await item.getByLabel("Espessura (mm)").fill("50");
    await item.getByLabel("Largura (mm)").fill("610");
    await item.getByLabel("Barras / chapas").fill("1");
    await item.getByLabel("Peso líquido (kg)").fill(String(estado.pesoEntrada));

    await page.getByRole("button", { name: "Conferir entrada" }).click();
    await expect(page.getByText("Tudo certo para lançar.")).toBeVisible();
    await page.getByRole("button", { name: "Salvar entrada" }).click();

    const ok = page.getByRole("status").filter({ hasText: `NF ${estado.nfEntrada} lançada` });
    await expect(ok).toContainText(`1 lote(s) criado(s) no contêiner ${estado.conteiner}`);
    await semErroDeCampo(page);

    await ok.getByRole("link", { name: /Ver lote/ }).click();
    await expect(page.getByRole("heading", { level: 1 })).toContainText("H13 50X610");
    await expect(page.getByText("RJ no Rio", { exact: true }).first()).toBeVisible();
    await expect(page.locator(".saldos")).toContainText(`Saldo${kgBr(estado.pesoEntrada)} kg`);
    await expect(page.getByText(estado.conteiner, { exact: true }).first()).toBeVisible();
    estado.urlLote = new URL(page.url()).pathname;
  });

  test("b. Pedir corte com o lote RJ no Rio e Enviar ao RJ (Estoque Itu)", async ({ page }) => {
    await entrar(page, "estoque");
    await irPeloMenu(page, "Pedir corte");

    await page.getByLabel("Nº da OP").fill(String(OP_RJ));
    await page.getByRole("button", { name: "Buscar OP" }).click();
    const ficha = page.getByRole("region", { name: `OP ${OP_RJ}` });
    await expect(ficha).toContainText("CLIENTE FICTICIO");
    await page.getByLabel("Liga").selectOption("H13");
    // medida sugerida pela descrição do item da OP (PECA TESTE 45X600X200MM)
    await expect(page.getByLabel("Espessura (mm)")).toHaveValue("45");
    await expect(page.getByLabel("Largura (mm)")).toHaveValue("600");
    await expect(page.getByLabel("Comprimento (mm)")).toHaveValue("200");
    await page.getByRole("button", { name: "Continuar: escolher lote" }).first().click();

    await page.getByRole("checkbox", { name: new RegExp(estado.conteiner) }).check();
    await page.getByRole("button", { name: "Continuar: dados do corte" }).first().click();

    const corte = page.getByRole("region", { name: /^Corte do lote/ });
    await expect(corte.getByLabel("Quantidade de peças")).toHaveValue("2");
    await expect(corte.getByRole("radio", { name: "Cortar no RJ" })).toBeChecked();
    await page.getByRole("button", { name: "Continuar: revisar" }).first().click();

    await expect(page.getByText("Tudo certo. Pode enviar ao RJ.")).toBeVisible();
    const linha = page.getByRole("row").filter({ hasText: estado.conteiner });
    estado.previsto = kgDoTexto(await linha.getByRole("cell").nth(4).textContent());
    expect(estado.previsto).toBeGreaterThan(0);
    await page.getByRole("button", { name: "Enviar ao RJ" }).first().click();

    await aviso(page, "Enviada ao RJ. O peso previsto ficou reservado no lote e o Marcelo foi avisado.");
    await semErroDeCampo(page);
    await page.getByRole("main").getByRole("listitem").getByRole("link").first().click();
    await expect(page.getByRole("heading", { level: 1 })).toContainText(`OP ${OP_RJ}`);
    await expect(page.getByText("Enviada ao RJ", { exact: true })).toBeVisible();
    estado.urlSolicitacao = new URL(page.url()).pathname;

    // o previsto ficou reservado no lote
    await page.goto(estado.urlLote);
    await expect(page.locator(".saldos")).toContainText(`Reservado${kgBr(estado.previsto)} kg`);
  });

  test("c. Cortes a fazer no RJ: Operação RJ registra o corte com o peso de balança", async ({ page }) => {
    await entrar(page, "rj");
    await irPeloMenu(page, "Cortes a fazer no RJ");

    // "Em processo": marca, desmarca e marca de novo; a marca fica gravada (spec v3.28)
    const caixa = page.getByRole("checkbox", { name: new RegExp(`^Em processo: OP ${OP_RJ}`) });
    const cartao = page.getByRole("listitem").filter({ has: caixa });
    for (const marcada of [true, false, true]) {
      const gravou = page.waitForResponse((r) => r.url().endsWith("/em-processo") && r.ok());
      await caixa.setChecked(marcada);
      await gravou;
      await expect(cartao).toHaveClass(marcada ? /em-processo/ : /pendente/);
      await expect(caixa).toBeEnabled();
    }
    await page.reload();
    await expect(caixa).toBeChecked();

    // "Imprimir selecionadas" (2026-12-15): só a OP marcada vai para a folha, com o saldo do lote no cabeçalho
    const imprimirSel = page.getByRole("button", { name: /^Imprimir selecionadas/ });
    await expect(imprimirSel).toBeDisabled();
    await page.getByRole("checkbox", { name: new RegExp(`^Selecionar a OP ${OP_RJ},`) }).check();
    await expect(imprimirSel).toHaveText(/Imprimir selecionadas \(1\)/);
    await page.evaluate(() => { window.print = () => undefined; });
    await imprimirSel.click();
    const titulo = page.locator(".lista-corte-titulo");
    await expect(titulo).toContainText(`Lista de corte · RJ · OP ${OP_RJ}`);
    await expect(titulo).toContainText(`Saldo em estoque:`);
    await expect(titulo).toContainText(`${kgBr(estado.pesoEntrada)} kg`);
    await expect(page.locator(".lista-corte tbody tr")).toHaveCount(2);   // a OP marcada + a linha do total

    await page.getByRole("button", { name: new RegExp(`^OP ${OP_RJ}`) }).click();
    await page.getByRole("link", { name: "Registrar corte" }).click();

    await expect(page.getByRole("heading", { level: 1 })).toHaveText(`Registrar corte · OP ${OP_RJ}`);
    const previsto = kgDoTexto(await page.locator("dt", { hasText: "Peso previsto" }).locator("+ dd").textContent());
    expect(previsto).toBe(estado.previsto);
    estado.pesoReal = previsto;
    await expect(page.getByLabel("Peças cortadas")).toHaveValue("2");
    await page.getByLabel("Peso real de balança (kg)").fill(kgBr(estado.pesoReal));
    await page.getByRole("button", { name: "Conferir corte" }).click();
    await expect(page.getByText("Peso dentro da tolerância.")).toBeVisible();
    await page.getByRole("button", { name: "Confirmar corte" }).click();

    await expect(page.getByRole("heading", { level: 1 })).toHaveText(`Corte registrado · OP ${OP_RJ}`);
    await aviso(page, "O peso real foi baixado do lote e a reserva liberada");
    await semErroDeCampo(page);

    await page.goto(estado.urlLote);
    await expect(page.locator(".saldos")).toContainText(`Saldo${kgBr(estado.pesoEntrada - estado.pesoReal)} kg`);
    await expect(page.locator(".saldos")).toContainText(`Reservado${kgBr(0)} kg`);
  });

  test("d. Montar envio (COP): novo COP, adicionar o corte pronto e Fechar COP (Operação RJ)", async ({ page }) => {
    await entrar(page, "rj");
    await irPeloMenu(page, "Montar envio (COP)");
    await page.getByRole("button", { name: "Novo COP" }).click();
    const novo = page.getByRole("dialog", { name: "Novo COP" });
    const numero = novo.getByRole("textbox").first();
    await expect(numero).not.toHaveValue("");
    estado.cop = await numero.inputValue();
    await novo.getByRole("button", { name: "Criar COP" }).click();

    await expect(page.getByRole("heading", { level: 1 })).toHaveText(`COP nº ${estado.cop}`);
    estado.urlCop = new URL(page.url()).pathname;
    await page.getByRole("button", { name: "Adicionar cortes prontos" }).click();
    const adicionar = page.getByRole("dialog", { name: /Adicionar cortes prontos/ });
    await expect(adicionar.getByRole("checkbox", { name: new RegExp(`OP ${OP_RJ}`) })).toBeChecked();
    await adicionar.getByRole("button", { name: "Incluir 1 corte(s)" }).click();
    await aviso(page, "1 corte(s) incluído(s) no COP.");
    await expect(page.getByRole("row").filter({ hasText: String(OP_RJ) })).toContainText(estado.conteiner);

    await page.getByRole("button", { name: "Fechar COP" }).click();
    await page.getByRole("dialog", { name: `Fechar COP ${estado.cop}` }).getByRole("button", { name: "Fechar COP" }).click();
    await aviso(page, "COP fechado. Itu foi avisado para fazer os SAs.");
    await expect(page.getByText("Fechado · SA e PREÇO/KG em Itu")).toBeVisible();
    await expect(page.getByText(/SAs confirmados em Itu: 0 de 1/)).toBeVisible();
    await semErroDeCampo(page);
  });

  test("e0. Cadastro de SA: o Estoque Itu só consulta o código e o PREÇO/KG", async ({ page }) => {
    await entrar(page, "estoque");
    await irPeloMenu(page, "Cadastro de SA");
    const cartao = page.getByRole("article", { name: `OP ${OP_RJ}` });
    await expect(cartao).toBeVisible();
    await expect(cartao.getByRole("textbox")).toHaveCount(0);
  });

  test("e0b. Cadastro de SA: PREÇO/KG travado para a Bruna antes do código", async ({ page }) => {
    await entrar(page, "financeiro");
    await irPeloMenu(page, "Cadastro de SA");
    const cartao = page.getByRole("article", { name: `OP ${OP_RJ}` });
    await expect(cartao).toContainText("Libera depois que a Amanda gravar o código do SA.");
    await expect(cartao.getByRole("textbox")).toHaveCount(0);
  });

  test("e1. Cadastro de SA: a Amanda (perfil Cadastro de SA) grava o código do SA sugerido", async ({ page }) => {
    await entrar(page, "sa");
    await irPeloMenu(page, "Cadastro de SA");
    const cartao = page.getByRole("article", { name: `OP ${OP_RJ}` });
    // Eduardo, 2026-12-07: a Amanda grava o código; o PREÇO/KG é só da Bruna
    await expect(cartao.getByRole("textbox", { name: /PREÇO\/KG/ })).toHaveCount(0);
    await expect(cartao.getByRole("textbox", { name: /Código do SA/ })).toHaveValue(String(SA_OP_RJ));
    // v3.29 (Eduardo, 2026-12-10): "Buscar no Mega" lista os SAs já cadastrados da peça; "Usar" só preenche o campo
    await cartao.getByRole("textbox", { name: /Código do SA/ }).fill("");
    await cartao.getByRole("button", { name: `Buscar no Mega o SA da OP ${OP_RJ}` }).click();
    const busca = page.getByRole("dialog", { name: `Buscar SA no Mega · OP ${OP_RJ}` });
    await expect(busca.getByRole("listitem").filter({ hasText: String(SA_OP_RJ) })).toContainText("desta peça");
    await busca.getByRole("button", { name: `Usar o SA ${SA_OP_RJ}` }).click();
    await expect(busca).toHaveCount(0);
    await expect(cartao.getByRole("textbox", { name: /Código do SA/ })).toHaveValue(String(SA_OP_RJ));
    await cartao.getByRole("button", { name: `Gravar o código do SA da OP ${OP_RJ}` }).click();
    await aviso(page, `Código ${SA_OP_RJ} gravado na OP ${OP_RJ}. Aguardando a confirmação no Mega.`);
    await expect(page.getByRole("article", { name: `OP ${OP_RJ}` }).getByText("Aguardando Mega", { exact: true })).toBeVisible();
    await semErroDeCampo(page);
  });

  test("e2. Cadastro de SA: Financeiro grava o PREÇO/KG", async ({ page }) => {
    await entrar(page, "financeiro");
    // o alerta da Bruna sai quando a Amanda grava o código
    await page.getByRole("button", { name: /^Avisos: \d+ não lido/ }).click();
    await page.getByRole("dialog", { name: "Avisos" }).getByRole("button", { name: new RegExp(`SA ${SA_OP_RJ} da OP ${OP_RJ}.*falta o PREÇO/KG`) }).click();
    const cartao = page.getByRole("article", { name: `OP ${OP_RJ}` });
    await cartao.getByRole("textbox", { name: /PREÇO\/KG/ }).fill("12,50");
    // Bruna, 2026-12-10 (spec v3.30): gravar o PREÇO/KG não baixa mais; antes do 1º preço o botão do COP nem aparece
    const botaoListagem = page.getByRole("button", { name: /^Baixar listagem para faturamento do COP \d+$/ });
    await expect(botaoListagem).toHaveCount(0);
    let baixouAoGravar = false;
    page.on("download", () => { baixouAoGravar = true; });
    await cartao.getByRole("button", { name: `Gravar o PREÇO/KG da OP ${OP_RJ}` }).click();
    await aviso(page, `PREÇO/KG gravado na OP ${OP_RJ}.`);
    await expect(page.getByRole("article", { name: `OP ${OP_RJ}` }).getByRole("textbox", { name: /PREÇO\/KG/ })).toHaveValue("12,5");
    expect(baixouAoGravar, "gravar o PREÇO/KG não baixa a listagem").toBe(false);
    page.removeAllListeners("download");
    // a listagem (.xlsx) sai pelo botão do topo do COP, quando a Bruna quiser
    const baixou = page.waitForEvent("download");
    await botaoListagem.click();
    expect((await baixou).suggestedFilename()).toMatch(/^listagem_faturamento_COP_\d+_\d{8}_\d{4}\.xlsx$/);
    await semErroDeCampo(page);
  });

  test("e3. Cadastro de SA: Admin confirma o SA pelo botão de teste", async ({ page }) => {
    await entrar(page, "admin");
    await irPeloMenu(page, "Cadastro de SA");
    const cartao = page.getByRole("article", { name: `OP ${OP_RJ}` });
    await cartao.getByRole("button", { name: /^Confirmar SA \(teste\)/ }).click();
    await aviso(page, `SA ${SA_OP_RJ} da OP ${OP_RJ} confirmado em teste (sem ler o Mega).`);

    // 2026-12-16 (spec v3.33): na aba Confirmados, filtro pela data do SA e "Exportar para Excel" = listagem para faturamento
    await page.getByRole("button", { name: "Confirmados", exact: true }).click();
    const conf = page.getByRole("article", { name: `OP ${OP_RJ}` });
    const [dd, mm, aaaa] = ((await conf.locator("dt", { hasText: /^Data$/ }).locator("xpath=following-sibling::dd").textContent()) ?? "").trim().split("/");
    await page.getByLabel("De", { exact: true }).fill(`${aaaa}-${mm}-${dd}`);
    await expect(page.getByLabel("Até", { exact: true })).toHaveValue(`${aaaa}-${mm}-${dd}`);
    await expect(conf).toBeVisible();
    const exportar = page.getByRole("link", { name: "Exportar para Excel" });
    await expect(exportar).toHaveAttribute("href", new RegExp(`listagem-faturamento\\.xlsx\\?.*de=${aaaa}-${mm}-${dd}&ate=${aaaa}-${mm}-${dd}`));
    const baixou = page.waitForEvent("download");
    await exportar.click();
    expect((await baixou).suggestedFilename()).toMatch(new RegExp(`^listagem_faturamento_${aaaa}${mm}${dd}_\\d{8}_\\d{4}\\.xlsx$`));
    await semErroDeCampo(page);
  });

  test("f. Informar NF e Enviar o COP (Operação RJ)", async ({ page }) => {
    await entrar(page, "rj");
    await irPeloMenu(page, "Montar envio (COP)");
    await page.getByRole("link", { name: estado.cop, exact: true }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(`COP nº ${estado.cop}`);
    await expect(page.getByText(/SAs confirmados em Itu: 1 de 1 · PREÇO\/KG: 1 de 1 · NF informada: 0 de 1/)).toBeVisible();

    await page.getByRole("button", { name: "Informar NF" }).click();
    const nf = page.getByRole("dialog", { name: `NF de transferência do COP ${estado.cop}` });
    await nf.getByLabel("Nº da NF").fill(estado.nfTransferencia);
    await nf.getByRole("button", { name: "Informar NF" }).click();
    await aviso(page, `NF ${estado.nfTransferencia} informada.`);

    await page.getByRole("button", { name: "Enviar", exact: true }).click();
    const enviar = page.getByRole("dialog", { name: `Enviar COP ${estado.cop}` });
    await expect(enviar.getByText("SAs confirmados e NF informada. Pode enviar.")).toBeVisible();
    await semPendencias(enviar);
    await enviar.getByRole("button", { name: "Enviar COP" }).click();
    await aviso(page, "COP enviado. Itu foi avisado do material em trânsito.");
    await expect(page.getByText("Enviado · em trânsito").first()).toBeVisible();
    await semErroDeCampo(page);
  });

  test("g. Receber em Itu (Estoque Itu): COP recebido e solicitação concluída", async ({ page }) => {
    await entrar(page, "estoque");
    await irPeloMenu(page, "Receber em Itu");
    const cartao = page.getByRole("listitem").filter({ hasText: `COP ${estado.cop}` });
    await cartao.getByRole("button", { name: "Conferir e receber" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(`Receber material do RJ · COP nº ${estado.cop}`);
    await expect(page.getByRole("checkbox", { name: "Chegou" })).toBeChecked();
    await page.getByRole("button", { name: "Conferir recebimento" }).click();
    await expect(page.getByText("Pesos dentro do esperado.")).toBeVisible();
    await page.getByRole("button", { name: "Confirmar recebimento" }).click();
    await aviso(page, "1 item(ns) recebido(s). Peças cortadas ficam concluídas.");
    await semErroDeCampo(page);

    await page.goto(estado.urlSolicitacao);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(`OP ${OP_RJ}`);
    await expect(page.getByText("Concluída", { exact: true }).first()).toBeVisible();
    await page.goto(estado.urlLote);
    await expect(page.locator(".saldos")).toContainText(`Saldo${kgBr(estado.pesoEntrada - estado.pesoReal)} kg`);
  });
});

