/**
 * Ponta a ponta pelas telas do EstoqueACK (Playwright + Chrome instalado, sem baixar navegador).
 *
 * Um comando sobe tudo num ambiente descartável, NUNCA a homologação:
 *   - API (uvicorn, backend/) com APP_ENV=e2e, banco SQLite numa pasta temporária (apagado e semeado a cada rodada
 *     por app.jobs.semear_e2e), Mega falso (MEGA_FALSO=true, recusado fora de APP_ENV=e2e) e MODO_TESTE=true
 *     (botão "Confirmar SA (teste)" do Admin, contrato §7.1);
 *   - frontend buildado (vite build) servido pelo vite preview, com o proxy /api do vite.config.ts apontando
 *     para a API acima (API_ALVO).
 *
 * Variáveis opcionais: E2E_PYTHON (Python com as dependências do backend; padrão backend/.venv no Windows,
 * backend/.venv/bin/python ou "python" no Linux), E2E_PORTA_API (8765), E2E_PORTA_WEB (4317), E2E_PASTA (pasta
 * temporária do banco e do build).
 */
import { defineConfig } from "@playwright/test";
import { existsSync } from "node:fs";
import os from "node:os";
import path from "node:path";

const RAIZ = path.resolve(__dirname, "../../..");
const BACKEND = path.join(RAIZ, "backend");
const FRONTEND = path.join(RAIZ, "frontend");
const WINDOWS = process.platform === "win32";
const CI = !!process.env.CI;

const PORTA_API = Number(process.env.E2E_PORTA_API ?? 8765);
const PORTA_WEB = Number(process.env.E2E_PORTA_WEB ?? 4317);
const PASTA = process.env.E2E_PASTA ?? path.join(os.tmpdir(), "estoqueack-e2e-telas");
const BANCO = path.join(PASTA, "e2e.db").replace(/\\/g, "/");
const DIST = path.join(PASTA, "dist");

function python(): string {
  if (process.env.E2E_PYTHON) return process.env.E2E_PYTHON;
  const venv = WINDOWS ? path.join(BACKEND, ".venv", "Scripts", "python.exe") : path.join(BACKEND, ".venv", "bin", "python");
  return existsSync(venv) ? venv : "python";
}
const q = (s: string) => `"${s}"`;
const PY = q(python());

export default defineConfig({
  testDir: "./testes",
  outputDir: "./resultados",
  // um servidor e um banco para todos: os caminhos rodam em fila, sem repetir (instabilidade tem de aparecer)
  workers: 1,
  fullyParallel: false,
  retries: 0,
  forbidOnly: CI,
  timeout: 90_000,
  expect: { timeout: 15_000 },
  reporter: CI
    ? [["list"], ["html", { open: "never", outputFolder: "relatorio" }], ["github"]]
    : [["list"], ["html", { open: "never", outputFolder: "relatorio" }]],
  use: {
    baseURL: `http://127.0.0.1:${PORTA_WEB}`,
    channel: "chrome",           // Chrome já instalado (Windows do Eduardo e runner ubuntu-latest)
    headless: true,
    locale: "pt-BR",
    viewport: { width: 1366, height: 900 },
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    actionTimeout: 15_000,
  },
  webServer: [
    {
      name: "API",
      cwd: BACKEND,
      command: `${PY} -m app.jobs.semear_e2e && ${PY} -m uvicorn app.main:app --host 127.0.0.1 --port ${PORTA_API} --no-access-log`,
      url: `http://127.0.0.1:${PORTA_API}/api/saude`,
      env: {
        APP_ENV: "e2e",
        DATABASE_URL: `sqlite:///${BANCO}`,
        MEGA_FALSO: "true",
        MEGA_HABILITADO: "false",
        MODO_TESTE: "true",
        PYTHONIOENCODING: "utf-8",
        PYTHONUNBUFFERED: "1",
      },
      reuseExistingServer: false,   // banco sempre novo: nunca aproveita servidor que já esteja rodando
      timeout: 120_000,
      stdout: "ignore",
      stderr: "pipe",
    },
    {
      name: "Telas",
      cwd: FRONTEND,
      command: `npx vite build --outDir ${q(DIST)} --emptyOutDir && npx vite preview --outDir ${q(DIST)} --host 127.0.0.1 --port ${PORTA_WEB} --strictPort`,
      url: `http://127.0.0.1:${PORTA_WEB}/`,
      env: { API_ALVO: `http://127.0.0.1:${PORTA_API}` },
      reuseExistingServer: false,
      timeout: 180_000,
      stdout: "ignore",
      stderr: "pipe",
    },
  ],
});
