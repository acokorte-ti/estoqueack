/**
 * Corte em Itu pelas telas ("Pedir corte" com lote que já está em Itu → lançamento do corte, T13), Estoque Itu:
 *   h1. lote RJ em Itu, sobra que fica no lote (sem sobra fora da bitola)        ← o caso que quebrou em 01/12
 *   h2. lote do Estoque Mega, sem sobra e com o consumo em branco (vale o previsto, Eduardo 2026-12-02) ← quebrou em 01/12
 *   h3. lote do Estoque Mega, sobra fora da bitola marcando "Conferi a regra do RETO"
 * Em 01/12 a tela mandava `conferi_regra_reto: null` quando não havia sobra fora da bitola, a API exigia bool e todo
 * corte em Itu desses dois tipos parava em "Confira o campo …" (duas semanas sem gravar). A vigia de apoio.ts reprova
 * qualquer 422 e qualquer "Confira o campo" na tela.
 */
import { CT_RJ_EM_ITU, MEGA_60X400, MEGA_70X450, OP_MEGA, OP_MEGA_RETO, OP_RJ_EM_ITU, aviso, entrar, expect, irPeloMenu, kgBr,
  kgDoTexto, semErroDeCampo, semPendencias, test } from "./apoio";
import type { Page } from "@playwright/test";

/** Pedir corte → OP → liga → lote em Itu → passo do corte. Devolve o previsto e o lote escolhido. */
async function abrirCorteEmItu(page: Page, op: number, lote: RegExp): Promise<{ previsto: number; codigo: string }> {
  await entrar(page, "estoque");
  await irPeloMenu(page, "Pedir corte");
  await page.getByLabel("Nº da OP").fill(String(op));
  await page.getByRole("button", { name: "Buscar OP" }).click();
  await expect(page.getByRole("region", { name: `OP ${op}` })).toContainText("CLIENTE FICTICIO");
  await page.getByLabel("Liga").selectOption("H13");
  await expect(page.getByLabel("Comprimento (mm)")).not.toHaveValue("");
  await page.getByRole("button", { name: "Continuar: escolher lote" }).first().click();
  await page.getByRole("checkbox", { name: lote }).check();
  await page.getByRole("button", { name: "Continuar: dados do corte" }).first().click();

  const cartao = page.getByRole("region", { name: "Lote em Itu" });
  await expect(cartao.getByRole("heading", { name: "Corte em Itu" })).toBeVisible();
  const codigo = /L-\d{6}/.exec((await cartao.textContent()) ?? "")?.[0];
  expect(codigo, "código do lote no cartão").toBeTruthy();
  const previsto = kgDoTexto(await page.getByText(/^Peso previsto:/).textContent());
  expect(previsto).toBeGreaterThan(0);
  return { previsto, codigo: codigo as string };
}

/** Consumo = previsto (dentro da tolerância; null = em branco, vale o previsto), sobra e o peso do material usado
 * (perda de 1 kg, abaixo dos 6 %). */
async function preencherCorte(page: Page, consumo: number | null, sobra: number, usado: number): Promise<void> {
  if (consumo !== null) await page.getByLabel(/Consumo da OP \(kg, balança\)/).fill(kgBr(consumo));
  if (sobra > 0) await page.getByLabel("Sobra (kg, balança)").fill(kgBr(sobra));
  await page.getByText("Peso do material usado, data e observação").click();
  await page.getByLabel("Peso do material usado (kg)").fill(kgBr(usado));
}

async function conferir(page: Page): Promise<void> {
  await expect(page.getByText(/Para conferir, preencha/)).toHaveCount(0);
  await page.getByRole("button", { name: "Conferir corte" }).first().click();
  await expect(page.getByRole("button", { name: "Confirmar corte em Itu" }).first()).toBeVisible();
  await semErroDeCampo(page);
  await semPendencias(page);
}

async function confirmar(page: Page, op: number): Promise<void> {
  await page.getByRole("button", { name: "Confirmar corte em Itu" }).first().click();
  await expect(page.getByRole("heading", { name: `Corte em Itu registrado · OP ${op}` })).toBeVisible();
  await semErroDeCampo(page);
}

async function saldoDoLote(page: Page, codigo: string, esperado: number): Promise<void> {
  await page.goto(`/estoque/${Number(codigo.slice(2))}`);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(codigo);
  await expect(page.locator(".saldos")).toContainText(`Saldo${kgBr(esperado)} kg`);
}

