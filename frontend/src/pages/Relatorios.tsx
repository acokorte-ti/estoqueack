import { useEffect, useMemo, useState, type ReactNode } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { api, data, ESTOQUE_NOME, kg, pct, qs, reais } from "../api/cliente";
import { useSessao } from "../api/sessao";

/* T19 Relatórios (F1.1, primeira parte, 2026-12-15): para o controle de matéria-prima. Somente leitura; a Operação RJ
   vê só o RJ no Rio (a API trava o filtro). Regras na spec T19 e em docs/api/02_contrato_fase1.md §19. */

const ABAS = [
  { id: "resumo", nome: "Visão geral", periodo: true },
  { id: "estoque", nome: "Estoque", periodo: false },
  { id: "movimentacoes", nome: "Movimentações", periodo: true },
  { id: "consumo", nome: "Mais consumidos", periodo: true },
  { id: "perdas", nome: "Perdas e real × previsto", periodo: true },
  { id: "giro", nome: "Lotes parados", periodo: false },
  { id: "excecoes", nome: "Exceções", periodo: true },
] as const;
type Aba = (typeof ABAS)[number]["id"];

const ESTOQUES = ["ESTOQUE_MEGA", "RJ_NO_RIO", "RJ_EM_ITU"];
const CATEGORIAS: Record<string, string> = {
  ABERTURA: "Abertura e acertos da carga", ENTRADA: "Entradas (NF e Mega)", CORTE_RJ: "Corte no RJ (peça cortada)",
  TRANSFERENCIA: "Peça inteira do RJ para Itu", CONSUMO_OP: "Consumo em OP em Itu", PERDA: "Perda de corte e sucata",
  SOBRA_RETO: "Sobra e RETO", AJUSTE: "Ajustes e origem atribuída",
};
const AGRUPAR: Record<string, string> = { liga_bitola: "Liga × bitola", liga: "Liga", cliente: "Cliente", op: "OP", conteiner: "Contêiner" };
const TIPO_LOTE: Record<string, string> = { ORIGINAL: "Original", SOBRA: "Sobra", RETO: "RETO" };

type Q = Record<string, string | number | boolean | undefined>;
interface Parte { estoque?: string; tipo?: string; liga?: string; kg: number; pct: number | null; lotes: number; valor_rs: number; por_estoque?: Record<string, number> }
interface TotaisEstoque { kg: number; lotes: number; reservado_kg: number; disponivel_kg: number; reservado_pct: number | null; valor_rs: number; kg_sem_custo: number }
interface Categoria { categoria: string; nome: string; movimentos: number; entrada_kg: number; saida_kg: number; liquido_kg: number; por_estoque: Record<string, number> }
interface Saldo { total_kg: number; por_estoque: Record<string, number> }
interface Mov {
  id: number; data: string; registrado_em: string; tipo: string; tipo_descricao: string; categoria: string; kg: number; pecas: number | null;
  op: number | null; cop: number | null; sa: number | null; documento: string | null; justificativa: string | null; usuario: string | null;
  lote_id: number; lote: string; estoque: string | null; liga: string; bitola: string; conteiner: string | null; da_carga: boolean; solicitacao_id: number | null;
}
interface ItemConsumo { chave: string; nome: string; consumo_kg: number; perda_kg: number; perda_pct: number | null; pecas: number; cortes: number; ops: number;
  corte_rj_kg: number; consumo_op_kg: number; pct: number | null; pct_acumulado: number | null; classe: "A" | "B" | "C" }
interface Mes { mes: string; consumo_kg: number }
interface Aprov { liga: string; cortes: number; usado_kg: number; consumo_kg: number; sobra_kg: number; perda_kg: number; acima_limite: number;
  consumo_pct: number | null; sobra_pct: number | null; perda_pct: number | null }
interface Rp { cortes: number; previsto_kg: number; real_kg: number; diferenca_kg: number; diferenca_pct: number | null; acima: number; abaixo: number; fora_pct: number | null;
  origem?: string; liga?: string; sem_pesagem_itu?: number }
interface Caso { origem: string; data: string; op: number | null; lote_id: number; lote: string; liga: string; bitola: string; previsto_kg: number; real_kg: number;
  diferenca_kg: number; diferenca_pct: number; limite_pct: number; situacao: "ACIMA" | "ABAIXO" | "OK"; solicitacao_id?: number | null }
interface Limites { perda_max_pct: number; excesso_pct: number; excesso_rj_inteiro_pct: number; falta_pct: number }
interface Faixa { faixa: string; kg: number; lotes: number; pct: number | null }
interface Excecao extends Mov { tipo_excecao: string; tipo_excecao_descricao: string; ocorrencias: { codigo: string; justificativa: string }[] }
interface Divergencia { id: number; registrado_em: string; cop: number; op: number | null; tipo: string; pecas: number | null; kg: number | null; observacao: string;
  usuario: string | null; lote_id: number; lote: string; liga: string; bitola: string }
interface ResumoExc { TOLERANCIA: number; AJUSTE: number; ESTORNO: number; DIVERGENCIA: number; ajuste_kg: number }

const doisDig = (n: number) => String(n).padStart(2, "0");
const iso = (d: Date) => `${d.getFullYear()}-${doisDig(d.getMonth() + 1)}-${doisDig(d.getDate())}`;
function atalho(t: "mes" | "mes_passado" | "90" | "ano"): { de: string; ate: string } {
  const h = new Date();
  if (t === "mes_passado") return { de: iso(new Date(h.getFullYear(), h.getMonth() - 1, 1)), ate: iso(new Date(h.getFullYear(), h.getMonth(), 0)) };
  if (t === "90") return { de: iso(new Date(h.getFullYear(), h.getMonth(), h.getDate() - 89)), ate: iso(h) };
  if (t === "ano") return { de: iso(new Date(h.getFullYear(), 0, 1)), ate: iso(h) };
  return { de: iso(new Date(h.getFullYear(), h.getMonth(), 1)), ate: iso(h) };
}
const ATALHOS = [{ t: "mes", n: "Este mês" }, { t: "mes_passado", n: "Mês passado" }, { t: "90", n: "Últimos 90 dias" }, { t: "ano", n: "Este ano" }] as const;
const mesBr = (m: string) => new Date(`${m}-01T12:00:00`).toLocaleDateString("pt-BR", { month: "short", year: "numeric" });
const dataHora = (s: string) => new Date(s).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
const sinal = (v: number) => (v > 0 ? `+${kg(v)}` : kg(v));
const classeKg = (v: number) => (v > 0 ? "num positivo" : v < 0 ? "num negativo" : "num");

