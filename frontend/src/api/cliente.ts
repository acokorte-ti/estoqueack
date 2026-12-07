// Cliente HTTP da API. Sessão em cookie HttpOnly; CSRF enviado no header (double-submit).

import type { components } from "./esquema";

/**
 * Corpo que a API aceita numa gravação, gerado do modelo Pydantic da rota (`openapi.json` → `esquema.d.ts`).
 * Toda chamada que grava checa o corpo: `api.post(url, { ... } satisfies Corpo<"X">)` ou a função que monta o corpo
 * devolve `Corpo<"X">`. Assim, campo que a API não aceita, nome errado ou null onde a API exige valor quebram o
 * build (o 422 do corte em Itu de 2026-12-01 passou porque ninguém comparava a tela com a API).
 * O schema de cada rota está em `openapi.json` (paths → requestBody). API mudou: `python scripts/exportar_openapi.py`
 * na raiz e `npm run tipos-api` aqui, e commitar os dois arquivos gerados.
 */
export type Corpo<N extends keyof components["schemas"]> = components["schemas"][N];

export class ErroApi extends Error {
  constructor(public status: number, message: string, public dados?: unknown) {
    super(message);
  }
}

function lerCookie(nome: string): string | undefined {
  return document.cookie
    .split("; ")
    .find((c) => c.startsWith(nome + "="))
    ?.split("=")[1];
}

function headerCsrf(headers: Record<string, string>) {
  const csrf = lerCookie("ack_csrf");
  if (csrf) headers["X-CSRF-Token"] = decodeURIComponent(csrf);
}

async function requisitar<T>(metodo: string, caminho: string, corpo?: unknown): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json" };
  if (corpo !== undefined) headers["Content-Type"] = "application/json";
  if (metodo !== "GET") headerCsrf(headers);
  const r = await fetch(`/api${caminho}`, {
    method: metodo,
    headers,
    credentials: "same-origin",
    body: corpo === undefined ? undefined : JSON.stringify(corpo),
  });
  return lerResposta<T>(r);
}

/** Envia um arquivo puro no corpo (contrato §16.4: sem multipart; metadados na query). */
async function enviarArquivo<T>(caminho: string, arquivo: Blob): Promise<T> {
  const headers: Record<string, string> = { Accept: "application/json", "Content-Type": arquivo.type || "application/octet-stream" };
  headerCsrf(headers);
  const r = await fetch(`/api${caminho}`, { method: "POST", headers, credentials: "same-origin", body: arquivo });
  return lerResposta<T>(r);
}

async function lerResposta<T>(r: Response): Promise<T> {
  if (r.status === 204) return undefined as T;
  const dados = await r.json().catch(() => undefined);
  if (!r.ok) {
    const detalhe = (dados as { detail?: unknown } | undefined)?.detail;
    const msg =
      typeof detalhe === "string"
        ? detalhe
        : Array.isArray(detalhe)
          ? mensagemCampos(detalhe as ErroCampo[])
          : `Não foi possível concluir (erro ${r.status}).`;
    throw new ErroApi(r.status, msg, dados);
  }
  return dados as T;
}

// 422 do FastAPI/Pydantic: transforma a lista técnica em frase para o usuário.
interface ErroCampo { loc?: (string | number)[]; type?: string }
const NOME_CAMPO: Record<string, string> = {
  login: "Login", nome: "Nome completo", email: "E-mail", senha: "Senha", nova_senha: "Nova senha",
  identificador: "Login ou e-mail", perfil: "Perfil", planta: "Planta",
  // corte em Itu (2026-12-01): nome da tela, não o da API
  op: "OP", lote_id: "Lote", consumo_kg: "Consumo da OP (kg)", sobra_kg: "Sobra (kg)", pecas: "Peças produzidas (número inteiro)",
  peso_usado_kg: "Peso do material usado (kg)", data_corte: "Data do corte", observacao: "Observação",
  sobra_espessura_mm: "Espessura da sobra (mm)", sobra_largura_mm: "Largura da sobra (mm)", sobra_diametro_mm: "Diâmetro da sobra (mm)",
  conferi_regra_reto: "Conferi a regra do RETO",
};
const MSG_CAMPO: Record<string, string> = {
  login: "Login: use nome.sobrenome, em minúsculas e sem acento (ex.: fabiano.camargo).",
  email: "E-mail inválido. Confira o endereço (ex.: nome@acokorte.com.br).",
};
function mensagemCampos(erros: ErroCampo[]): string {
  const campos = [...new Set(erros.map((e) => String(e.loc?.[e.loc.length - 1] ?? "")).filter(Boolean))];
  if (!campos.length) return "Confira os campos preenchidos.";
  return campos.map((c) => MSG_CAMPO[c] ?? `Confira o campo ${NOME_CAMPO[c] ?? c}.`).join(" ");
}

