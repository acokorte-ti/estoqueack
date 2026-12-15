/**
 * T19 Relatórios pelas telas (F1.1, 2026-12-15). Só leitura: roda em qualquer ordem com os outros caminhos.
 *   r1. Análise: as sete abas abrem sem erro e "Exportar para Excel" baixa a planilha
 *   r2. Operação RJ: sem o filtro de estoque; o estoque do relatório é só o RJ no Rio
 */
import { entrar, expect, irPeloMenu, test } from "./apoio";

const ABAS: [string, RegExp | string][] = [
  ["Visão geral", "Estoque hoje"],
  ["Estoque", "Por local"],
  ["Movimentações", "Resumo do período"],
  ["Mais consumidos", "Consumo no período"],
  ["Perdas e real × previsto", "Aproveitamento dos cortes em Itu, por liga"],
  ["Lotes parados", "Estoque por tempo sem movimento"],
  ["Exceções", "Tolerâncias justificadas"],
];

test.describe("Relatórios pelas telas (r)", () => {
  test("r1. Análise abre as sete abas e exporta para Excel", async ({ page }) => {
    await entrar(page, "analise");
    await irPeloMenu(page, "Relatórios");
    const abas = page.getByRole("group", { name: "Relatório" });
    for (const [aba, texto] of ABAS) {
      await abas.getByRole("button", { name: aba, exact: true }).click();
      await expect(abas.getByRole("button", { name: aba, exact: true })).toHaveAttribute("aria-pressed", "true");
      await expect(page.getByText(texto, { exact: true }).first()).toBeVisible();
    }
    await abas.getByRole("button", { name: "Movimentações", exact: true }).click();
    await page.getByRole("button", { name: "Este ano" }).click();
    await expect(page.getByRole("region", { name: "Resumo do período" })).toContainText("Saldo final");
    const baixa = page.waitForEvent("download");
    await page.getByRole("link", { name: "Exportar para Excel" }).click();
    expect((await baixa).suggestedFilename()).toMatch(/^relatorio_movimentacoes_\d{8}_\d{4}\.xlsx$/);
  });

  test("r2. Operação RJ vê só o RJ no Rio", async ({ page }) => {
    await entrar(page, "rj");
    await irPeloMenu(page, "Relatórios");
    await expect(page.getByRole("combobox", { name: "Estoque" })).toHaveCount(0);
    await page.getByRole("group", { name: "Relatório" }).getByRole("button", { name: "Estoque", exact: true }).click();
    const local = page.getByRole("region", { name: "Por local" });
    await expect(local).toContainText("RJ no Rio");
    await expect(local).not.toContainText("Estoque Mega");
    await expect(local).not.toContainText("RJ em Itu");
  });
});
