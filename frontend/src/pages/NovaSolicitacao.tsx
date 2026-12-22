import { useEffect, useMemo, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { api, data, ErroApi, ESTOQUE_NOME, kg, num, pct, qs, validacaoDoErro, type Corpo, type Validacao } from "../api/cliente";
import PainelValidacao, { confirmacoesValidas, podeGravar, type Confirmacoes } from "../components/PainelValidacao";
import { bloqueiaEm, linkPeca, textoPeca, usePesoReal, type ResumoPesoReal } from "../api/pesoReal";
import LancamentoCorteItu, { CartaoLote } from "../components/LancamentoCorteItu";

/* ------------------------------------------------------------------ tipos da API */

interface ComponenteOp { codigo: number; descricao: string; tipo: "SA" | "MP" | "OUTRO"; um: string | null;
  qtd_necessaria: number | null; qtd_unitaria: number | null; qtd_requisitada: number | null }
interface OpMega {
  numero: number; item_codigo: number | null; item_descricao: string | null;
  cliente: string | null; cliente_codigo: number | null; pedido: string | null; tipo: string | null;
  situacao: string | null; situacao_descricao: string | null; aberta: boolean | null;
  quantidade: number | null; data_recebimento: string | null;
  medida_sugerida: { formato: Formato; espessura: number | null; largura: number | null; diametro: number | null; comprimento: number | null } | null;
  estrutura: ComponenteOp[] | null;
}
type Formato = "RETANGULAR" | "REDONDO";
interface Liga { codigo: string; nome: string; ativo: boolean }
interface LoteCompativel {
  id: number; codigo: string; conteiner: string | null; liga: string; formato: string; bitola: string; descricao: string;
  estoque: string; tipo: string; saldo_kg: number; reservado_kg: number; disponivel_kg: number;
  peso_previsto_kg: number | null; peso_peca_kg: number | null; sobremetal_pct: number | null;
  liga_equivalente?: boolean; substituido_por_id?: number | null; codigo_mega?: number | null;
  /** contrato F1 §1 (spec v3.20): lote da variação MOD da liga pedida (A8MOD na busca do A8, e o contrário) */
  variacao_mod?: boolean;
  indicadores?: { destinacao?: boolean; nota?: boolean; origem_nao_identificada?: boolean };
  /** para refazer o peso por peça quando o sobremetal muda (2026-12-22); null no RETO, ausente na API antiga */
  medida_bitola?: { espessura: number | null; largura: number | null; diametro: number | null } | null;
  densidade?: number;
}
/** Sugestão por liga × bitola (contrato F1 §1, spec v3.5–v3.9 T07, §1.4). Tudo opcional: a API antiga não manda `grupos`. */
interface LoteGrupo {
  id: number; codigo: string; estoque: string; conteiner: string | null; codigo_mega?: number | null; tipo: string;
  saldo_kg: number; reservado_kg: number; disponivel_kg: number; liga?: string; liga_equivalente?: boolean; descricao?: string | null;
  variacao_mod?: boolean;
  indicadores?: LoteCompativel["indicadores"];
}
interface EstoqueGrupo { disponivel_kg: number; lotes: LoteGrupo[] }
interface Grupo {
  chave?: string; liga: string; formato: string; bitola: string; multiplo?: string | null; liga_equivalente?: boolean;
  variacao_mod?: boolean;
  peso_previsto_kg?: number | null; sobremetal_pct?: number | null; peso_necessario_kg?: number | null;
  total_disponivel_kg: number; falta_kg?: number; sobra_kg?: number; so_um_estoque?: boolean; frase?: string;
  estoques: { ITU?: EstoqueGrupo; RJ_NO_RIO?: EstoqueGrupo };
}
type Modo = "CORTAR_RJ" | "TRAZER_INTEIRA";
interface Efeito { lote: string; lote_id: number; material: string; conteiner: string | null; modo: Modo; quantidade: number;
  bruto: { espessura: number | null; largura: number | null; diametro: number | null; comprimento: number | null };
  comprimento_corte_mm: number | null; peso_peca_kg: number | null; peso_previsto_kg: number | null;
  sobremetal_pct: number | null; instrucao: string; saldo_kg: number }
interface ResultadoSolic { frase: string; efeitos: Efeito[]; op?: { pedido?: string | null; cliente?: string | null } }
interface Gravado { solicitacoes: { id: number; numero: string; situacao: string; lote?: { codigo: string } }[] }

interface ItemCorte {
  lote: LoteCompativel;
  modo: Modo;
  quantidade: string;
  sobremetal_c: string;
  sobremetal_l: string;
  bruto: { espessura: string; largura: string; diametro: string; comprimento: string };
  comprimento_barra: string;
  instrucao: string;
  /** opções rápidas marcadas (várias) + texto livre; vão juntos em instrucao_processo, separados por "; " */
  processos: string[];
  processo_livre: string;
  /** kg que a pessoa decidiu usar deste lote (passo 2, só para a conta "necessário × escolhido") */
  kg_uso: string;
}

const PASSOS = ["OP", "Lote", "Corte", "Revisão"];
const PROCESSOS = ["Retificar espessura", "Retificar largura", "Peça bipartida", "Usar sobras"];
/** Opções marcadas + texto livre no mesmo campo, separados por "; " (Eduardo, 2026-11-17). */
const juntarProcessos = (i: { processos: string[]; processo_livre: string }) =>
  [...i.processos, i.processo_livre.trim()].filter(Boolean).join("; ");
const emItu = (l: LoteCompativel) => l.estoque !== "RJ_NO_RIO";
const n2s = (v: number | null | undefined) => (v === null || v === undefined ? "" : String(v).replace(".", ","));
const SITUACAO_BLOQUEIA = ["EN", "CA"]; // Encerrada / Cancelada (R026)

/* ---------- peças que cabem no lote (Eduardo, 2026-12-22): o pedido só promete o que o material dá ---------- */

interface Medida { espessura: number | null; largura: number | null; diametro: number | null; comprimento: number | null }
const positivo = (s: string) => { const n = num(s); return n !== undefined && n > 0 ? n : null; };

/** Medida bruta de corte da peça neste lote: a mesma conta da API (domain/corte.py), com o que a pessoa digitou. */
function brutoDaPeca(i: ItemCorte, med: Medida, formato: Formato): Medida {
  const bit = i.lote.medida_bitola;
  const extraC = num(i.sobremetal_c);
  const comprimento = positivo(i.bruto.comprimento) ?? (med.comprimento ? med.comprimento + (extraC === undefined || Number.isNaN(extraC) ? 5 : extraC) : null);
  if (formato === "REDONDO") {
    return { espessura: null, largura: null, diametro: positivo(i.bruto.diametro) ?? bit?.diametro ?? med.diametro, comprimento };
  }
  const extraL = num(i.sobremetal_l);
  const comSobra = med.largura ? med.largura + (extraL === undefined || Number.isNaN(extraL) ? 5 : extraL) : null;
  const largura = comSobra !== null && bit?.largura && comSobra >= bit.largura - 1e-9 ? bit.largura : comSobra;
  return { espessura: positivo(i.bruto.espessura) ?? bit?.espessura ?? med.espessura, largura: positivo(i.bruto.largura) ?? largura, diametro: null, comprimento };
}
/** kg de uma peça já com o sobremetal; null quando falta medida. */
function kgDaPeca(i: ItemCorte, med: Medida, formato: Formato, qtdConsulta: number): number | null {
  const d = i.lote.densidade;
  const b = brutoDaPeca(i, med, formato);
  if (d && b.comprimento && b.comprimento > 0) {
    if (formato === "REDONDO" && b.diametro) return (Math.PI / 4) * b.diametro * b.diametro * b.comprimento * d * 1e-6;
    if (formato !== "REDONDO" && b.espessura && b.largura) return b.espessura * b.largura * b.comprimento * d * 1e-6;
  }
  return i.lote.peso_previsto_kg ? i.lote.peso_previsto_kg / qtdConsulta : null; // API antiga: previsto com 5 mm
}
/** Quantas peças saem de `disponivel`; fim de lote que cobre só a peça acabada vale 1 (Eduardo, 2026-11-17). */
function pecasQueCabem(disponivel: number, porPeca: number | null, acabada: number | null): number | null {
  if (!porPeca) return null;
  const n = Math.floor(disponivel / porPeca + 1e-6);
  return n === 0 && acabada && disponivel >= acabada ? 1 : n;
}
/** mm sem ponto de milhar: 1080, como se escreve na OP e na planilha */
const mm = (v: number | null | undefined) => (v === null || v === undefined ? "—" : v.toLocaleString("pt-BR", { maximumFractionDigits: 2, useGrouping: false }));
const textoMedida = (m: { espessura?: number | null; largura?: number | null; diametro?: number | null; comprimento?: number | null }) =>
  (m.diametro ? `Ø ${mm(m.diametro)} × ${mm(m.comprimento)}` : `${mm(m.espessura)} × ${mm(m.largura)} × ${mm(m.comprimento)}`);
const nPecas = (n: number) => `${n} ${n === 1 ? "peça" : "peças"}`;
const asQueFaltam = (n: number) => (n === 1 ? "a peça que falta" : `as ${n} que faltam`);

/* ------------------------------------------------------------------ tela */

export default function NovaSolicitacao() {
  const [passo, setPasso] = useState(1);
  const [erro, setErro] = useState("");
  const [ocupado, setOcupado] = useState(false);

  // passo 1
  const [opNum, setOpNum] = useState("");
  const [op, setOp] = useState<OpMega | null>(null);
  const [megaFora, setMegaFora] = useState(false);
  const [opManual, setOpManual] = useState({ item_codigo: "", item_descricao: "", cliente: "" });
  const [ligas, setLigas] = useState<Liga[]>([]);
  const [liga, setLiga] = useState("");
  const [medida, setMedida] = useState({ formato: "RETANGULAR" as Formato, espessura: "", largura: "", diametro: "", comprimento: "" });
  const [medidaSugerida, setMedidaSugerida] = useState(false);

  // passo 2 e 3
  const [lotes, setLotes] = useState<LoteCompativel[] | null>(null);
  const [grupos, setGrupos] = useState<Grupo[] | null>(null);
  const [itens, setItens] = useState<ItemCorte[]>([]);
  /** lotes cujas peças a pessoa digitou: não são ajustados sozinhos (balanceamento, Eduardo 2026-11-17) */
  const [editados, setEditados] = useState<Set<number>>(() => new Set());
  const [prazo, setPrazo] = useState("");
  const [observacao, setObservacao] = useState("");

  // passo 4
  const [validacao, setValidacao] = useState<Validacao<ResultadoSolic> | null>(null);
  const [conf, setConf] = useState<Confirmacoes>({});
  const [gravado, setGravado] = useState<{ enviada: boolean; r: Gravado } | null>(null);

  // bloqueio PESO_REAL_PENDENTE (spec v3.11 T07, R059): peça inteira do RJ sem peso real há mais de N dias
  const { resumo: pesoReal } = usePesoReal();

  useEffect(() => {
    api.get<Liga[]>("/ligas").then((l) => setLigas(l.filter((x) => x.ativo))).catch(() => setLigas([]));
  }, []);

  const quantidadeOp = op?.quantidade ? String(op.quantidade) : "";
  // só as medidas do formato escolhido (ao trocar de retangular para redondo, espessura/largura ficavam no estado e iam para a API)
  const redondo = medida.formato !== "RETANGULAR";
  const med = {
    espessura: redondo ? null : num(medida.espessura) ?? null, largura: redondo ? null : num(medida.largura) ?? null,
    diametro: redondo ? num(medida.diametro) ?? null : null, comprimento: num(medida.comprimento) ?? null,
  };
  // consumo misto (P26(1) opção A): lotes do RJ viram a solicitação; o lote de Itu vai para a T13
  const itensRj = itens.filter((i) => !emItu(i.lote));
  const itemItu = itens.find((i) => emItu(i.lote)) ?? null;
  const itu = !itensRj.length && !!itemItu;
  const misto = !!itemItu && itensRj.length > 0;
  const qtdConsulta = num(quantidadeOp) ?? 1;
  const kgPorPeca = (i: ItemCorte) => kgDaPeca(i, med, medida.formato, qtdConsulta);
  /** Peças que o lote comporta: no disponível (o que se sugere) e no saldo todo, com o reservado (o que a API aceita). */
  const cabem = (i: ItemCorte, kgLote = i.lote.disponivel_kg) =>
    pecasQueCabem(kgLote, kgPorPeca(i), i.lote.peso_peca_kg ? i.lote.peso_peca_kg / qtdConsulta : null);
  /** Peça inteira fica de fora: a quantidade é de barras. */
  const limite = (i: ItemCorte): Limite | null => {
    const n = cabem(i);
    if (n === null || i.modo === "TRAZER_INTEIRA") return null;
    const pedidas = num(i.quantidade) ?? 0;
    return { cabem: n, porPeca: kgPorPeca(i) ?? 0, passou: pedidas > n, itu: emItu(i.lote), bloqueia: !emItu(i.lote) && pedidas > (cabem(i, i.lote.saldo_kg) ?? n) };
  };
  const grupoDoLote = (id: number) =>
    grupos?.find((g) => [...(g.estoques.ITU?.lotes ?? []), ...(g.estoques.RJ_NO_RIO?.lotes ?? [])].some((x) => x.id === id)) ?? null;
  const necessario = (() => {
    if (!itens.length) return null;
    const g = grupoDoLote(itens[0].lote.id);
    return g?.peso_necessario_kg ?? g?.peso_previsto_kg ?? itens[0].lote.peso_previsto_kg ?? null;
  })();
  const kgEscolhido = itens.reduce((t, i) => t + (num(i.kg_uso) ?? 0), 0);
  const kgItu = itens.filter((i) => emItu(i.lote)).reduce((t, i) => t + (num(i.kg_uso) ?? 0), 0);
  const previstoItu = (() => {
    if (!itemItu) return null;
    const k = kgPorPeca(itemItu);
    const q = num(itemItu.quantidade);
    return k && q ? Math.round(k * q * 10) / 10 : num(itemItu.kg_uso) ?? itemItu.lote.peso_previsto_kg;
  })();
  // peça inteira do RJ aguardando peso real no lote de Itu escolhido: o corte resolve a pendência (spec v3.11 §2.2)
  const pecaPendenteItu = itemItu ? pesoReal?.pecas.find((p) => (p.lote_id ? p.lote_id === itemItu.lote.id : !!op && p.op === op.numero)) ?? null : null;

  /* ---------- passo 1: OP ---------- */
  async function buscarOp(e: FormEvent) {
    e.preventDefault();
    setErro("");
    setOp(null);
    setMegaFora(false);
    const n = Number(opNum.trim());
    if (!Number.isInteger(n) || n <= 0) return setErro("Digite o número da OP (só números).");
    setOcupado(true);
    try {
      const r = await api.get<OpMega>(`/mega/op/${n}`);
      setOp(r);
      if (r.medida_sugerida) {
        const m = r.medida_sugerida;
        setMedida({ formato: m.formato, espessura: n2s(m.espessura), largura: n2s(m.largura), diametro: n2s(m.diametro), comprimento: n2s(m.comprimento) });
        setMedidaSugerida(true);
      } else setMedidaSugerida(false);
      if (r.data_recebimento) setPrazo(r.data_recebimento);
      // sugere a liga quando a MP da estrutura cita uma liga cadastrada (só sugestão, editável)
      const mp = r.estrutura?.find((c) => c.tipo === "MP")?.descricao?.toUpperCase() ?? "";
      const achada = ligas.find((l) => new RegExp(`(^|[^A-Z0-9.])${l.codigo.replace(".", "\\.")}([^A-Z0-9]|$)`).test(mp));
      if (achada && !liga) setLiga(achada.codigo);
    } catch (err) {
      if (err instanceof ErroApi && err.status === 503) {
        setMegaFora(true);
        setOp({ numero: n, item_codigo: null, item_descricao: null, cliente: null, cliente_codigo: null, pedido: null, tipo: null,
          situacao: null, situacao_descricao: null, aberta: null, quantidade: null, data_recebimento: null, medida_sugerida: null, estrutura: null });
      } else setErro(err instanceof Error ? err.message : "Não foi possível consultar a OP.");
    } finally {
      setOcupado(false);
    }
  }

  const opBloqueada = !!op?.situacao && SITUACAO_BLOQUEIA.includes(op.situacao);
  const medidaOk =
    medida.comprimento.trim() !== "" &&
    (medida.formato === "RETANGULAR" ? medida.espessura.trim() !== "" && medida.largura.trim() !== "" : medida.diametro.trim() !== "");
  const passo1Ok = !!op && !opBloqueada && !!liga && medidaOk &&
    (!megaFora || (opManual.item_codigo.trim() !== "" && opManual.item_descricao.trim() !== ""));

  /* ---------- passo 2: lotes compatíveis ---------- */
  async function irParaLotes() {
    setErro("");
    setOcupado(true);
    try {
      const r = await api.get<LoteCompativel[] | { itens: LoteCompativel[]; grupos?: Grupo[] }>(
        `/lotes/compativeis${qs({
          liga, formato: medida.formato,
          espessura: med.espessura ?? undefined, largura: med.largura ?? undefined, diametro: med.diametro ?? undefined,
          comprimento: med.comprimento ?? undefined, quantidade: num(quantidadeOp) ?? 1,
        })}`,
      );
      setLotes(Array.isArray(r) ? r : r.itens);
      setGrupos(!Array.isArray(r) && r.grupos?.length ? r.grupos : null);
      setPasso(2);
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Não foi possível buscar os lotes.");
    } finally {
      setOcupado(false);
    }
  }

  function novoItem(l: LoteCompativel): ItemCorte {
    return { lote: l, modo: "CORTAR_RJ", quantidade: quantidadeOp, sobremetal_c: "5", sobremetal_l: "",
      bruto: { espessura: "", largura: "", diametro: "", comprimento: "" }, comprimento_barra: "", instrucao: "", processos: [], processo_livre: "", kg_uso: "" };
  }

  /** Lote do quadro de sugestão com os dados completos da lista (sobremetal, previsto). */
  function loteDoGrupo(gl: LoteGrupo, g: Grupo): LoteCompativel {
    const da = lotes?.find((x) => x.id === gl.id);
    if (da) return da;
    return { id: gl.id, codigo: gl.codigo, conteiner: gl.conteiner, liga: gl.liga ?? g.liga, formato: g.formato, bitola: g.bitola,
      descricao: gl.descricao ?? "", estoque: gl.estoque, tipo: gl.tipo, saldo_kg: gl.saldo_kg, reservado_kg: gl.reservado_kg,
      disponivel_kg: gl.disponivel_kg, codigo_mega: gl.codigo_mega ?? null, peso_previsto_kg: g.peso_previsto_kg ?? null, peso_peca_kg: null, sobremetal_pct: g.sobremetal_pct ?? null,
      liga_equivalente: gl.liga_equivalente, variacao_mod: gl.variacao_mod, indicadores: gl.indicadores };
  }

  /** kg a usar que acompanha as peças: peças × previsto por peça, sem passar do disponível (lote inteiro). */
  const kgDasPecas = (i: ItemCorte, n: number) => {
    const k = kgPorPeca(i);
    return k ? n2s(Math.round(Math.min(i.lote.disponivel_kg, n * k) * 10) / 10) : i.kg_uso;
  };

  /** `n` peças, sem passar do que o lote comporta (sem previsto por peça, não limita). */
  function tetoDePecas(i: ItemCorte, n: number): number {
    const c = i.modo === "TRAZER_INTEIRA" ? null : cabem(i);
    return Math.max(0, c === null ? n : Math.min(n, emItu(i.lote) ? Math.max(1, c) : c));
  }

  /**
   * Balanceamento de peças entre lotes da mesma OP (DECISOES 2026-11-17): do menor disponível para o maior,
   * cada um recebe as peças que comporta e o maior fica com o restante. Vale também para o consumo misto.
   * Nenhum lote, nem o maior nem o único, recebe mais do que comporta (Eduardo, 2026-12-22): o que sobrar da OP
   * aparece como "faltam N peças, marque outro lote". Lote em Itu fica com ao menos 1 (o corte é pesado na hora).
   */
  function distribuir(lista: ItemCorte[]): ItemCorte[] {
    const q = num(quantidadeOp);
    setEditados(new Set());
    if (!q || !lista.length) return lista;
    if (lista.length === 1) {
      const n = tetoDePecas(lista[0], q);
      return lista.map((i) => ({ ...i, quantidade: String(n), kg_uso: n < q ? kgDasPecas(i, n) : i.kg_uso }));
    }
    const ordem = [...lista].sort((a, b) => a.lote.disponivel_kg - b.lote.disponivel_kg);
    const totalDisp = lista.reduce((t, i) => t + i.lote.disponivel_kg, 0);
    const pecas = new Map<number, number>();
    let resto = q;
    ordem.slice(0, -1).forEach((i) => {
      const n = cabem(i) === null
        ? Math.min(Math.max(1, totalDisp > 0 ? Math.floor((q * i.lote.disponivel_kg) / totalDisp) : 0), resto) // sem previsto (RETO)
        : tetoDePecas(i, resto);
      pecas.set(i.lote.id, n);
      resto -= n;
    });
    pecas.set(ordem[ordem.length - 1].lote.id, tetoDePecas(ordem[ordem.length - 1], resto));
    return lista.map((i) => {
      const n = pecas.get(i.lote.id) ?? 0;
      return { ...i, quantidade: String(n), kg_uso: kgDasPecas(i, n) };
    });
  }

  /** A pessoa mudou as peças de um lote: o de maior disponível entre os que ela não editou fecha o total da OP. */
  function mudarPecas(id: number, v: string) {
    const q = num(quantidadeOp);
    const ed = new Set(editados).add(id);
    setEditados(ed);
    const outros = itens.filter((i) => i.lote.id !== id);
    const livres = outros.filter((i) => !ed.has(i.lote.id));
    const alvo = (livres.length ? livres : outros).reduce<ItemCorte | null>((m, i) => (!m || i.lote.disponivel_kg > m.lote.disponivel_kg ? i : m), null);
    const nEditado = num(v);
    const somaFixos = itens.filter((i) => i.lote.id !== alvo?.lote.id)
      .reduce((t, i) => t + ((i.lote.id === id ? nEditado : num(i.quantidade)) ?? 0), 0);
    setItens(itens.map((i) => {
      if (i.lote.id === id) return { ...i, quantidade: v, kg_uso: nEditado !== undefined && !Number.isNaN(nEditado) ? kgDasPecas(i, nEditado) : i.kg_uso };
      if (alvo && q && i.lote.id === alvo.lote.id) {
        const n = tetoDePecas(i, q - somaFixos);
        return { ...i, quantidade: String(n), kg_uso: kgDasPecas(i, n) };
      }
      return i;
    }));
  }

  function alternarLote(l: LoteCompativel) {
    const ja = itens.find((i) => i.lote.id === l.id);
    if (ja) return setItens(distribuir(itens.filter((i) => i.lote.id !== l.id)));
    // sugere usar o que falta para o necessário (a decisão é de quem monta; nada é escolhido sozinho)
    const g = grupoDoLote(l.id);
    const nec = necessario ?? g?.peso_necessario_kg ?? g?.peso_previsto_kg ?? l.peso_previsto_kg ?? 0;
    const falta = Math.max(0, nec - kgEscolhido);
    const item = { ...novoItem(l), kg_uso: n2s(Math.round(Math.min(l.disponivel_kg, falta || l.disponivel_kg) * 10) / 10) };
    // lotes do RJ podem ser vários; de Itu, um por vez (cada um é um corte na T13). Itu + RJ = consumo misto
    if (emItu(l)) return setItens(distribuir([...itens.filter((i) => !emItu(i.lote)), item]));
    setItens(distribuir([...itens, item]));
  }

  /** Passo 2 → 3: as peças já vêm do balanceamento do passo 2; nada é recalculado aqui. */
  const irParaCorte = () => setPasso(3);
  const qtdOpNum = num(quantidadeOp) ?? null;
  const totalPecas = itens.reduce((t, i) => t + (num(i.quantidade) ?? 0), 0);
  const limites = new Map(itens.map((i) => [i.lote.id, limite(i)]));
  const passouDoLote = itensRj.some((i) => limites.get(i.lote.id)?.bloqueia);
  const soCorte = itens.every((i) => i.modo === "CORTAR_RJ");
  /** o material marcado não dá para a OP toda, mesmo usando tudo que cabe */
  const comportam = itens.reduce<number | null>((t, i) => { const c = cabem(i); return t === null || c === null ? null : t + c; }, 0);
  const faltaMaterial = !!qtdOpNum && soCorte && comportam !== null && comportam < qtdOpNum;
  const quadroTotal = itens.length > 0 && qtdOpNum && (itens.length > 1 || (soCorte && totalPecas !== qtdOpNum)) ? (
    <div className={totalPecas > qtdOpNum || passouDoLote ? "validacao erro" : totalPecas < qtdOpNum ? "validacao alerta" : "frase-resultado"} role="status">
      <span>
        <strong>Total: {totalPecas} de {qtdOpNum} peças</strong>
        {totalPecas > qtdOpNum ? `: passou ${totalPecas - qtdOpNum} da OP; diminua as peças de um lote.`
          : passouDoLote ? ": tem lote com mais peças do que o material dele comporta."
          : totalPecas === qtdOpNum ? "."
          : faltaMaterial ? `. O material marcado só dá para ${nPecas(comportam ?? 0)}: escolha outro lote para ${asQueFaltam(qtdOpNum - totalPecas)}.`
          : `: faltam ${nPecas(qtdOpNum - totalPecas)} para a OP.`}
        {passo === 3 && !itu && totalPecas < qtdOpNum && soCorte && (
          <> <button type="button" className="link" onClick={() => setPasso(2)}>Escolher outro lote</button></>
        )}
      </span>
    </div>
  ) : null;

  const mudarItem = (id: number, p: Partial<ItemCorte>) => setItens(itens.map((i) => (i.lote.id === id ? { ...i, ...p } : i)));

  /* ---------- passos 3/4: validar e gravar ---------- */
  /** Corpo do POST /solicitacoes(/validar); null sem OP ou com lote sem peças ("Revisar" fica cinza nesse caso). */
  function corpo(enviar: boolean, confirmacoes: Confirmacoes): Corpo<"SolicitacaoCorpo"> | null {
    if (!op) return null;
    const itens: Corpo<"ItemSolicitacao">[] = [];
    for (const i of itensRj) {
      const quantidade = num(i.quantidade);
      if (quantidade === undefined) return null; // a API exige as peças (inteiro, não null)
      const b = i.bruto;
      const temBruto = Object.values(b).some((v) => v.trim() !== "");
      itens.push({
        lote_id: i.lote.id, modo: i.modo, quantidade,
        sobremetal_comprimento_mm: num(i.sobremetal_c) ?? null, sobremetal_largura_mm: num(i.sobremetal_l) ?? null,
        bruto: temBruto ? { espessura: num(b.espessura) ?? null, largura: num(b.largura) ?? null, diametro: num(b.diametro) ?? null, comprimento: num(b.comprimento) ?? null } : null,
        comprimento_barra_mm: i.modo === "TRAZER_INTEIRA" ? num(i.comprimento_barra) ?? null : null,
        instrucao: i.instrucao.trim() || null, instrucao_processo: juntarProcessos(i) || null,
      });
    }
    return {
      op: op.numero, liga,
      medida: { formato: medida.formato, ...med },
      itens,
      prazo: prazo || null, observacao: observacao.trim() || null,
      op_manual: megaFora ? { item_codigo: num(opManual.item_codigo) ?? null, item_descricao: opManual.item_descricao.trim(), cliente: opManual.cliente.trim() || null } : null,
      consumo_misto: misto, enviar, confirmacoes,
    };
  }

  async function revisar() {
    const b = corpo(true, {});
    if (!b) return;
    setErro("");
    setOcupado(true);
    try {
      const v = await api.post<Validacao<ResultadoSolic>>("/solicitacoes/validar", b);
      setValidacao(v);
      setPasso(4);
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Não foi possível validar a solicitação.");
    } finally {
      setOcupado(false);
    }
  }

  async function gravar(enviar: boolean) {
    const b = corpo(enviar, validacao ? confirmacoesValidas(validacao.ocorrencias, conf) : {});
    if (!b) return;
    setErro("");
    setOcupado(true);
    try {
      const r = await api.post<Gravado>("/solicitacoes", b);
      setGravado({ enviada: enviar, r });
    } catch (err) {
      const v = validacaoDoErro<ResultadoSolic>(err);
      if (v) setValidacao({ ...v, resultado: v.resultado ?? validacao?.resultado ?? null });
      else setErro(err instanceof Error ? err.message : "Não foi possível gravar.");
    } finally {
      setOcupado(false);
    }
  }

  function recomecar() {
    setPasso(1); setOp(null); setOpNum(""); setMegaFora(false); setLotes(null); setGrupos(null); setItens([]); setValidacao(null);
    setConf({}); setGravado(null); setErro(""); setObservacao(""); setPrazo("");
  }

  const bloqueioPesoReal = validacao?.ocorrencias.find((o) => o.codigo.startsWith("PESO_REAL_PENDENTE")) ?? null;
  const bloqueadoPesoReal = (pesoReal?.vencidas ?? 0) > 0 || !!bloqueioPesoReal;
  const liberaEnviar = !!validacao && podeGravar(validacao.ocorrencias, conf) && !bloqueadoPesoReal;
  const temErro = !!validacao?.ocorrencias.some((o) => o.nivel === "ERRO");

  /* botões de navegação de cada passo: aparecem no rodapé e repetidos no topo, logo abaixo dos passos (Eduardo, 2026-11-17) */
  const botoesPasso = (() => {
    if (passo === 1) return (
      <button className="primario" disabled={!passo1Ok || ocupado} onClick={() => void irParaLotes()}>
        {ocupado ? "Buscando lotes…" : "Continuar: escolher lote"}
      </button>
    );
    if (passo === 2 && lotes) return (
      <>
        <button className="primario" disabled={!itens.length} onClick={irParaCorte}>Continuar: dados do corte</button>
        <button className="secundario" onClick={() => setPasso(1)}>Voltar</button>
      </>
    );
    if (passo === 3 && !itu) return (
      <>
        <button className="primario" disabled={ocupado || passouDoLote || itensRj.some((i) => !num(i.quantidade))} onClick={() => void revisar()}>
          {ocupado ? "Calculando…" : "Continuar: revisar"}
        </button>
        <button className="secundario" onClick={() => setPasso(2)}>Voltar</button>
      </>
    );
    if (passo === 4 && validacao) return (
      <>
        <button className="secundario" onClick={() => setPasso(3)} disabled={ocupado}>Voltar</button>
        <button className="secundario" onClick={() => void gravar(false)} disabled={ocupado}>Salvar rascunho</button>
        <button className="primario" onClick={() => void gravar(true)} disabled={ocupado || !liberaEnviar}>
          {ocupado ? "Enviando…" : "Enviar ao RJ"}
        </button>
      </>
    );
    return null;
  })();

  /* ---------- tela de sucesso ---------- */
  if (gravado) {
    return (
      <>
        <header className="cabecalho"><h1>Pedir corte de material</h1></header>
        <div className="ficha">
          <p className="validacao ok" role="status">
            {gravado.enviada ? "Enviada ao RJ. O peso previsto ficou reservado no lote e o Marcelo foi avisado." : "Rascunho salvo. Nada foi reservado ainda."}
          </p>
          <ul>
            {gravado.r.solicitacoes.map((s) => (
              <li key={s.id}><Link to={`/solicitacoes/${s.id}`}><strong>{s.numero}</strong></Link>{s.lote ? `, lote ${s.lote.codigo}` : ""}</li>
            ))}
          </ul>
          {!(misto && itemItu && gravado.enviada) && <div className="botoes"><button className="primario" onClick={recomecar}>Pedir outro corte</button></div>}
        </div>
        {misto && itemItu && gravado.enviada && (
          <>
            <h2 style={{ marginTop: "var(--esp-5)" }}>Agora o corte da parte de Itu</h2>
            <CartaoLote lote={itemItu.lote} />
            <LancamentoCorteItu op={op} megaFora={megaFora} lote={itemItu.lote} previsto={previstoItu} misto pecasInicial={itemItu.quantidade}
              pecaPendente={pecaPendenteItu} aoRecomecar={recomecar} textoRecomecar="Pedir outro corte" />
          </>
        )}
        {misto && itemItu && !gravado.enviada && (
          <p className="validacao alerta">OP com consumo misto: a parte de Itu ({itemItu.lote.codigo}) é lançada depois de enviar a parte do RJ.</p>
        )}
      </>
    );
  }

  return (
    <>
      <header className="cabecalho">
        <h1>Pedir corte de material</h1>
        <p>Digite a OP e escolha o lote. Lote do RJ vira pedido de corte ao RJ; lote que já está em Itu (Estoque Mega ou RJ em Itu) tem o corte lançado aqui mesmo.</p>
      </header>

      <ol className="passos" aria-label="Passos">
        {PASSOS.map((p, i) => (
          <li key={p} aria-current={passo === i + 1 ? "step" : undefined} className={passo > i + 1 ? "feito" : ""}>
            <span className="n" aria-hidden="true">{passo > i + 1 ? "✓" : i + 1}</span>{p}
          </li>
        ))}
      </ol>
      {botoesPasso && <div className="botoes botoes-topo" aria-label="Navegação dos passos">{botoesPasso}</div>}

      {pesoReal && <FaixaPesoReal r={pesoReal} bloqueioApi={bloqueioPesoReal?.mensagem ?? null} />}
      {erro && <p className="erro" role="alert">{erro}</p>}

      {/* ============ PASSO 1 ============ */}
      {passo === 1 && (
        <div className="bloco-passo">
          <form className="painel-form linha-form" onSubmit={buscarOp}>
            <label>
              Nº da OP
              <input inputMode="numeric" autoFocus value={opNum} onChange={(e) => setOpNum(e.target.value)} placeholder="100592" required />
            </label>
            <button className="secundario" disabled={ocupado}>{ocupado ? "Buscando…" : "Buscar OP"}</button>
          </form>

          {op && <FichaOp op={op} megaFora={megaFora} bloqueada={opBloqueada} />}

          {op && megaFora && (
            <div className="painel-form">
              <h2>Dados da OP (digitados)</h2>
              <p className="dica">O Mega não respondeu. Os dados ficam marcados como "não confirmados no Mega" e são conferidos depois.</p>
              <div className="grade-form">
                <label>Código do item<input inputMode="numeric" value={opManual.item_codigo} onChange={(e) => setOpManual({ ...opManual, item_codigo: e.target.value })} required /></label>
                <label>Descrição do item<input value={opManual.item_descricao} onChange={(e) => setOpManual({ ...opManual, item_descricao: e.target.value })} required /></label>
                <label>Cliente<input value={opManual.cliente} onChange={(e) => setOpManual({ ...opManual, cliente: e.target.value })} /></label>
              </div>
            </div>
          )}

          {op && !opBloqueada && (
            <div className="painel-form">
              <h2>Peça acabada</h2>
              <div className="grade-form">
                <label>
                  Liga
                  <select value={liga} onChange={(e) => setLiga(e.target.value)} required>
                    <option value="">Escolha a liga</option>
                    {ligas.map((l) => <option key={l.codigo} value={l.codigo}>{l.codigo}</option>)}
                  </select>
                </label>
              </div>
              <fieldset className="formatos">
                <legend>Formato {medidaSugerida && <span className="sugerido">sugerido pela descrição do item</span>}</legend>
                {(["RETANGULAR", "REDONDO"] as Formato[]).map((f) => (
                  <label key={f} className={medida.formato === f ? "opcao marcada" : "opcao"}>
                    <input type="radio" name="formato" checked={medida.formato === f} onChange={() => setMedida({ ...medida, formato: f })} />
                    {f === "RETANGULAR" ? "Retangular (E × L × C)" : "Redondo (Ø × C)"}
                  </label>
                ))}
              </fieldset>
              <div className="grade-medidas">
                {medida.formato === "RETANGULAR" ? (
                  <>
                    <label>Espessura (mm)<input inputMode="decimal" value={medida.espessura} onChange={(e) => setMedida({ ...medida, espessura: e.target.value })} /></label>
                    <label>Largura (mm)<input inputMode="decimal" value={medida.largura} onChange={(e) => setMedida({ ...medida, largura: e.target.value })} /></label>
                  </>
                ) : (
                  <label>Diâmetro (mm)<input inputMode="decimal" value={medida.diametro} onChange={(e) => setMedida({ ...medida, diametro: e.target.value })} /></label>
                )}
                <label>Comprimento (mm)<input inputMode="decimal" value={medida.comprimento} onChange={(e) => setMedida({ ...medida, comprimento: e.target.value })} /></label>
              </div>
            </div>
          )}

          <div className="botoes">{botoesPasso}</div>
        </div>
      )}

      {/* ============ PASSO 2 ============ */}
      {passo === 2 && lotes && (
        <div className="bloco-passo">
          {grupos ? (
            <>
              <p className="dica">
                Material de {liga} (e da variação MOD) que comporta {medida.formato === "RETANGULAR" ? `${medida.espessura} × ${medida.largura}` : `Ø ${medida.diametro}`} × {medida.comprimento} mm,
                agrupado por liga × bitola exatas, com Itu e RJ lado a lado. Marque um ou mais lotes e diga quantos kg de cada.
                Lotes do RJ formam o pedido ao RJ; o lote de Itu (um por vez) tem o corte lançado no passo seguinte.
              </p>
              {grupos.map((g) => (
                <QuadroGrupo key={g.chave ?? `${g.liga}-${g.formato}-${g.bitola}-${g.multiplo ?? ""}`} g={g}
                  itens={itens} limites={limites} qtdOp={qtdOpNum}
                  cabemNoLote={(gl) => cabem(itens.find((i) => i.lote.id === gl.id) ?? novoItem(loteDoGrupo(gl, g)))} aoMarcar={(gl) => alternarLote(loteDoGrupo(gl, g))}
                  aoMudarKg={(id, v) => mudarItem(id, { kg_uso: v })} aoMudarPecas={mudarPecas} />
              ))}
              {quadroTotal}
              {itens.length > 0 && necessario !== null && (
                <p className={kgEscolhido + 0.05 < necessario ? "validacao alerta" : "frase-resultado"} role="status">
                  Necessário {kg(necessario)} kg × escolhido {kg(kgEscolhido)} kg
                  {misto && ` (Itu ${kg(kgItu)} kg + RJ ${kg(kgEscolhido - kgItu)} kg)`}
                  {kgEscolhido + 0.05 < necessario ? `: faltam ${kg(necessario - kgEscolhido)} kg para a OP (vira solicitação parcial).` : "."}
                </p>
              )}
            </>
          ) : (
          <>
          <p className="dica">
            Lotes de {liga} (com a variação MOD e as ligas equivalentes) que comportam {medida.formato === "RETANGULAR" ? `${medida.espessura} × ${medida.largura}` : `Ø ${medida.diametro}`} × {medida.comprimento} mm,
            do menor sobremetal para o maior. Para usar mais de um lote do RJ na mesma OP, marque os dois. Lote em Itu vai sozinho.
          </p>
          {!lotes.length ? (
            <div className="estado-vazio">
              <strong>Nenhum lote compatível com saldo disponível</strong>
              Confira a liga e a medida, ou consulte o estoque.
            </div>
          ) : (
            <ul className="escolhas">
              {lotes.map((l) => {
                const marcado = itens.some((i) => i.lote.id === l.id);
                return (
                  <li key={l.id}>
                    <label className={marcado ? "escolha-lote marcada" : "escolha-lote"}>
                      <input type="checkbox" checked={marcado} onChange={() => alternarLote(l)} />
                      <span>
                        <span className="titulo">
                          {l.liga} {l.bitola} · {l.conteiner ?? "sem contêiner"}
                          <span className={`estoque-tag ${l.estoque}`}>{ESTOQUE_NOME[l.estoque] ?? l.estoque}</span>
                          {l.liga_equivalente && <span className="etiqueta atencao">liga equivalente</span>}
                          {l.variacao_mod && <span className="etiqueta info">variação de {liga}</span>}
                          {l.indicadores?.destinacao && <span className="etiqueta atencao">reserva/restrição</span>}
                          {l.substituido_por_id && <span className="etiqueta info">item substituído</span>}
                          {l.tipo !== "ORIGINAL" && <span className="etiqueta">{l.tipo}</span>}
                        </span>
                        <span className="linha2">
                          {l.codigo} · sobremetal {pct(l.sobremetal_pct)} · previsto {l.peso_previsto_kg !== null ? `${kg(l.peso_previsto_kg)} kg` : "—"}
                        </span>
                      </span>
                      <span className="kg"><strong className="numero">{kg(l.disponivel_kg)} kg</strong><span className="desc">disponível</span></span>
                    </label>
                  </li>
                );
              })}
            </ul>
          )}
          </>
          )}
          <div className="botoes">{botoesPasso}</div>
        </div>
      )}

      {/* ============ PASSO 3 ============ */}
      {passo === 3 && (
        <div className="bloco-passo">
          {op && <ResumoOp op={op} itemManual={opManual} liga={liga} medida={med} />}
          {itu ? (
            <>
              <section className="painel-form" aria-label="Lote em Itu">
                <h2>Corte em Itu</h2>
                <p className="dica">O lote já está em Itu: não se cria pedido ao RJ nem reserva. Lance o corte com o peso da balança.</p>
                <CartaoLote lote={itemItu!.lote} />
              </section>
              <LancamentoCorteItu op={op} megaFora={megaFora} lote={itemItu!.lote} previsto={previstoItu} pecasInicial={itemItu!.quantidade}
                pecaPendente={pecaPendenteItu} voltar={() => setPasso(2)} botoesNoTopo aoRecomecar={recomecar} textoRecomecar="Pedir outro corte" />
            </>
          ) : (
            <>
              {misto && itemItu && (
                <section className="painel-form" aria-label="Parte de Itu">
                  <h2>Parte de Itu · {itemItu.lote.liga} {itemItu.lote.bitola} <span className="desc">({itemItu.lote.codigo}, {ESTOQUE_NOME[itemItu.lote.estoque] ?? itemItu.lote.estoque})</span></h2>
                  <p className="dica">OP com consumo misto. Esta parte não entra no pedido ao RJ: depois de enviar a parte do RJ, o corte desta parte é lançado aqui mesmo.</p>
                  <div className="grade-form">
                    <label>
                      <span className="rotulo">Peças desta parte <span className="sugerido">sugerido</span></span>
                      <input inputMode="numeric" value={itemItu.quantidade} onChange={(e) => mudarPecas(itemItu.lote.id, e.target.value)} />
                    </label>
                    <div><span className="rotulo">Previsto desta parte</span><p className="numero">{previstoItu ? `${kg(previstoItu)} kg` : "—"}</p></div>
                  </div>
                </section>
              )}
              {itensRj.map((i) => (
                <ItemCorteForm key={i.lote.id} item={i} formato={medida.formato} acabada={med} bruta={brutoDaPeca(i, med, medida.formato)}
                  limite={limites.get(i.lote.id) ?? null} aoMudar={(p) => mudarItem(i.lote.id, p)} aoMudarPecas={(v) => mudarPecas(i.lote.id, v)} />
              ))}
              {quadroTotal}
              <div className="painel-form">
                <div className="grade-form">
                  <label>
                    <span className="rotulo">Prazo {op?.data_recebimento && prazo === op.data_recebimento && <span className="sugerido">entrega da OP</span>}</span>
                    <input type="date" value={prazo} onChange={(e) => setPrazo(e.target.value)} />
                  </label>
                  <label>
                    Observação
                    <input value={observacao} onChange={(e) => setObservacao(e.target.value)} />
                  </label>
                </div>
              </div>
              <div className="botoes">{botoesPasso}</div>
            </>
          )}
        </div>
      )}

      {/* ============ PASSO 4 ============ */}
      {passo === 4 && validacao && (
        <div className="bloco-passo">
          {op && <ResumoOp op={op} itemManual={opManual} liga={liga} medida={med} />}
          {validacao.resultado?.frase && <p className="frase-resultado resultado-frase">{validacao.resultado.frase}</p>}
          {!!validacao.resultado?.efeitos?.length && <TabelaEfeitos efeitos={validacao.resultado.efeitos} acabada={med} />}
          {misto && itemItu && (
            <p className="validacao alerta">
              OP com consumo misto: esta solicitação é a parte do RJ. A parte de Itu ({itemItu.lote.codigo}, {itemItu.quantidade} peça(s){previstoItu ? `, ${kg(previstoItu)} kg` : ""}) é lançada nesta mesma tela depois de enviar.
            </p>
          )}
          <PainelValidacao ocorrencias={validacao.ocorrencias} confirmacoes={conf} aoMudar={setConf} semOcorrencias="Tudo certo. Pode enviar ao RJ." />
          <div className="rodape-acao">
            {temErro && !bloqueioPesoReal && <span className="resultado-frase">Corrija os itens em vermelho para enviar.</span>}
            {bloqueadoPesoReal && <span className="resultado-frase">Envio ao RJ bloqueado pelo peso real pendente. O rascunho pode ser salvo.</span>}
            {botoesPasso}
          </div>
        </div>
      )}
    </>
  );
}

/* ------------------------------------------------------------------ partes */

/** Faixa do topo: vermelha com o bloqueio PESO_REAL_PENDENTE, cinza antes do prazo (spec v3.11 T07, [proposta, P33]). */
function FaixaPesoReal({ r, bloqueioApi }: { r: ResumoPesoReal; bloqueioApi: string | null }) {
  const antiga = r.maisAntiga;
  if (r.vencidas > 0 || bloqueioApi) {
    const ex = antiga ? ` (ex.: ${textoPeca(antiga)})` : "";
    const texto = r.vencidas > 0
      ? `Há ${r.vencidas} peça(s) inteira(s) do RJ sem peso real há mais de ${r.limite} dias${ex}. Informe o peso real para voltar a enviar solicitações.`
      : bloqueioApi!;
    return (
      <div className="faixa-bloqueio" role="alert">
        <p className="validacao erro"><span><strong>Enviar ao RJ bloqueado.</strong> {texto} Salvar rascunho e Cortar em Itu continuam liberados.</span></p>
        <Link className="secundario" to={linkPeca(antiga)}>Informar peso real</Link>
      </div>
    );
  }
  if (!r.pecas.length) return null;
  const em = antiga ? bloqueiaEm(antiga, r.limite) : null;
  return (
    <p className="validacao alerta">
      <span>{r.pecas.length} peça(s) inteira(s) do RJ aguardando peso real{em ? `; a partir de ${em}, novas solicitações ficam bloqueadas` : ""}. <Link to={linkPeca(antiga)}>Informar peso real</Link></span>
    </p>
  );
}

function FichaOp({ op, megaFora, bloqueada }: { op: OpMega; megaFora: boolean; bloqueada: boolean }) {
  if (megaFora) {
    return <p className="validacao alerta">OP {op.numero}: o Mega não respondeu agora. Você pode digitar os dados da OP abaixo e seguir.</p>;
  }
  const naoAberta = !bloqueada && op.situacao !== null && op.situacao !== "AB";
  const sit = op.situacao_descricao ?? op.situacao ?? "—";
  return (
    <section className="ficha" aria-label={`OP ${op.numero}`}>
      <h2>OP {op.numero}</h2>
      {bloqueada && <p className="validacao erro">OP {sit.toLowerCase()} no Mega. Não é possível pedir corte para ela.</p>}
      {naoAberta && <p className="validacao alerta">OP ainda não aberta no Mega ({sit}). Dá para seguir; confira antes de enviar.</p>}
      <dl className="dados">
        <div className="largo"><dt>Item</dt><dd>{op.item_codigo ?? "—"} · {op.item_descricao ?? "—"}</dd></div>
        <div><dt>Cliente</dt><dd>{op.cliente ?? "—"}</dd></div>
        <div><dt>Pedido</dt><dd>{op.pedido ?? "—"}</dd></div>
        <div><dt>Tipo</dt><dd>{op.tipo ?? "—"}</dd></div>
        <div>
          <dt>Situação</dt>
          <dd><span className={`etiqueta ${bloqueada ? "ruim" : naoAberta ? "atencao" : "ok"}`}>{sit}</span></dd>
        </div>
        <div><dt>Quantidade</dt><dd>{op.quantidade ?? "—"}</dd></div>
        <div><dt>Entrega</dt><dd>{data(op.data_recebimento)}</dd></div>
      </dl>
      <details className="avancado">
        <summary>Estrutura da OP no Mega (só informativo)</summary>
        {op.estrutura === null ? (
          <p className="dica">Não foi possível ler a estrutura no Mega agora.</p>
        ) : !op.estrutura.length ? (
          <p className="dica">A OP não tem componentes na estrutura.</p>
        ) : (
          <div className="tabela-rolagem">
            <table className="tabela">
              <thead><tr><th>Tipo</th><th>Código</th><th>Descrição</th><th className="num">Necessária</th><th className="num">Requisitada</th><th>UM</th></tr></thead>
              <tbody>
                {op.estrutura.map((c) => (
                  <tr key={`${c.tipo}-${c.codigo}`}>
                    <td><span className={`etiqueta ${c.tipo === "SA" ? "info" : ""}`}>{c.tipo}</span></td>
                    <td>{c.codigo}</td>
                    <td>{c.descricao}</td>
                    <td className="num">{c.qtd_necessaria?.toLocaleString("pt-BR") ?? "—"}</td>
                    <td className="num">{c.qtd_requisitada?.toLocaleString("pt-BR") ?? "—"}</td>
                    <td>{c.um ?? ""}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="dica">A MP prevista na estrutura geralmente não é a que será usada. O SA aparece aqui quando a OP é de material RJ.</p>
          </div>
        )}
      </details>
    </section>
  );
}

/** Peças que o lote comporta × peças pedidas dele. */
interface Limite { cabem: number; porPeca: number; passou: boolean; bloqueia: boolean; itu: boolean }

/** OP e medida acabada no topo dos passos Corte e Revisão, para conferir o lote e o sobremetal (Eduardo, 2026-12-22). */
function ResumoOp({ op, itemManual, liga, medida }: {
  op: OpMega; itemManual: { item_codigo: string; item_descricao: string; cliente: string }; liga: string; medida: Medida;
}) {
  return (
    <section className="ficha" aria-label={`Conferência da OP ${op.numero}`}>
      <h2>OP {op.numero}</h2>
      <dl className="dados">
        <div className="largo"><dt>Item</dt><dd>{op.item_codigo ?? (itemManual.item_codigo || "—")} · {op.item_descricao ?? (itemManual.item_descricao || "—")}</dd></div>
        <div><dt>Medida acabada (mm)</dt><dd>{textoMedida(medida)}</dd></div>
        <div><dt>Liga</dt><dd>{liga}</dd></div>
        <div><dt>Quantidade da OP</dt><dd>{op.quantidade ?? "—"}</dd></div>
        <div><dt>Cliente</dt><dd>{op.cliente ?? (itemManual.cliente || "—")}</dd></div>
      </dl>
    </section>
  );
}

function AvisoLimite({ limite, disponivel }: { limite: Limite; disponivel: number }) {
  if (!limite.passou) return <small className="dica">Este lote comporta até {nPecas(limite.cabem)} ({kg(disponivel)} kg ÷ {kg(limite.porPeca)} kg por peça).</small>;
  return (
    <small className="erro-campo" role="alert">
      {limite.cabem ? `Este lote só comporta ${nPecas(limite.cabem)}` : "Este lote não comporta nenhuma peça"} ({kg(disponivel)} kg ÷ {kg(limite.porPeca)} kg por peça).
      {limite.bloqueia ? " Diminua as peças e escolha outro lote para o restante." : limite.itu ? " Confira o peso antes de cortar." : " Acima disso, usa material reservado."}
    </small>
  );
}

function ItemCorteForm({ item, formato, acabada, bruta, limite, aoMudar, aoMudarPecas }: {
  item: ItemCorte; formato: Formato; acabada: Medida; bruta: Medida; limite: Limite | null;
  aoMudar: (p: Partial<ItemCorte>) => void; aoMudarPecas: (v: string) => void;
}) {
  const l = item.lote;
  const b = item.bruto;
  return (
    <section className="painel-form" aria-label={`Corte do lote ${l.codigo}`}>
      <h2>{l.liga} {l.bitola} · {l.conteiner ?? "sem contêiner"} <span className="desc">({l.codigo})</span></h2>
      <p className="medidas-corte">Peça acabada <strong>{textoMedida(acabada)}</strong> → corte <strong>{textoMedida(bruta)}</strong> mm</p>
      <fieldset className="formatos">
        <legend>Modo</legend>
        {(["CORTAR_RJ", "TRAZER_INTEIRA"] as Modo[]).map((m) => (
          <label key={m} className={item.modo === m ? "opcao marcada" : "opcao"}>
            <input type="radio" name={`modo-${l.id}`} checked={item.modo === m} onChange={() => aoMudar({ modo: m })} />
            {m === "CORTAR_RJ" ? "Cortar no RJ" : "Trazer peça inteira"}
          </label>
        ))}
      </fieldset>
      <div className="grade-form">
        <label>
          Quantidade de peças
          <input inputMode="numeric" value={item.quantidade} onChange={(e) => aoMudarPecas(e.target.value)} required aria-invalid={limite?.bloqueia || undefined} />
          {limite && <AvisoLimite limite={limite} disponivel={l.disponivel_kg} />}
        </label>
        <label>
          <span className="rotulo">Sobremetal no comprimento (mm) <span className="sugerido">sugerido</span></span>
          <input inputMode="decimal" value={item.sobremetal_c} onChange={(e) => aoMudar({ sobremetal_c: e.target.value })} />
          <small className="dica">Acabado {mm(acabada.comprimento)} mm; o RJ corta com {mm(bruta.comprimento)} mm.</small>
        </label>
        {formato === "RETANGULAR" && (
          <label>
            Sobremetal na largura (mm)
            <input inputMode="decimal" value={item.sobremetal_l} onChange={(e) => aoMudar({ sobremetal_l: e.target.value })} placeholder="automático" />
            <small className="dica">Em branco: 0 se a peça usa a largura inteira da barra, senão 5.</small>
          </label>
        )}
        {item.modo === "TRAZER_INTEIRA" && (
          <label>
            Comprimento da barra (mm), opcional
            <input inputMode="decimal" value={item.comprimento_barra} onChange={(e) => aoMudar({ comprimento_barra: e.target.value })} />
          </label>
        )}
      </div>
      <div>
        <p className="dica" style={{ marginBottom: 6 }}>Instrução de processo (pode marcar várias)</p>
        <div className="chips">
          {PROCESSOS.map((p) => (
            <button key={p} type="button" className="chip" aria-pressed={item.processos.includes(p)}
              onClick={() => aoMudar({ processos: item.processos.includes(p) ? item.processos.filter((x) => x !== p) : PROCESSOS.filter((x) => x === p || item.processos.includes(x)) })}>{p}</button>
          ))}
        </div>
      </div>
      <details className="avancado">
        <summary>Ajustar dimensões brutas ou instrução para o RJ</summary>
        <p className="dica">Em branco, o sistema calcula: bitola + sobremetal. A revisão mostra o resultado.</p>
        <div className="grade-medidas">
          {formato === "RETANGULAR" ? (
            <>
              <label>Espessura bruta<input inputMode="decimal" value={b.espessura} onChange={(e) => aoMudar({ bruto: { ...b, espessura: e.target.value } })} /></label>
              <label>Largura bruta<input inputMode="decimal" value={b.largura} onChange={(e) => aoMudar({ bruto: { ...b, largura: e.target.value } })} /></label>
            </>
          ) : (
            <label>Diâmetro bruto<input inputMode="decimal" value={b.diametro} onChange={(e) => aoMudar({ bruto: { ...b, diametro: e.target.value } })} /></label>
          )}
          <label>Comprimento de corte<input inputMode="decimal" value={b.comprimento} onChange={(e) => aoMudar({ bruto: { ...b, comprimento: e.target.value } })} /></label>
        </div>
        <label>
          Instrução para o RJ
          <input value={item.instrucao} onChange={(e) => aoMudar({ instrucao: e.target.value })} placeholder="automática, ex.: 12 PEÇAS COM 255MM COMPRIMENTO" />
        </label>
        <label>
          Outra instrução de processo
          <input value={item.processo_livre} onChange={(e) => aoMudar({ processo_livre: e.target.value })} />
        </label>
      </details>
    </section>
  );
}

function TabelaEfeitos({ efeitos, acabada }: { efeitos: Efeito[]; acabada: Medida }) {
  const extra = (e: Efeito) => (e.bruto.comprimento && acabada.comprimento
    ? `${mm(Math.round((e.bruto.comprimento - acabada.comprimento) * 100) / 100)} mm no comprimento` : null);
  const total = useMemo(() => efeitos.reduce((s, e) => s + (e.peso_previsto_kg ?? 0), 0), [efeitos]);
  return (
    <div className="tabela-rolagem">
      <table className="tabela">
        <thead>
          <tr><th>Lote</th><th>Modo</th><th className="num">Peças</th><th>Medidas (mm)</th><th className="num">Peso previsto</th><th className="num">Sobremetal</th><th>Instrução para o RJ</th></tr>
        </thead>
        <tbody>
          {efeitos.map((e) => (
            <tr key={e.lote_id}>
              <td><strong>{e.material}</strong><br /><span className="desc">{e.lote} · {e.conteiner ?? "—"}</span></td>
              <td>{e.modo === "CORTAR_RJ" ? "Cortar no RJ" : "Peça inteira"}</td>
              <td className="num">{e.quantidade}</td>
              <td>{textoMedida(e.bruto)}<br /><span className="desc">acabada {textoMedida(acabada)}</span></td>
              <td className="num"><strong>{e.peso_previsto_kg !== null ? `${kg(e.peso_previsto_kg)} kg` : "—"}</strong></td>
              <td className="num">{pct(e.sobremetal_pct)}{extra(e) && <><br /><span className="desc">{extra(e)}</span></>}</td>
              <td>{e.instrucao}</td>
            </tr>
          ))}
        </tbody>
        {efeitos.length > 1 && (
          <tfoot><tr><td colSpan={4}><strong>Total reservado</strong></td><td className="num"><strong>{kg(total)} kg</strong></td><td colSpan={2} /></tr></tfoot>
        )}
      </table>
    </div>
  );
}

/** Um grupo da sugestão (liga × bitola × comprimento × múltiplo): Itu (Estoque Mega + RJ em Itu) e RJ no Rio lado a lado. */
function QuadroGrupo({ g, itens, limites, qtdOp, cabemNoLote, aoMarcar, aoMudarKg, aoMudarPecas }: {
  g: Grupo; itens: ItemCorte[]; limites: Map<number, Limite | null>; qtdOp: number | null; cabemNoLote: (l: LoteGrupo) => number | null; aoMarcar: (l: LoteGrupo) => void; aoMudarKg: (id: number, v: string) => void; aoMudarPecas: (id: number, v: string) => void;
}) {
  const ituLotes = g.estoques.ITU?.lotes ?? [];
  const rioLotes = g.estoques.RJ_NO_RIO?.lotes ?? [];
  const kgMega = ituLotes.filter((l) => l.estoque === "ESTOQUE_MEGA").reduce((t, l) => t + l.disponivel_kg, 0);
  const kgRjItu = ituLotes.filter((l) => l.estoque !== "ESTOQUE_MEGA").reduce((t, l) => t + l.disponivel_kg, 0);
  const nec = g.peso_necessario_kg ?? g.peso_previsto_kg ?? null;
  const frase = g.frase ?? (nec !== null
    ? `Necessário ${kg(nec)} kg × disponível ${kg(g.total_disponivel_kg)} kg: ${nec > g.total_disponivel_kg ? `falta ${kg(nec - g.total_disponivel_kg)} kg` : `sobra ${kg(g.total_disponivel_kg - nec)} kg`}`
    : `Disponível ${kg(g.total_disponivel_kg)} kg`);
  const falta = (g.falta_kg ?? (nec !== null ? nec - g.total_disponivel_kg : 0)) > 0;

  const linha = (l: LoteGrupo) => {
    const item = itens.find((i) => i.lote.id === l.id);
    const cabe = cabemNoLote(l);
    const limite = limites.get(l.id) ?? null;
    return (
      <li key={l.id}>
        <label className={item ? "escolha-lote marcada" : "escolha-lote"}>
          <input type="checkbox" checked={!!item} onChange={() => aoMarcar(l)} />
          <span>
            <span className="titulo">
              {l.conteiner ?? (l.indicadores?.origem_nao_identificada ? "origem não identificada" : "sem contêiner")}
              <span className={`estoque-tag ${l.estoque}`}>{ESTOQUE_NOME[l.estoque] ?? l.estoque}</span>
              {l.liga_equivalente && <span className="etiqueta atencao">liga {l.liga}</span>}
              {!l.liga_equivalente && l.liga && l.liga !== g.liga && <span className="etiqueta">liga {l.liga}</span>}
              {l.indicadores?.destinacao && <span className="etiqueta atencao">reserva/restrição</span>}
              {l.tipo !== "ORIGINAL" && <span className="etiqueta">{l.tipo}</span>}
            </span>
            <span className="linha2">{l.codigo}{l.estoque === "ESTOQUE_MEGA" && l.codigo_mega ? ` · código Mega ${l.codigo_mega}` : ""}</span>
          </span>
          <span className="kg"><strong className="numero">{kg(l.disponivel_kg)} kg</strong><span className="desc">disponível</span>
            {cabe !== null && qtdOp !== null && cabe < qtdOp && <span className="desc cabe-parte">dá para {cabe} de {qtdOp} peças</span>}</span>
        </label>
        {item && (
          <div className="kg-uso-linha">
            <label className="kg-uso">
              Peças deste lote
              <input inputMode="numeric" className="campo-curto" value={item.quantidade} onChange={(e) => aoMudarPecas(l.id, e.target.value)} />
            </label>
            <label className="kg-uso">
              kg a usar deste lote
              <input inputMode="decimal" className="campo-curto" value={item.kg_uso} onChange={(e) => aoMudarKg(l.id, e.target.value)} />
            </label>
            {limite?.passou && <AvisoLimite limite={limite} disponivel={l.disponivel_kg} />}
          </div>
        )}
      </li>
    );
  };

  return (
    <section className="ficha grupo-sugestao" aria-label={`Material ${g.chave ?? `${g.liga} ${g.bitola}`}`}>
      <div className="linha-titulo">
        <h2>
          {g.chave ?? `${g.liga} ${g.bitola}`}
          {g.multiplo && <> <span className="etiqueta info">múltiplo {g.multiplo}</span></>}
          {g.liga_equivalente && <> <span className="etiqueta atencao">liga equivalente</span></>}
          {g.variacao_mod && <> <span className="etiqueta info">variação MOD</span></>}
        </h2>
        <span className="desc">
          {g.sobremetal_pct !== null && g.sobremetal_pct !== undefined && `sobremetal ${pct(g.sobremetal_pct)}`}
          {g.peso_previsto_kg ? ` · previsto ${kg(g.peso_previsto_kg)} kg` : ""}
        </span>
      </div>
      <p className={falta ? "validacao alerta" : "frase-resultado"}>{frase}</p>
      <div className="lado-a-lado">
        <div>
          <h3>Itu · {kg(g.estoques.ITU?.disponivel_kg ?? kgMega + kgRjItu)} kg</h3>
          <p className="desc">Estoque Mega {kg(kgMega)} kg · RJ em Itu {kg(kgRjItu)} kg</p>
          {ituLotes.length ? <ul className="escolhas">{ituLotes.map(linha)}</ul> : <p className="desc">Nada em Itu nesta liga × bitola.</p>}
        </div>
        <div>
          <h3>RJ no Rio · {kg(g.estoques.RJ_NO_RIO?.disponivel_kg ?? 0)} kg</h3>
          <p className="desc">Sem código do Mega (o código vem no cadastro de SA).</p>
          {rioLotes.length ? <ul className="escolhas">{rioLotes.map(linha)}</ul> : <p className="desc">Nada no RJ nesta liga × bitola.</p>}
        </div>
      </div>
    </section>
  );
}