/** Busca o relatório 300 ms depois do último filtro; resposta de um filtro antigo não sobrescreve a nova. */
function useRelatorio<T>(url: string) {
  const [r, setR] = useState<T | null>(null);
  const [erro, setErro] = useState("");
  const [carregando, setCarregando] = useState(true);
  useEffect(() => {
    let vivo = true;
    setCarregando(true);
    const t = window.setTimeout(() => {
      setErro("");
      api.get<T>(url)
        .then((x) => { if (vivo) { setR(x); setCarregando(false); } })
        .catch((e: Error) => { if (vivo) { setErro(e.message); setCarregando(false); } });
    }, 300);
    return () => { vivo = false; window.clearTimeout(t); };
  }, [url]);
  return { r, erro, carregando };
}

export default function Relatorios() {
  const { usuario } = useSessao();
  const soRj = usuario?.perfil === "OPERACAO_RJ";
  const nav = useNavigate();
  const params = useParams();
  const [sp] = useSearchParams();
  const aba: Aba = ABAS.find((a) => a.id === params["*"])?.id ?? "resumo";
  const def = ABAS.find((a) => a.id === aba)!;
  const [f, setF] = useState(() => {
    const dia = sp.get("dia");   // link do aviso diário de exceções no sino: /relatorios/excecoes?dia=AAAA-MM-DD
    const p = atalho("mes");
    return { de: dia ?? sp.get("de") ?? p.de, ate: dia ?? sp.get("ate") ?? p.ate, estoque: "", liga: "", conteiner: "" };
  });
  const m = (p: Partial<typeof f>) => setF((x) => ({ ...x, ...p }));
  const base = useMemo<Q>(() => ({ estoque: soRj ? undefined : f.estoque || undefined, liga: f.liga.trim() || undefined, conteiner: f.conteiner.trim() || undefined }), [f.estoque, f.liga, f.conteiner, soRj]);
  const comPeriodo = useMemo<Q>(() => ({ ...base, de: f.de || undefined, ate: f.ate || undefined }), [base, f.de, f.ate]);
  const q = def.periodo ? comPeriodo : base;

  return (
    <>
      <header className="cabecalho">
        <h1>Relatórios</h1>
        <p>{soRj ? "Material do RJ no Rio: movimentações, consumo, real × previsto e lotes parados." : "Para o controle de matéria-prima: estoque, movimentações, o que mais sai, perdas, real × previsto, lotes parados e exceções. Todo relatório exporta para Excel."}</p>
      </header>
      <div className="chips abas-relatorio" role="group" aria-label="Relatório">
        {ABAS.map((a) => (
          <button key={a.id} type="button" className="chip" aria-pressed={aba === a.id} onClick={() => nav(`/relatorios/${a.id}`)}>{a.nome}</button>
        ))}
      </div>
      <div className="barra-filtros">
        {def.periodo ? (
          <>
            <label>De<input type="date" value={f.de} onChange={(e) => m({ de: e.target.value })} /></label>
            <label>até<input type="date" value={f.ate} onChange={(e) => m({ ate: e.target.value })} /></label>
            <div className="chips" role="group" aria-label="Período pronto">
              {ATALHOS.map((a) => {
                const p = atalho(a.t);
                return <button key={a.t} type="button" className="chip" aria-pressed={f.de === p.de && f.ate === p.ate} onClick={() => m(p)}>{a.n}</button>;
              })}
            </div>
          </>
        ) : <p className="desc periodo-hoje">Posição de hoje (sem período).</p>}
        {!soRj && (
          <label>Estoque
            <select value={f.estoque} onChange={(e) => m({ estoque: e.target.value })}>
              <option value="">Todos</option>
              {ESTOQUES.map((e) => <option key={e} value={e}>{ESTOQUE_NOME[e]}</option>)}
            </select>
          </label>
        )}
        <label>Liga<input value={f.liga} onChange={(e) => m({ liga: e.target.value.toUpperCase() })} placeholder="H13" /></label>
        <label>Contêiner<input value={f.conteiner} onChange={(e) => m({ conteiner: e.target.value.toUpperCase() })} /></label>
      </div>

      {aba === "resumo" && <Resumo q={q} irPara={(a) => nav(`/relatorios/${a}`)} />}
      {aba === "estoque" && <EstoqueRel q={q} soRj={soRj} />}
      {aba === "movimentacoes" && <Movimentacoes q={q} />}
      {aba === "consumo" && <Consumo q={q} />}
      {aba === "perdas" && <Perdas q={q} />}
      {aba === "giro" && <Giro q={q} />}
      {aba === "excecoes" && <Excecoes q={q} />}
    </>
  );
}

// ---------------- peças comuns ----------------

function Estado({ erro, carregando, vazio }: { erro: string; carregando: boolean; vazio?: boolean }) {
  if (erro) return <p className="erro" role="alert">{erro}</p>;
  if (carregando && vazio) return <p className="desc" aria-live="polite">Carregando…</p>;
  return null;
}

function Exportar({ nome, q }: { nome: string; q: Q }) {
  return <a className="secundario pequeno" href={`/api/relatorios/${nome}.xlsx${qs(q)}`} download>Exportar para Excel</a>;
}

function Indicador({ rotulo, valor, detalhe }: { rotulo: string; valor: ReactNode; detalhe?: ReactNode }) {
  return (
    <div className="indicador">
      <span className="indicador-rotulo">{rotulo}</span>
      <strong className="indicador-valor">{valor}</strong>
      {detalhe && <span className="indicador-detalhe">{detalhe}</span>}
    </div>
  );
}

