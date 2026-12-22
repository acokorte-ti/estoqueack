/**
 * Apoio comum dos testes pelas telas: usuários da semente, login pela tela, menu e a vigia que reprova o teste quando
 * a API responde erro de campo (422) ou erro do servidor (5xx), quando a página tem erro de JavaScript e quando
 * aparece "Confira o campo …" (o caso de 01/12: a tela mandava `conferi_regra_reto: null` e a API exigia bool).
 *
 * Os dados batem com backend/app/jobs/semear_e2e.py (tudo fictício).
 */
import { expect, test as base, type Locator, type Page } from "@playwright/test";

/** Senha de teste fixa e fraca da semente (só existe no banco descartável). */
export const SENHA = "teste123";

export const USUARIOS = {
  estoque: { login: "teste.estoque", nome: "Estoque Teste" },
  rj: { login: "teste.rj", nome: "Operacao Teste" },
  analise: { login: "teste.analise", nome: "Analise Teste" },
  financeiro: { login: "teste.financeiro", nome: "Financeiro Teste" },
  sa: { login: "teste.sa", nome: "Cadastro Sa Teste" },
  admin: { login: "teste.admin", nome: "Admin Teste" },
} as const;
export type PerfilTeste = keyof typeof USUARIOS;

/** OPs e lotes do Mega falso / da semente. */
export const OP_RJ = 900101;          // a–g: corte no RJ (2 peças 45×600×200, SA 990501 na estrutura)
export const SA_OP_RJ = 990501;
export const OP_RJ_EM_ITU = 900201;   // h: corte em Itu do lote RJ em Itu (40×300, contêiner TSTITU01)
export const OP_MEGA = 900301;        // h: corte em Itu do Estoque Mega 60×400 (código 990060), sem sobra
export const OP_MEGA_RETO = 900302;   // h: corte em Itu do Estoque Mega 70×450 (código 990070), sobra fora da bitola
export const OP_PECA_INTEIRA = 900401;  // i: peça inteira do RJ (1 peça 60×580×300 do 70×610 TSTRJ70, SA 990503)
export const SA_OP_PECA_INTEIRA = 990503;
export const CT_RJ_70 = "TSTRJ70";
export const OP_VARIOS_LOTES = 900501;  // 8 peças 18×180×1080: o lote TSTCURTO (22×210) só comporta 6; o resto sai do TSTLONGO
export const CT_RJ_CURTO = "TSTCURTO";
export const CT_RJ_LONGO = "TSTLONGO";
export const CT_RJ_EM_ITU = "TSTITU01";
export const MEGA_60X400 = 990060;
export const MEGA_70X450 = 990070;

/** "96,8" → 96.8 */
export const numeroBr = (t: string) => Number(t.replace(/\./g, "").replace(",", "."));
/** 96.8 → "96,8" (mesmo formato da tela: 1 casa) */
export const kgBr = (v: number) => v.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/** Primeiro "123,4 kg" de um texto. */
export function kgDoTexto(t: string | null): number {
  const m = /([\d.]+,\d+)\s*kg/.exec(t ?? "");
  if (!m) throw new Error(`sem peso em kg no texto: ${t}`);
  return numeroBr(m[1]);
}

const escapar = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

/** Entra pela tela de login com o usuário do perfil e espera o menu. */
export async function entrar(page: Page, perfil: PerfilTeste): Promise<void> {
  const u = USUARIOS[perfil];
  await page.goto("/entrar");
  await page.getByLabel("Login").fill(u.login);
  await page.getByLabel("Senha", { exact: true }).fill(SENHA);
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page.getByRole("navigation", { name: "Navegação principal" })).toBeVisible();
  await expect(page.locator("header.topo")).toContainText(u.nome);
}

/** Abre uma tela pelo menu lateral (nome como em frontend/src/components/Layout.tsx). */
export async function irPeloMenu(page: Page, rotulo: string): Promise<void> {
  await page.getByRole("navigation", { name: "Navegação principal" })
    .getByRole("link", { name: new RegExp(`^${escapar(rotulo)}`) }).click();
  await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
}

/** Mensagem de resultado (role="status") com o texto, entre os avisos que a tela mostra. */
export async function aviso(page: Page, texto: string): Promise<void> {
  await expect(page.getByRole("status").filter({ hasText: texto })).toBeVisible();
}

/** Nenhuma mensagem de erro de campo da API na tela. */
export async function semErroDeCampo(page: Page): Promise<void> {
  await expect(page.getByText(/Confira o campo|Confira os campos preenchidos/)).toHaveCount(0);
}

/** Painel de validação sem bloqueio nem "estou ciente" (os caminhos de teste são limpos). */
export async function semPendencias(area: Page | Locator): Promise<void> {
  await expect(area.getByText("Bloqueia a operação")).toHaveCount(0);
  await expect(area.getByText("Exige “estou ciente”")).toHaveCount(0);
}

interface Vigia { falhas: string[] }

export const test = base.extend<{ vigia: Vigia }>({
  vigia: [async ({ page }, use) => {
    const falhas: string[] = [];
    page.on("response", async (r) => {
      const caminho = new URL(r.url()).pathname;
      if (!caminho.startsWith("/api/")) return;
      const st = r.status();
      if (st === 422 || st >= 500) {
        const corpo = await r.text().catch(() => "");
        falhas.push(`${r.request().method()} ${caminho} → ${st} ${corpo.slice(0, 300)}`);
      }
    });
    page.on("pageerror", (e) => falhas.push(`erro de JavaScript na página: ${e.message}`));
    await use({ falhas });
    expect(falhas, "a API respondeu erro de campo (422) ou erro do servidor, ou a página teve erro").toEqual([]);
    if (!page.isClosed()) await semErroDeCampo(page);
  }, { auto: true }],
});

export { expect };