/** Mesmo padrão do backend (schemas.LOGIN_PADRAO): nome.sobrenome */
export const LOGIN_PADRAO = "[a-z]+(\\.[a-z]+)+";

export const api = {
  get: <T,>(c: string) => requisitar<T>("GET", c),
  post: <T,>(c: string, b?: unknown) => requisitar<T>("POST", c, b ?? {}),
  patch: <T,>(c: string, b: unknown) => requisitar<T>("PATCH", c, b),
  put: <T,>(c: string, b: unknown) => requisitar<T>("PUT", c, b),
  delete: <T,>(c: string) => requisitar<T>("DELETE", c),
  arquivo: <T,>(c: string, a: Blob) => enviarArquivo<T>(c, a),
};

/** Resposta do padrão prévia/validação (contrato §1.5). O 409 da gravação traz o mesmo corpo. */
export interface Validacao<R = Record<string, unknown>> {
  ok: boolean;
  ocorrencias: Ocorrencia[];
  resultado: R | null;
}

/** Se o erro for um 409 com corpo de validação, devolve esse corpo; senão, null. */
export function validacaoDoErro<R = Record<string, unknown>>(e: unknown): Validacao<R> | null {
  if (e instanceof ErroApi && e.status === 409) {
    const d = e.dados as Partial<Validacao<R>> | undefined;
    if (d && Array.isArray(d.ocorrencias)) return { ok: false, ocorrencias: d.ocorrencias, resultado: d.resultado ?? null };
  }
  return null;
}

/** Monta a query string ignorando vazios; arrays viram parâmetros repetidos. */
export function qs(p: Record<string, string | number | boolean | null | undefined | (string | number)[]>): string {
  const u = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) {
    if (v === null || v === undefined || v === "") continue;
    if (Array.isArray(v)) v.forEach((x) => u.append(k, String(x)));
    else u.append(k, String(v));
  }
  const s = u.toString();
  return s ? `?${s}` : "";
}

export const ESTOQUE_NOME: Record<string, string> = {
  ESTOQUE_MEGA: "Estoque Mega",
  RJ_NO_RIO: "RJ no Rio",
  RJ_EM_ITU: "RJ em Itu",
};

export const data = (iso: string | null | undefined) =>
  iso ? new Date(iso.length === 10 ? `${iso}T12:00:00` : iso).toLocaleDateString("pt-BR") : "—";

/** Número digitado. Aceita o formato que a tela mostra, com milhar: "1.288,5" → 1288.5 (antes virava NaN e o botão
 * ficava cinza, achado no teste da peça inteira de 2026-12-02). Só vírgula ou só ponto: decimal, como sempre. */
export const num = (s: string) => {
  const t = s.trim();
  if (t === "") return undefined;
  return Number(t.includes(",") ? t.replace(/\./g, "").replace(",", ".") : t);
};

export type Perfil = "ADMIN" | "ESTOQUE" | "OPERACAO_RJ" | "ANALISE" | "FINANCEIRO" | "CADASTRO_SA";

export interface Usuario {
  id: number;
  login: string;
  nome: string;
  email: string | null;
  perfil: Perfil;
  planta: "ITU" | "RJ";
  ativo: boolean;
  trocar_senha: boolean;
  ultimo_login: string | null;
  /** contrato §7.1: alguns backends podem mandar dentro do usuário; o oficial é no nível da sessão */
  modo_teste?: boolean;
}

export interface Sessao {
  usuario: Usuario;
  csrf: string;
  expira_em: string;
  /** contrato §7.1 (R070): true só na homologação com MODO_TESTE ligado */
  modo_teste?: boolean;
}

export interface Ocorrencia {
  codigo: string;
  nivel: "ERRO" | "CIENCIA" | "ALERTA";
  mensagem: string;
  dados: Record<string, unknown>;
}

export const NOME_PERFIL: Record<Perfil, string> = {
  ADMIN: "Administrador",
  ESTOQUE: "Estoque Itu",
  OPERACAO_RJ: "Operação RJ",
  ANALISE: "Análise",
  FINANCEIRO: "Financeiro",
  CADASTRO_SA: "Cadastro de SA",
};

export const kg = (v: number) =>
  v.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
/** Valor em R$ com 2 casas: "1.234,50" (valor precificador, totais). */
export const reais = (v: number) => v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
/** R$/kg (precificador, custo): ao menos 2 casas, até 4: "42,50", "12,3456". */
export const rsKg = (v: number) => v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 4 });
/** Percentual com até 1 casa: "8,1 %"; vazio → "—". */
export const pct = (v: number | null | undefined) =>
  v === null || v === undefined ? "—" : `${v.toLocaleString("pt-BR", { maximumFractionDigits: 1 })} %`;
