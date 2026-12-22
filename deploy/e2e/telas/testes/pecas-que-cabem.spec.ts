/**
 * Pedir corte com lote sem peso para todas as peças da OP (spec v3.34 T07, Eduardo, 2026-12-22): a tela libera só o que
 * o lote comporta, pede outro lote para o restante e mostra a OP e a medida acabada no Corte e na Revisão.
 */
import { CT_RJ_CURTO, CT_RJ_LONGO, OP_VARIOS_LOTES as OP, aviso, entrar, expect, irPeloMenu, semErroDeCampo, test } from "./apoio";

test("Pedir corte: o lote só recebe as peças que comporta e o restante sai de outro lote", async ({ page }) => {
  await entrar(page, "estoque");
  await irPeloMenu(page, "Pedir corte");
  await page.getByLabel("Nº da OP").fill(String(OP));
  await page.getByRole("button", { name: "Buscar OP" }).click();
  await page.getByLabel("Liga").selectOption("H13");
  await expect(page.getByLabel("Comprimento (mm)")).toHaveValue("1080");
  await page.getByRole("button", { name: "Continuar: escolher lote" }).first().click();

  // um lote só, sem peso para as 8: recebe 6 e a tela pede outro lote para as 2 que faltam
  await expect(page.getByRole("region", { name: "Material H13 22X210" })).toContainText("dá para 6 de 8 peças");
  await page.getByRole("checkbox", { name: new RegExp(CT_RJ_CURTO) }).check();
  await expect(page.getByLabel("Peças deste lote")).toHaveValue("6");
  const total = page.getByRole("status").filter({ hasText: "Total:" });
  await expect(total).toContainText("Total: 6 de 8 peças. O material marcado só dá para 6 peças: escolha outro lote para as 2 que faltam.");

  // no passo do corte aparecem a OP, a medida acabada e a medida de corte; pedir 8 desse lote não passa
  await page.getByRole("button", { name: "Continuar: dados do corte" }).first().click();
  const conferencia = page.getByRole("region", { name: `Conferência da OP ${OP}` });
  await expect(conferencia).toContainText("18 × 180 × 1080");
  await expect(conferencia).toContainText("PECA TESTE 18X180X1080MM");
  const curto = page.getByRole("region", { name: /^Corte do lote/ });
  await expect(curto).toContainText("22 × 185 × 1085");
  const revisar = page.getByRole("button", { name: "Continuar: revisar" }).first();
  await curto.getByLabel("Quantidade de peças").fill("8");
  await expect(curto.getByRole("alert")).toContainText("Este lote só comporta 6 peças");
  await expect(revisar).toBeDisabled();
  // o sobremetal muda a conta: com 200 mm a mais no comprimento cabem 5
  await curto.getByLabel("Quantidade de peças").fill("6");
  await expect(revisar).toBeEnabled();
  await curto.getByLabel(/^Sobremetal no comprimento/).fill("200");
  await expect(curto.getByRole("alert")).toContainText("Este lote só comporta 5 peças");
  await curto.getByLabel(/^Sobremetal no comprimento/).fill("5");

  // outro lote para o restante: 6 + 2
  await page.getByRole("button", { name: "Escolher outro lote" }).click();
  await page.getByRole("checkbox", { name: new RegExp(CT_RJ_LONGO) }).check();
  await expect(total).toContainText("Total: 8 de 8 peças.");
  await page.getByRole("button", { name: "Continuar: dados do corte" }).first().click();
  await expect(page.getByRole("region", { name: /^Corte do lote/ }).getByLabel("Quantidade de peças").nth(0)).toHaveValue("6");
  await expect(page.getByRole("region", { name: /^Corte do lote/ }).getByLabel("Quantidade de peças").nth(1)).toHaveValue("2");
  await revisar.click();

  // revisão: OP, medida acabada e os dois lotes
  await expect(conferencia).toContainText("18 × 180 × 1080");
  const linha = (ct: string) => page.getByRole("row").filter({ hasText: ct });
  await expect(linha(CT_RJ_CURTO).getByRole("cell").nth(2)).toHaveText("6");
  await expect(linha(CT_RJ_LONGO).getByRole("cell").nth(2)).toHaveText("2");
  await expect(linha(CT_RJ_CURTO)).toContainText("5 mm no comprimento");

  // sobremetal acima de 20 %: pede justificativa antes de enviar (regra que já existia)
  for (const just of await page.getByRole("textbox", { name: /[Jj]ustific/ }).all()) await just.fill("Só há esta bitola no RJ");
  for (const ciente of await page.getByRole("checkbox", { name: /ciente/i }).all()) await ciente.check();
  await page.getByRole("button", { name: "Enviar ao RJ" }).first().click();
  await aviso(page, "Enviada ao RJ.");
  await semErroDeCampo(page);
});