test.describe("Corte em Itu pelas telas (h)", () => {
  test("h1. lote RJ em Itu sem sobra fora da bitola (sobra fica no lote): grava e cria o pedido de SA", async ({ page }) => {
    const { previsto, codigo } = await abrirCorteEmItu(page, OP_RJ_EM_ITU, new RegExp(CT_RJ_EM_ITU));
    const sobra = 20;
    const usado = previsto + sobra + 1;
    await preencherCorte(page, previsto, sobra, usado);
    await expect(page.getByRole("radio", { name: "Sim, fica no lote" })).toBeChecked();
    await expect(page.getByRole("checkbox", { name: "Conferi a regra do RETO" })).toHaveCount(0);
    await conferir(page);
    const saldo = 300 - previsto - 1;     // a sobra na bitola continua no lote; sai consumo + perda
    await expect(page.getByText(`Lote ${codigo} passa de ${kgBr(300)} kg para ${kgBr(saldo)} kg.`, { exact: false })).toBeVisible();
    await expect(page.getByText("Sim (material fiscal RJ)")).toBeVisible();

    await confirmar(page, OP_RJ_EM_ITU);
    await aviso(page, `Consumo ${kgBr(previsto)} kg, sobra ${kgBr(sobra)} kg, perda ${kgBr(1)} kg.`);
    await aviso(page, "Pedido de SA criado");
    await saldoDoLote(page, codigo, saldo);
  });

  test("h2. lote do Estoque Mega sem sobra: grava e mostra o \"Fazer no Mega\"", async ({ page }) => {
    const { previsto, codigo } = await abrirCorteEmItu(page, OP_MEGA, new RegExp(`código Mega ${MEGA_60X400}`));
    const usado = previsto + 1;
    await preencherCorte(page, null, 0, usado);          // consumo em branco: não é mais obrigatório
    await expect(page.getByText(`Em branco, baixa o peso previsto (${kgBr(previsto)} kg).`)).toBeVisible();
    await expect(page.getByRole("checkbox", { name: "Conferi a regra do RETO" })).toHaveCount(0);
    await conferir(page);
    await expect(page.getByText(`Consumo da OP sem pesagem: vale o peso previsto, ${kgBr(previsto)} kg.`, { exact: false })).toBeVisible();
    const saldo = 600 - previsto - 1;
    await expect(page.getByText(`Lote ${codigo} passa de ${kgBr(600)} kg para ${kgBr(saldo)} kg.`, { exact: false })).toBeVisible();

    await confirmar(page, OP_MEGA);
    await aviso(page, `Consumo ${kgBr(previsto)} kg, sobra ${kgBr(0)} kg, perda ${kgBr(1)} kg.`);
    const mega = page.getByRole("heading", { name: "Fazer no Mega" }).locator("..");
    await expect(mega).toContainText(`Baixar ${kgBr(previsto + 1)} kg do código ${MEGA_60X400} na OP ${OP_MEGA}.`);
    await saldoDoLote(page, codigo, saldo);
  });

  test("h3. lote do Estoque Mega com sobra fora da bitola: \"Conferi a regra do RETO\" e lote RETO novo", async ({ page }) => {
    const { previsto, codigo } = await abrirCorteEmItu(page, OP_MEGA_RETO, new RegExp(`código Mega ${MEGA_70X450}`));
    const sobra = 15;
    const usado = previsto + sobra + 1;
    await preencherCorte(page, previsto, sobra, usado);
    await page.getByRole("radio", { name: "Não, mudou de medida" }).check();
    // a espessura da sobra vem da matéria-prima (70); largura 200 com espessura acima de 50 → RETO
    await expect(page.getByLabel(/Espessura da sobra \(mm\)/)).toHaveValue("70");
    await page.getByLabel(/Largura da sobra \(mm\)/).fill("200");
    await conferir(page);
    const quadro = page.getByRole("status").filter({ hasText: "vai para RETO" });
    await expect(quadro).toContainText("Espessura 70 mm (acima de 50) e largura 200 mm (menor que 250): vai para RETO.");
    const confirmarBotao = page.getByRole("button", { name: "Confirmar corte em Itu" }).first();
    await expect(confirmarBotao).toBeDisabled();          // sem a caixa marcada não grava
    await page.getByRole("checkbox", { name: "Conferi a regra do RETO" }).check();
    await expect(confirmarBotao).toBeEnabled();
    const saldo = 800 - previsto - sobra - 1;
    await expect(page.getByText(`Lote ${codigo} passa de ${kgBr(800)} kg para ${kgBr(saldo)} kg.`, { exact: false })).toBeVisible();

    await confirmar(page, OP_MEGA_RETO);
    await aviso(page, `Consumo ${kgBr(previsto)} kg, sobra ${kgBr(sobra)} kg, perda ${kgBr(1)} kg.`);
    await aviso(page, "Novo lote RETO");
    const mega = page.getByRole("heading", { name: "Fazer no Mega" }).locator("..");
    await expect(mega).toContainText(`Transferir ${kgBr(sobra)} kg do código ${MEGA_70X450}`);
    await saldoDoLote(page, codigo, saldo);
  });
});