/** Barras horizontais de uma série só (um tom): comprimento ∝ kg, a maior ocupa o trilho; valor e % em texto. */
function Barras({ titulo, itens, vazio = "Nada no período" }: { titulo: string; itens: { nome: ReactNode; chave: string; kg: number; pct?: number | null; dica?: string }[]; vazio?: string }) {
  const max = Math.max(0, ...itens.map((i) => i.kg));
  return (
    <section className="painel-form bloco-relatorio" aria-label={titulo}>
      <h2>{titulo}</h2>
      {itens.length === 0 ? <p className="desc">{vazio}</p> : (
        <ul className="barras">
          {itens.map((i) => (
            <li key={i.chave} title={i.dica ?? `${i.chave}: ${kg(i.kg)} kg${i.pct !== undefined ? ` (${pct(i.pct)})` : ""}`}>
              <span className="barras-nome">{i.nome}</span>
              <span className="barras-trilho" aria-hidden="true"><span style={{ width: `${max > 0 ? Math.max(i.kg, 0) / max * 100 : 0}%` }} /></span>
              <span className="barras-kg">{kg(i.kg)} kg</span>
              {i.pct !== undefined && <span className="barras-pct">{pct(i.pct)}</span>}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

const nomeEstoque = (e: string) => <span className={`estoque-tag ${e}`}>{ESTOQUE_NOME[e] ?? e}</span>;

// ---------------- Visão geral ----------------

interface ResumoR {
  estoque: { totais: TotaisEstoque; por_estoque: Parte[]; por_tipo: Parte[]; por_liga: Parte[] };
  periodo: { saldo_inicial_kg: number; saldo_final_kg: number; entradas_kg: number; consumo_kg: number; perda_kg: number; ajustes_kg: number; sobra_reto_gerada_kg: number; movimentos: number };
  mais_consumidos: ItemConsumo[]; consumo_por_mes: Mes[]; aproveitamento_itu: Aprov; real_previsto: Rp; limites: Limites;
  giro: { dias: number; parado_kg: number; parado_pct: number | null; lotes_parados: number; parado_valor_rs: number; faixas: Faixa[] };
  excecoes: ResumoExc;
}

function Resumo({ q, irPara }: { q: Q; irPara: (a: Aba) => void }) {
  const { r, erro, carregando } = useRelatorio<ResumoR>(`/relatorios/resumo${qs(q)}`);
  if (!r) return <Estado erro={erro} carregando={carregando} vazio />;
  const e = r.estoque, p = r.periodo, ap = r.aproveitamento_itu, rp = r.real_previsto, ex = r.excecoes;
  const nExc = ex.TOLERANCIA + ex.AJUSTE + ex.ESTORNO + ex.DIVERGENCIA;
  return (
    <>
      <Estado erro={erro} carregando={carregando} />
      <div className="indicadores" aria-busy={carregando}>
        <Indicador rotulo="Estoque hoje" valor={`${kg(e.totais.kg)} kg`} detalhe={`${e.totais.lotes} lotes${e.totais.valor_rs ? ` · R$ ${reais(e.totais.valor_rs)}` : ""}`} />
        <Indicador rotulo="Consumo no período" valor={`${kg(p.consumo_kg)} kg`} detalhe={<button type="button" className="link" onClick={() => irPara("consumo")}>Ver o que mais saiu</button>} />
        <Indicador rotulo="Entradas no período" valor={`${kg(p.entradas_kg)} kg`} detalhe={`Saldo ${kg(p.saldo_inicial_kg)} → ${kg(p.saldo_final_kg)} kg`} />
        <Indicador rotulo="Perda de corte em Itu" valor={pct(ap.perda_pct)} detalhe={`${kg(ap.perda_kg)} kg em ${ap.cortes} corte(s) · limite ${pct(r.limites.perda_max_pct)}`} />
        <Indicador rotulo="Real × previsto" valor={rp.cortes ? `${rp.acima + rp.abaixo} de ${rp.cortes}` : "—"}
          detalhe={rp.cortes ? <>cortes fora da tolerância · diferença {pct(rp.diferenca_pct)} <button type="button" className="link" onClick={() => irPara("perdas")}>Ver</button></> : "sem cortes no período"} />
        <Indicador rotulo={`Parado há ${r.giro.dias} dias ou mais`} valor={`${kg(r.giro.parado_kg)} kg`} detalhe={<>{pct(r.giro.parado_pct)} do estoque · {r.giro.lotes_parados} lote(s) <button type="button" className="link" onClick={() => irPara("giro")}>Ver</button></>} />
        <Indicador rotulo="Exceções registradas" valor={String(nExc)} detalhe={<>{ex.TOLERANCIA} tolerância · {ex.AJUSTE} ajuste · {ex.ESTORNO} estorno · {ex.DIVERGENCIA} transporte <button type="button" className="link" onClick={() => irPara("excecoes")}>Ver</button></>} />
      </div>
      <div className="grade-relatorio">
        <Barras titulo="Estoque hoje por local" itens={e.por_estoque.filter((x) => x.kg > 0).map((x) => ({ chave: x.estoque!, nome: nomeEstoque(x.estoque!), kg: x.kg, pct: x.pct }))} />
        <Barras titulo="Estoque hoje por tipo de lote" itens={e.por_tipo.map((x) => ({ chave: x.tipo!, nome: TIPO_LOTE[x.tipo!] ?? x.tipo, kg: x.kg, pct: x.pct }))} />
        <Barras titulo="Ligas com mais estoque hoje" itens={e.por_liga.map((x) => ({ chave: x.liga!, nome: x.liga, kg: x.kg, pct: x.pct }))} />
        <Barras titulo="Mais consumidos no período (liga × bitola)" itens={r.mais_consumidos.map((x) => ({ chave: x.chave, nome: x.nome, kg: x.consumo_kg, pct: x.pct }))} />
        <Barras titulo="Consumo por mês" itens={r.consumo_por_mes.map((x) => ({ chave: x.mes, nome: mesBr(x.mes), kg: x.consumo_kg }))} />
        <Barras titulo="Estoque hoje por tempo sem movimento" itens={r.giro.faixas.map((x) => ({ chave: x.faixa, nome: x.faixa, kg: x.kg, pct: x.pct }))} />
      </div>
      <p className="dica">Consumo = corte no RJ (peça cortada) + consumo em OP em Itu, sem os estornos. Peça inteira mandada para Itu é transferência, não consumo. Cada movimento conta na data do fato (data do corte, da entrada), no horário de Brasília.</p>
    </>
  );
}

// ---------------- Estoque ----------------

interface EstoqueR { totais: TotaisEstoque; por_estoque: Parte[]; por_tipo: Parte[]; por_liga: Parte[];
  maiores_linhas: { chave: string; liga: string; bitola: string; lotes: number; kg: number; pct: number | null; por_estoque: Record<string, number> }[] }

function EstoqueRel({ q, soRj }: { q: Q; soRj: boolean }) {
  const { r, erro, carregando } = useRelatorio<EstoqueR>(`/relatorios/estoque${qs(q)}`);
  const cols = soRj ? ["RJ_NO_RIO"] : ESTOQUES;
  return (
    <>
      <div className="barra-acoes"><span className="contagem">{r ? `${r.totais.lotes} lote(s) com saldo` : ""}</span><Exportar nome="estoque" q={q} /></div>
      <Estado erro={erro} carregando={carregando} vazio={!r} />
      {r && (
        <>
          <div className="indicadores">
            <Indicador rotulo="Em estoque" valor={`${kg(r.totais.kg)} kg`} detalhe={`${r.totais.lotes} lotes`} />
            <Indicador rotulo="Reservado" valor={`${kg(r.totais.reservado_kg)} kg`} detalhe={`${pct(r.totais.reservado_pct)} · disponível ${kg(r.totais.disponivel_kg)} kg`} />
            <Indicador rotulo="Valor (R$/kg do lote)" valor={`R$ ${reais(r.totais.valor_rs)}`} detalhe={r.totais.kg_sem_custo > 0 ? `${kg(r.totais.kg_sem_custo)} kg sem R$/kg ficam fora` : "todos os lotes com R$/kg"} />
          </div>
          <div className="grade-relatorio">
            <Barras titulo="Por local" itens={r.por_estoque.filter((x) => x.kg > 0).map((x) => ({ chave: x.estoque!, nome: nomeEstoque(x.estoque!), kg: x.kg, pct: x.pct }))} />
            <Barras titulo="Por tipo de lote" itens={r.por_tipo.map((x) => ({ chave: x.tipo!, nome: TIPO_LOTE[x.tipo!] ?? x.tipo, kg: x.kg, pct: x.pct }))} />
          </div>
          <section className="painel-form bloco-relatorio" aria-label="Por liga">
            <h2>Por liga</h2>
            <div className="tabela-rolagem">
              <table className="tabela">
                <thead><tr><th>Liga</th><th className="num">kg</th><th className="num">%</th><th className="num">Lotes</th>{cols.map((c) => <th key={c} className="num">{ESTOQUE_NOME[c]}</th>)}<th className="num">Valor R$</th></tr></thead>
                <tbody>
                  {r.por_liga.map((x) => (
                    <tr key={x.liga}><td><strong>{x.liga}</strong></td><td className="num">{kg(x.kg)}</td><td className="num">{pct(x.pct)}</td><td className="num">{x.lotes}</td>
                      {cols.map((c) => <td key={c} className="num">{kg(x.por_estoque?.[c] ?? 0)}</td>)}<td className="num">{x.valor_rs ? reais(x.valor_rs) : "—"}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <section className="painel-form bloco-relatorio" aria-label="Maiores linhas liga × bitola">
            <h2>Maiores linhas liga × bitola</h2>
            <div className="tabela-rolagem">
              <table className="tabela">
                <thead><tr><th>Liga × bitola</th><th className="num">Lotes</th><th className="num">kg</th><th className="num">%</th>{cols.map((c) => <th key={c} className="num">{ESTOQUE_NOME[c]}</th>)}</tr></thead>
                <tbody>
                  {r.maiores_linhas.map((x) => (
                    <tr key={x.chave}><td>{x.chave}</td><td className="num">{x.lotes}</td><td className="num">{kg(x.kg)}</td><td className="num">{pct(x.pct)}</td>
                      {cols.map((c) => <td key={c} className="num">{kg(x.por_estoque[c] ?? 0)}</td>)}</tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </>
  );
}

// ---------------- Movimentações ----------------

interface MovR { saldo_inicial: Saldo; saldo_final: Saldo; entradas_kg: number; saidas_kg: number; liquido_kg: number; conferencia_kg: number;
  categorias: Categoria[]; total: number; pagina: number; por_pagina: number; itens: Mov[] }

function Movimentacoes({ q }: { q: Q }) {
  const [cat, setCat] = useState("");
  const [op, setOp] = useState("");
  const [pag, setPag] = useState(1);
  const filtro = useMemo(() => ({ ...q, categoria: cat || undefined, op: /^\d+$/.test(op.trim()) ? op.trim() : undefined }), [q, cat, op]);
  useEffect(() => setPag(1), [filtro]);
  const { r, erro, carregando } = useRelatorio<MovR>(`/relatorios/movimentacoes${qs({ ...filtro, pagina: pag, por_pagina: 100 })}`);
  const paginas = r ? Math.max(1, Math.ceil(r.total / r.por_pagina)) : 1;
  const usadas = r?.categorias.filter((c) => c.movimentos > 0) ?? [];
  return (
    <>
      <div className="barra-filtros">
        <label>Categoria
          <select value={cat} onChange={(e) => setCat(e.target.value)}>
            <option value="">Todas</option>
            {Object.entries(CATEGORIAS).map(([k, n]) => <option key={k} value={k}>{n}</option>)}
          </select>
        </label>
        <label>OP<input inputMode="numeric" value={op} onChange={(e) => setOp(e.target.value)} /></label>
        <span className="topo-espaco" />
        <Exportar nome="movimentacoes" q={filtro} />
      </div>
      <Estado erro={erro} carregando={carregando} vazio={!r} />
      {r && (
        <>
          <section className="painel-form bloco-relatorio" aria-label="Resumo do período">
            <h2>Resumo do período</h2>
            <p className="desc">Saldo inicial + entradas − saídas = saldo final, por categoria e por estoque. A categoria e a OP filtram só a lista de baixo.</p>
            <div className="tabela-rolagem">
              <table className="tabela">
                <thead><tr><th>Categoria</th><th className="num">Movimentos</th><th className="num">Entrada kg</th><th className="num">Saída kg</th><th className="num">Líquido kg</th>{ESTOQUES.map((e) => <th key={e} className="num">{ESTOQUE_NOME[e]}</th>)}</tr></thead>
                <tbody>
                  <tr><td><strong>Saldo inicial</strong></td><td></td><td></td><td></td><td className="num"><strong>{kg(r.saldo_inicial.total_kg)}</strong></td>{ESTOQUES.map((e) => <td key={e} className="num">{kg(r.saldo_inicial.por_estoque[e] ?? 0)}</td>)}</tr>
                  {usadas.map((c) => (
                    <tr key={c.categoria}><td>{c.nome}</td><td className="num">{c.movimentos}</td><td className="num">{kg(c.entrada_kg)}</td><td className="num">{kg(c.saida_kg)}</td>
                      <td className={classeKg(c.liquido_kg)}>{sinal(c.liquido_kg)}</td>{ESTOQUES.map((e) => <td key={e} className={classeKg(c.por_estoque[e] ?? 0)}>{sinal(c.por_estoque[e] ?? 0)}</td>)}</tr>
                  ))}
                  <tr><td><strong>Saldo final</strong></td><td></td><td className="num">{kg(r.entradas_kg)}</td><td className="num">{kg(r.saidas_kg)}</td><td className="num"><strong>{kg(r.saldo_final.total_kg)}</strong></td>{ESTOQUES.map((e) => <td key={e} className="num">{kg(r.saldo_final.por_estoque[e] ?? 0)}</td>)}</tr>
                </tbody>
              </table>
            </div>
            {Math.abs(r.conferencia_kg) > 0.001 && <p className="validacao erro">A conta não fecha: diferença de {kg(r.conferencia_kg)} kg. Avise o Admin.</p>}
          </section>
          <div className="barra-acoes"><span className="contagem">{r.total} movimento(s)</span></div>
          {r.itens.length === 0 ? <div className="estado-vazio"><strong>Nenhum movimento com esses filtros</strong></div> : (
            <div className="tabela-rolagem">
              <table className="tabela">
                <thead><tr><th>Data</th><th>Movimento</th><th>Lote</th><th>Estoque</th><th>Material</th><th className="num">kg</th><th>OP / COP</th><th>Usuário</th><th>Justificativa / documento</th></tr></thead>
                <tbody>
                  {r.itens.map((x) => (
                    <tr key={x.id}>
                      <td>{data(x.data)}</td>
                      <td>{x.tipo_descricao}<br /><span className="desc">{CATEGORIAS[x.categoria]}{x.da_carga ? " · carga" : ""}</span></td>
                      <td><Link to={`/estoque/${x.lote_id}`}>{x.lote}</Link></td>
                      <td>{x.estoque && nomeEstoque(x.estoque)}</td>
                      <td>{x.liga} {x.bitola}<br /><span className="desc">{x.conteiner ?? "sem contêiner"}</span></td>
                      <td className={classeKg(x.kg)}>{sinal(x.kg)}</td>
                      <td>{x.op ? (x.solicitacao_id ? <Link to={`/solicitacoes/${x.solicitacao_id}`}>OP {x.op}</Link> : `OP ${x.op}`) : "—"}{x.cop ? ` · COP ${x.cop}` : ""}</td>
                      <td>{x.usuario ?? "—"}</td>
                      <td className="texto-longo">{x.justificativa ?? x.documento ?? ""}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {paginas > 1 && (
            <div className="paginacao">
              <button className="secundario" disabled={pag <= 1} onClick={() => setPag(pag - 1)}>Anterior</button>
              <span>Página {pag} de {paginas}</span>
              <button className="secundario" disabled={pag >= paginas} onClick={() => setPag(pag + 1)}>Próxima</button>
            </div>
          )}
        </>
      )}
    </>
  );
}

// ---------------- Mais consumidos ----------------

interface ConsumoR { total_kg: number; perda_kg: number; pecas: number; por_mes: Mes[]; itens: ItemConsumo[] }

function Consumo({ q }: { q: Q }) {
  const [agrupar, setAgrupar] = useState("liga_bitola");
  const filtro = useMemo(() => ({ ...q, agrupar }), [q, agrupar]);
  const { r, erro, carregando } = useRelatorio<ConsumoR>(`/relatorios/consumo${qs(filtro)}`);
  const contagem = { A: 0, B: 0, C: 0 };
  r?.itens.forEach((i) => { contagem[i.classe] += 1; });
  return (
    <>
      <div className="barra-filtros">
        <label>Agrupar por
          <select value={agrupar} onChange={(e) => setAgrupar(e.target.value)}>{Object.entries(AGRUPAR).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>
        </label>
        <span className="topo-espaco" />
        <Exportar nome="consumo" q={filtro} />
      </div>
      <Estado erro={erro} carregando={carregando} vazio={!r} />
      {r && (
        <>
          <div className="indicadores">
            <Indicador rotulo="Consumo no período" valor={`${kg(r.total_kg)} kg`} detalhe={`${r.pecas} peça(s)`} />
            <Indicador rotulo="Perda de corte e sucata" valor={`${kg(r.perda_kg)} kg`} detalhe={`${pct(r.total_kg + r.perda_kg > 0 ? Math.round(r.perda_kg / (r.total_kg + r.perda_kg) * 1000) / 10 : null)} do que saiu`} />
            <Indicador rotulo="Curva ABC" valor={`${contagem.A} · ${contagem.B} · ${contagem.C}`} detalhe="itens A · B · C" />
          </div>
          {r.itens.length === 0 ? <div className="estado-vazio"><strong>Nenhum consumo no período</strong>Mude o período ou tire algum filtro.</div> : (
            <div className="tabela-rolagem">
              <table className="tabela">
                <thead><tr><th className="num">Nº</th><th>{AGRUPAR[agrupar]}</th><th>Participação</th><th className="num">Consumo kg</th><th className="num">% acum.</th><th>ABC</th>
                  <th className="num">Corte no RJ</th><th className="num">Consumo em OP (Itu)</th><th className="num">Perda kg</th><th className="num">Peças</th><th className="num">Cortes</th><th className="num">OPs</th></tr></thead>
                <tbody>
                  {r.itens.map((g, n) => (
                    <tr key={g.chave}>
                      <td className="num">{n + 1}</td><td><strong>{g.nome}</strong></td>
                      <td className="celula-barra" title={`${pct(g.pct)} do consumo`}><span className="barras-trilho" aria-hidden="true"><span style={{ width: `${Math.max(g.pct ?? 0, 0)}%` }} /></span>{pct(g.pct)}</td>
                      <td className="num">{kg(g.consumo_kg)}</td><td className="num">{pct(g.pct_acumulado)}</td>
                      <td><span className={`etiqueta-abc abc-${g.classe}`}>{g.classe}</span></td>
                      <td className="num">{kg(g.corte_rj_kg)}</td><td className="num">{kg(g.consumo_op_kg)}</td>
                      <td className="num">{kg(g.perda_kg)}{g.perda_kg > 0 ? <span className="desc"> ({pct(g.perda_pct)})</span> : null}</td>
                      <td className="num">{g.pecas}</td><td className="num">{g.cortes}</td><td className="num">{g.ops}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          <p className="dica">Consumo = corte no RJ (peça cortada) + consumo em OP em Itu, sem os estornos. Curva ABC: A são os itens que juntos fazem os primeiros 80 % do consumo, B os próximos 15 %, C o resto.</p>
          <Barras titulo="Consumo por mês" itens={r.por_mes.map((x) => ({ chave: x.mes, nome: mesBr(x.mes), kg: x.consumo_kg }))} />
        </>
      )}
    </>
  );
}

// ---------------- Perdas e real × previsto ----------------

interface PerdasR { limites: Limites; aproveitamento_itu: { ligas: Aprov[]; total: Aprov };
  real_previsto: { total: Rp; por_origem: Rp[]; por_liga: Rp[]; casos: Caso[] } }
const ORIGEM: Record<string, string> = { CORTE_RJ: "Corte no RJ", CORTE_ITU: "Corte em Itu" };
const SITUACAO = { ACIMA: { n: "acima", c: "ruim" }, ABAIXO: { n: "abaixo", c: "atencao" }, OK: { n: "dentro", c: "ok" } } as const;

function Perdas({ q }: { q: Q }) {
  const { r, erro, carregando } = useRelatorio<PerdasR>(`/relatorios/perdas${qs(q)}`);
  const [soFora, setSoFora] = useState(true);
  if (!r) return <><div className="barra-acoes"><span /><Exportar nome="perdas" q={q} /></div><Estado erro={erro} carregando={carregando} vazio /></>;
  const t = r.aproveitamento_itu.total, rp = r.real_previsto.total, l = r.limites;
  const casos = r.real_previsto.casos.filter((c) => !soFora || c.situacao !== "OK");
  const linhaRp = (nome: ReactNode, a: Rp) => (
    <tr key={String(a.origem ?? a.liga ?? "total")}><td>{nome}</td><td className="num">{a.cortes}</td><td className="num">{kg(a.previsto_kg)}</td><td className="num">{kg(a.real_kg)}</td>
      <td className={classeKg(a.diferenca_kg)}>{sinal(a.diferenca_kg)}</td><td className="num">{pct(a.diferenca_pct)}</td><td className="num">{a.acima}</td><td className="num">{a.abaixo}</td><td className="num">{pct(a.fora_pct)}</td></tr>
  );
  return (
    <>
      <div className="barra-acoes"><span className="contagem" /><Exportar nome="perdas" q={q} /></div>
      <Estado erro={erro} carregando={carregando} />
      <div className="indicadores">
        <Indicador rotulo="Perda de corte em Itu" valor={pct(t.perda_pct)} detalhe={<>{kg(t.perda_kg)} kg de {kg(t.usado_kg)} kg usados · limite {pct(l.perda_max_pct)}{t.acima_limite > 0 && <> · <span className="etiqueta ruim">{t.acima_limite} acima</span></>}</>} />
        <Indicador rotulo="Aproveitamento em Itu" valor={pct(t.consumo_pct)} detalhe={`foi para a OP · sobra ${pct(t.sobra_pct)}`} />
        <Indicador rotulo="Real × previsto" valor={pct(rp.diferenca_pct)} detalhe={`${kg(rp.real_kg)} kg pesados × ${kg(rp.previsto_kg)} kg previstos`} />
        <Indicador rotulo="Fora da tolerância" valor={`${rp.acima + rp.abaixo} de ${rp.cortes}`} detalhe={<>{rp.acima} acima · {rp.abaixo} abaixo{rp.sem_pesagem_itu ? ` · ${rp.sem_pesagem_itu} corte(s) em Itu sem pesagem ficam fora` : ""}</>} />
      </div>
      <section className="painel-form bloco-relatorio" aria-label="Aproveitamento dos cortes em Itu">
        <h2>Aproveitamento dos cortes em Itu, por liga</h2>
        <p className="desc">Material usado = consumo da OP + sobra + perda de corte. Limite da perda: {pct(l.perda_max_pct)} do material usado (T23).</p>
        {t.cortes === 0 ? <p className="desc">Nenhum corte em Itu no período.</p> : (
          <div className="tabela-rolagem">
            <table className="tabela">
              <thead><tr><th>Liga</th><th className="num">Cortes</th><th className="num">Usado kg</th><th className="num">Consumo kg</th><th className="num">Consumo %</th><th className="num">Sobra kg</th><th className="num">Sobra %</th><th className="num">Perda kg</th><th className="num">Perda %</th><th className="num">Acima do limite</th></tr></thead>
              <tbody>
                {[...r.aproveitamento_itu.ligas, t].map((g) => (
                  <tr key={g.liga}><td>{g.liga === "Total" ? <strong>Total</strong> : g.liga}</td><td className="num">{g.cortes}</td><td className="num">{kg(g.usado_kg)}</td><td className="num">{kg(g.consumo_kg)}</td><td className="num">{pct(g.consumo_pct)}</td>
                    <td className="num">{kg(g.sobra_kg)}</td><td className="num">{pct(g.sobra_pct)}</td><td className="num">{kg(g.perda_kg)}</td><td className="num">{pct(g.perda_pct)}</td><td className="num">{g.acima_limite}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <section className="painel-form bloco-relatorio" aria-label="Peso real × previsto">
        <h2>Peso real × previsto</h2>
        <p className="desc">Corte no RJ: peso real × previsto das peças cortadas (tolerância +{pct(l.excesso_pct)} / −{pct(l.falta_pct)}). Corte em Itu: consumo pesado × previsto (+{pct(l.excesso_pct)} no Estoque Mega, +{pct(l.excesso_rj_inteiro_pct)} no material do RJ). Corte estornado não entra.</p>
        {rp.cortes === 0 ? <p className="desc">Nenhum corte com previsto no período.</p> : (
          <>
            <div className="tabela-rolagem">
              <table className="tabela">
                <thead><tr><th>Grupo</th><th className="num">Cortes</th><th className="num">Previsto kg</th><th className="num">Real kg</th><th className="num">Diferença kg</th><th className="num">Diferença %</th><th className="num">Acima</th><th className="num">Abaixo</th><th className="num">Fora %</th></tr></thead>
                <tbody>
                  {linhaRp(<strong>Total</strong>, rp)}
                  {r.real_previsto.por_origem.map((a) => linhaRp(ORIGEM[a.origem!] ?? a.origem, a))}
                  {r.real_previsto.por_liga.map((a) => linhaRp(`Liga ${a.liga}`, a))}
                </tbody>
              </table>
            </div>
            <div className="barra-acoes" style={{ marginTop: "var(--esp-4)" }}>
              <span className="contagem">{casos.length} corte(s)</span>
              <label className="marcar"><input type="checkbox" checked={soFora} onChange={(e) => setSoFora(e.target.checked)} /><span>Só os fora da tolerância</span></label>
            </div>
            {casos.length > 0 && (
              <div className="tabela-rolagem">
                <table className="tabela">
                  <thead><tr><th>Data</th><th>Origem</th><th>OP</th><th>Lote</th><th>Material</th><th className="num">Previsto kg</th><th className="num">Real kg</th><th className="num">Diferença</th><th>Situação</th></tr></thead>
                  <tbody>
                    {casos.slice(0, 200).map((c, i) => (
                      <tr key={`${c.origem}-${c.lote_id}-${c.data}-${i}`}>
                        <td>{data(c.data)}</td><td>{ORIGEM[c.origem]}</td>
                        <td>{c.op ? (c.solicitacao_id ? <Link to={`/solicitacoes/${c.solicitacao_id}`}>{c.op}</Link> : c.op) : "—"}</td>
                        <td><Link to={`/estoque/${c.lote_id}`}>{c.lote}</Link></td><td>{c.liga} {c.bitola}</td>
                        <td className="num">{kg(c.previsto_kg)}</td><td className="num">{kg(c.real_kg)}</td>
                        <td className={classeKg(c.diferenca_kg)}>{sinal(c.diferenca_kg)} ({pct(c.diferenca_pct)})</td>
                        <td><span className={`etiqueta ${SITUACAO[c.situacao].c}`}>{SITUACAO[c.situacao].n} (limite {pct(c.limite_pct)})</span></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {casos.length > 200 && <p className="dica">Mostrando os 200 maiores desvios. O Excel traz todos.</p>}
              </div>
            )}
          </>
        )}
      </section>
    </>
  );
}

// ---------------- Lotes parados ----------------

interface GiroR { dias: number; total_kg: number; lotes: number; parado_kg: number; parado_pct: number | null; lotes_parados: number; parado_valor_rs: number; faixas: Faixa[];
  itens: { id: number; codigo: string; estoque: string; liga: string; bitola: string; descricao: string; conteiner: string | null; tipo: string; saldo_kg: number;
    ultimo_movimento: string; dias_parado: number; valor_rs: number | null }[] }

function Giro({ q }: { q: Q }) {
  const [dias, setDias] = useState("");
  const filtro = useMemo(() => ({ ...q, dias: /^\d+$/.test(dias.trim()) && Number(dias) > 0 ? dias.trim() : undefined }), [q, dias]);
  const { r, erro, carregando } = useRelatorio<GiroR>(`/relatorios/giro${qs(filtro)}`);
  return (
    <>
      <div className="barra-filtros">
        <label>Parado há (dias)<input inputMode="numeric" value={dias} placeholder={r ? String(r.dias) : "180"} onChange={(e) => setDias(e.target.value)} /></label>
        <span className="topo-espaco" />
        <Exportar nome="giro" q={filtro} />
      </div>
      <Estado erro={erro} carregando={carregando} vazio={!r} />
      {r && (
        <>
          <div className="indicadores">
            <Indicador rotulo={`Parado há ${r.dias} dias ou mais`} valor={`${kg(r.parado_kg)} kg`} detalhe={`${pct(r.parado_pct)} de ${kg(r.total_kg)} kg em estoque`} />
            <Indicador rotulo="Lotes parados" valor={`${r.lotes_parados} de ${r.lotes}`} detalhe="lotes com saldo" />
            <Indicador rotulo="Valor parado" valor={`R$ ${reais(r.parado_valor_rs)}`} detalhe="só os lotes com R$/kg" />
          </div>
          <Barras titulo="Estoque por tempo sem movimento" itens={r.faixas.map((x) => ({ chave: x.faixa, nome: `${x.faixa} (${x.lotes} lote${x.lotes === 1 ? "" : "s"})`, kg: x.kg, pct: x.pct }))} />
          {r.itens.length === 0 ? <div className="estado-vazio"><strong>Nenhum lote parado há {r.dias} dias ou mais</strong></div> : (
            <div className="tabela-rolagem">
              <table className="tabela">
                <thead><tr><th>Lote</th><th>Estoque</th><th>Material</th><th>Contêiner</th><th>Tipo</th><th className="num">Saldo kg</th><th>Último movimento</th><th className="num">Dias parado</th><th className="num">Valor R$</th></tr></thead>
                <tbody>
                  {r.itens.slice(0, 300).map((x) => (
                    <tr key={x.id}>
                      <td><Link to={`/estoque/${x.id}`}>{x.codigo}</Link></td><td>{nomeEstoque(x.estoque)}</td>
                      <td>{x.liga} {x.bitola}<br /><span className="desc">{x.descricao}</span></td><td>{x.conteiner ?? "—"}</td><td>{TIPO_LOTE[x.tipo] ?? x.tipo}</td>
                      <td className="num">{kg(x.saldo_kg)}</td><td>{data(x.ultimo_movimento)}</td><td className="num">{x.dias_parado}</td><td className="num">{x.valor_rs !== null ? reais(x.valor_rs) : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {r.itens.length > 300 && <p className="dica">Mostrando os 300 maiores. O Excel traz todos os {r.itens.length}.</p>}
            </div>
          )}
        </>
      )}
    </>
  );
}

// ---------------- Exceções ----------------

interface ExcecoesR { resumo: ResumoExc; itens: Excecao[]; divergencias: Divergencia[] }
const EXC_CLASSE: Record<string, string> = { TOLERANCIA: "atencao", AJUSTE: "info", ESTORNO: "ruim" };

function Excecoes({ q }: { q: Q }) {
  const { r, erro, carregando } = useRelatorio<ExcecoesR>(`/relatorios/excecoes${qs(q)}`);
  return (
    <>
      <div className="barra-acoes"><span className="contagem">Pela data em que foi registrado. A carga inicial não entra.</span><Exportar nome="excecoes" q={q} /></div>
      <Estado erro={erro} carregando={carregando} vazio={!r} />
      {r && (
        <>
          <div className="indicadores">
            <Indicador rotulo="Tolerâncias justificadas" valor={String(r.resumo.TOLERANCIA)} detalhe='"estou ciente" com justificativa' />
            <Indicador rotulo="Ajustes de inventário" valor={String(r.resumo.AJUSTE)} detalhe={`${sinal(r.resumo.ajuste_kg)} kg no total`} />
            <Indicador rotulo="Estornos" valor={String(r.resumo.ESTORNO)} />
            <Indicador rotulo="Divergências de transporte" valor={String(r.resumo.DIVERGENCIA)} detalhe="no recebimento em Itu" />
          </div>
          {r.itens.length === 0 ? <div className="estado-vazio"><strong>Nenhuma exceção no período</strong></div> : (
            <div className="tabela-rolagem">
              <table className="tabela">
                <thead><tr><th>Registrado em</th><th>Exceção</th><th>Lote</th><th>Material</th><th className="num">kg</th><th>OP</th><th>Usuário</th><th>Justificativa</th></tr></thead>
                <tbody>
                  {r.itens.map((x) => (
                    <tr key={x.id}>
                      <td>{dataHora(x.registrado_em)}{x.data !== x.registrado_em.slice(0, 10) && <><br /><span className="desc">fato em {data(x.data)}</span></>}</td>
                      <td><span className={`etiqueta ${EXC_CLASSE[x.tipo_excecao] ?? "info"}`}>{x.tipo_excecao_descricao}</span><br /><span className="desc">{x.tipo_descricao}</span></td>
                      <td><Link to={`/estoque/${x.lote_id}`}>{x.lote}</Link><br />{x.estoque && nomeEstoque(x.estoque)}</td>
                      <td>{x.liga} {x.bitola}</td>
                      <td className={classeKg(x.kg)}>{sinal(x.kg)}</td>
                      <td>{x.op ? (x.solicitacao_id ? <Link to={`/solicitacoes/${x.solicitacao_id}`}>{x.op}</Link> : x.op) : "—"}</td>
                      <td>{x.usuario ?? "—"}</td>
                      <td className="texto-longo">
                        {x.ocorrencias.length > 0 ? x.ocorrencias.map((o) => <span key={o.codigo} className="ocorrencia-just"><code>{o.codigo}</code> {o.justificativa}</span>) : x.justificativa}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {r.divergencias.length > 0 && (
            <section className="painel-form bloco-relatorio" aria-label="Divergências de transporte">
              <h2>Divergências de transporte</h2>
              <div className="tabela-rolagem">
                <table className="tabela">
                  <thead><tr><th>Registrado em</th><th>COP</th><th>OP</th><th>Tipo</th><th className="num">Peças</th><th className="num">kg</th><th>Lote</th><th>Usuário</th><th>Observação</th></tr></thead>
                  <tbody>
                    {r.divergencias.map((d) => (
                      <tr key={d.id}><td>{dataHora(d.registrado_em)}</td><td>{d.cop}</td><td>{d.op ?? "—"}</td><td>{d.tipo.replace("_", " ").toLowerCase()}</td>
                        <td className="num">{d.pecas ?? "—"}</td><td className="num">{d.kg !== null ? kg(d.kg) : "—"}</td><td><Link to={`/estoque/${d.lote_id}`}>{d.lote}</Link></td><td>{d.usuario ?? "—"}</td><td className="texto-longo">{d.observacao}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </>
      )}
    </>
  );
}
