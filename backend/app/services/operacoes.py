"""T06 Entrada por NF (RJ), T17 Reservas e restrições, T18 Ajuste de inventário e estorno, T05 Atribuir origem."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.domain import peso as dpeso
from app.domain.formato import kg_br, pct_br
from app.domain.medidas import comprimento_texto
from app.domain.validacao import Nivel
from app.models import (Conteiner, CopItem, Destinacao, EntradaNf, EntradaNfItem, ItemMP, LiberacaoCorte, Liga, Lote,
                        Movimento, SolicitacaoCorte, Usuario)

from . import anexos, auditoria, estoque, movimentos, sas
from .base import ErroNegocio, NaoEncontrado, Previa, exigir_sem_pendencias, hoje, so_rj_no_rio
from .fluxo import recalcular_solicitacao

# ---------------- T06 ----------------


@dataclass
class ItemNf:
    liga: str
    formato: str
    peso_kg: float
    espessura: float | None = None
    largura: float | None = None
    diametro: float | None = None
    descricao_nf: str | None = None
    pecas: int | None = None
    comprimento: str | None = None
    custo_kg: float | None = None
    # spec v3.15 (contrato §16.4)
    ncm: str | None = None
    peso_bruto_kg: float | None = None
    observacao: str | None = None


@dataclass
class EntradaNfDados:
    numero: str
    data: date                       # data de entrada (chegada no RJ)
    fornecedor: str
    conteiner: str
    itens: list[ItemNf]
    confirmacoes: dict[str, str] = field(default_factory=dict)
    # spec v3.15 (contrato §16.4): cabeçalho enriquecido, opcionais [proposta, P42]
    data_emissao: date | None = None
    serie: str | None = None
    cnpj: str | None = None
    chave_nfe: str | None = None
    packing_list: str | None = None
    di_duimp: str | None = None
    observacao: str | None = None


def nf_duplicada(db: Session, numero: str, fornecedor: str, serie: str | None) -> bool:
    """NF_DUPLICADA (spec v3.15 T06): número + fornecedor (+ série, quando as duas têm série)."""
    series = db.scalars(select(EntradaNf.serie).where(
        EntradaNf.origem == "T06", EntradaNf.numero == numero.strip(),
        func.upper(EntradaNf.fornecedor) == fornecedor.strip().upper()))
    s = (serie or "").strip()
    return any(not (x or "").strip() or not s or (x or "").strip() == s for x in series)


def _comprimento_medio(txt: str | None) -> float | None:
    nums = [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", txt or "")]
    return sum(nums) / len(nums) if nums else None


def _comprimento_chave(txt: str | None) -> str | None:
    """Comprimento da NF normalizado como na chave do material (§1.4 item 7): '2425', '2800-6000'."""
    t = re.sub(r"\s*MM$", "", (txt or "").strip().upper().replace(",", "."))
    if not re.fullmatch(r"\d+(?:\.\d+)?(?:\s*[-~/]\s*\d+(?:\.\d+)?)*", t):
        return None
    return comprimento_texto(f"1X1X{t}", "RETANGULAR")


def _item(db: Session, i: ItemNf, *, criar: bool) -> tuple[ItemMP | None, Liga | None]:
    liga = db.scalar(select(Liga).where(Liga.codigo == i.liga.strip().upper()))
    if liga is None:
        return None, None
    q = select(ItemMP).where(ItemMP.liga_id == liga.id, ItemMP.formato == i.formato, ItemMP.ativo.is_(True))
    q = q.where(ItemMP.diametro == i.diametro) if i.formato == "REDONDO" else q.where(
        ItemMP.espessura == i.espessura, ItemMP.largura == i.largura)
    # spec v3.7 §1.4: lote do RJ não tem código do Mega → só item sem código (o com código é do Estoque Mega)
    med = f"Ø{i.diametro:g}" if i.formato == "REDONDO" else f"{i.espessura:g}X{i.largura:g}"
    # P28(2) (R053(3)): o comprimento informado na NF diferencia o material (D2 Ø90 ≠ D2 Ø90X2425) → item próprio
    # com o comprimento na descrição; sem comprimento, só item sem comprimento. Faixa ("2800-6000") vale como escrita.
    compr = _comprimento_chave(i.comprimento)
    descricao = f"{liga.codigo} {med}" + (f"X{compr}" if compr else "")
    item = next((x for x in db.scalars(q.where(ItemMP.codigo_mega.is_(None)).order_by(ItemMP.id))
                 if estoque.chave_lote(x).comprimento == compr and not estoque.chave_lote(x).multiplo), None)
    if item is None and criar:
        item = ItemMP(descricao=descricao, liga_id=liga.id, formato=i.formato, espessura=i.espessura,
                      largura=i.largura, diametro=i.diametro)
        db.add(item)
        db.flush()
    return item, liga


def validar_entrada(db: Session, e: EntradaNfDados) -> Previa:
    p = Previa()
    r = p.resultado
    if nf_duplicada(db, e.numero, e.fornecedor, e.serie):
        serie = f" série {e.serie.strip()}" if (e.serie or "").strip() else ""
        r.adicionar("NF_DUPLICADA", Nivel.ERRO, f"A NF {e.numero}{serie} de {e.fornecedor} já foi lançada.")
    hj = hoje()
    if e.data_emissao and e.data_emissao > hj:
        r.adicionar("EMISSAO_FUTURA", Nivel.ERRO, "A data de emissão da NF não pode ser futura.")
    if e.data > hj:
        r.adicionar("DATA_FUTURA", Nivel.ERRO, "A data de entrada não pode ser futura.")
    if e.data_emissao and e.data < e.data_emissao:
        r.adicionar("ENTRADA_ANTES_DA_EMISSAO", Nivel.ALERTA,
                    "A data de entrada é anterior à emissão da NF. Confira as datas.")
    chave = anexos.digitos(e.chave_nfe)
    if chave and len(chave) != 44:
        r.adicionar("CHAVE_NFE_INVALIDA", Nivel.ALERTA,
                    f"A chave de acesso da NF-e tem {len(chave)} dígitos; o normal são 44. Confira.")
    if not e.itens:
        r.adicionar("SEM_ITENS", Nivel.ERRO, "Adicione pelo menos um item.")
    total = 0.0
    for n, i in enumerate(e.itens, start=1):
        if not anexos.ncm_valido(i.ncm):
            r.adicionar(f"NCM_INVALIDO#{n}", Nivel.ERRO, f"Item {n}: informe o NCM com 8 dígitos (ex.: 7228.30.00) "
                                                         "ou deixe em branco.")
        # só a liga: _item() formata a bitola e quebraria (500) com a bitola incompleta, avisada logo abaixo
        liga = db.scalar(select(Liga).where(Liga.codigo == i.liga.strip().upper()))
        if liga is None:
            r.adicionar(f"LIGA_DESCONHECIDA#{n}", Nivel.ERRO, f"Item {n}: liga {i.liga} não está no catálogo.")
            continue
        incompleto = (not i.diametro) if i.formato == "REDONDO" else not (i.espessura and i.largura)
        if incompleto:
            r.adicionar(f"BITOLA_INCOMPLETA#{n}", Nivel.ERRO, f"Item {n}: informe a bitola completa.")
            continue
        comp = _comprimento_medio(i.comprimento)
        if comp and i.pecas:
            teo = (dpeso.peso_redondo(i.diametro, comp, float(liga.densidade), i.pecas) if i.formato == "REDONDO"
                   else dpeso.peso_reto(i.espessura, i.largura, comp, float(liga.densidade), i.pecas))
            if teo and abs(i.peso_kg - teo) / teo * 100 > 20:
                r.adicionar(f"PESO_TEORICO_DIFERENTE#{n}", Nivel.ALERTA,
                            f"Item {n}: peso informado {kg_br(i.peso_kg)} difere do teórico {kg_br(teo)} "
                            f"({pct_br((i.peso_kg - teo) / teo * 100, 1)}). Confira a digitação.")
        total += i.peso_kg
    p.frase = f"{len(e.itens)} lote(s) RJ no Rio no contêiner {e.conteiner.strip().upper()}, total {kg_br(total)}."
    return p


def registrar_entrada(db: Session, e: EntradaNfDados, *, usuario: Usuario, ip: str | None) -> EntradaNf:
    exigir_sem_pendencias(validar_entrada(db, e), e.confirmacoes)
    cod = e.conteiner.strip().upper()
    ct = db.scalar(select(Conteiner).where(Conteiner.codigo == cod))
    if ct is None:
        ct = Conteiner(codigo=cod, data_entrada=e.data)
        db.add(ct)
        db.flush()
    cnpj = anexos.digitos(e.cnpj)[:14] or None
    nf = EntradaNf(origem="T06", numero=e.numero.strip(), serie=anexos.texto(e.serie, 5),
                   fornecedor=e.fornecedor.strip(), cnpj=cnpj, data=e.data, data_emissao=e.data_emissao,
                   chave_nfe=anexos.digitos(e.chave_nfe)[:60] or None, packing_list=anexos.texto(e.packing_list, 60),
                   di_duimp=anexos.texto(e.di_duimp, 30), observacao=anexos.texto(e.observacao, 500),
                   conteiner_id=ct.id, usuario_id=usuario.id)
    db.add(nf)
    db.flush()
    for i in e.itens:
        item, _ = _item(db, i, criar=True)
        lote = movimentos.criar_lote(db, item=item, planta_fiscal="RJ", local_fisico="RJ", conteiner_id=ct.id,
                                     peso_inicial_kg=i.peso_kg, pecas=i.pecas, documento=f"NF {nf.numero}",
                                     custo_kg=i.custo_kg, usuario_id=usuario.id)
        movimentos.lancar(db, lote, "ENTRADA", i.peso_kg, usuario_id=usuario.id, pecas=i.pecas,
                          documento=f"NF {nf.numero} {nf.fornecedor}", data_referencia=e.data)
        db.add(EntradaNfItem(entrada_id=nf.id, lote_id=lote.id, descricao_nf=i.descricao_nf, pecas=i.pecas,
                             peso_kg=i.peso_kg, comprimento=i.comprimento, custo_kg=i.custo_kg,
                             ncm=anexos.ncm_ou_erro(i.ncm), peso_bruto_kg=i.peso_bruto_kg,
                             observacao=anexos.texto(i.observacao, 500)))
    db.flush()
    auditoria.registrar(db, "ENTRADA_NF", usuario_id=usuario.id, entidade="entrada_nf", entidade_id=nf.id,
                        depois={"nf": nf.numero, "fornecedor": nf.fornecedor, "conteiner": cod,
                                "itens": len(e.itens)}, ip=ip)
    db.commit()
    return nf


def entrada_dict(db: Session, nf: EntradaNf) -> dict:
    ct = db.get(Conteiner, nf.conteiner_id) if nf.conteiner_id else None
    return {"id": nf.id, "numero": nf.numero, "serie": nf.serie, "fornecedor": nf.fornecedor, "cnpj": nf.cnpj,
            "data": nf.data.isoformat(), "data_emissao": nf.data_emissao.isoformat() if nf.data_emissao else None,
            "chave_nfe": nf.chave_nfe, "packing_list": nf.packing_list, "di_duimp": nf.di_duimp,
            "observacao": nf.observacao, "conteiner": ct.codigo if ct else None,
            "itens": [{"lote_id": i.lote_id, **_lote_e_material(db, i.lote_id), **anexos.item_dict(i)}
                      for i in nf.itens]}


def _lote_e_material(db: Session, lote_id: int) -> dict:
    """Código do lote e material ("H13 50X610") para o link "Ver lote" depois de salvar."""
    l = db.get(Lote, lote_id)
    return {"lote": l.codigo, "material": f"{l.item.liga.codigo} {estoque.bitola(l.item)}"} if l else {}


def fornecedores(db: Session) -> list[dict]:
    """Fornecedores já usados na T06 (lista do campo), com o último CNPJ informado de cada um."""
    vistos: dict[str, dict] = {}
    for nome, cnpj in db.execute(select(EntradaNf.fornecedor, EntradaNf.cnpj)
                                 .where(EntradaNf.origem == "T06", EntradaNf.fornecedor.is_not(None))
                                 .order_by(EntradaNf.id.desc())):
        k = nome.strip().upper()
        if k not in vistos:
            vistos[k] = {"fornecedor": nome, "cnpj": cnpj}
        elif not vistos[k]["cnpj"] and cnpj:
            vistos[k]["cnpj"] = cnpj
    return sorted(vistos.values(), key=lambda x: x["fornecedor"].upper())


def ultimo_ncm(db: Session, i: ItemNf) -> str | None:
    """[SUGERIDO] NCM da última entrada do mesmo material (liga × bitola, §1.4), spec v3.15 T06."""
    item, _ = _item(db, i, criar=False)
    if item is None:
        return None
    return db.scalar(select(EntradaNfItem.ncm).join(Lote, EntradaNfItem.lote_id == Lote.id)
                     .where(Lote.item_mp_id == item.id, EntradaNfItem.ncm.is_not(None))
                     .order_by(EntradaNfItem.id.desc()).limit(1))


# ---------------- T17 ----------------

def criar_destinacao(db: Session, lote_id: int, tipo: str, descricao: str, kg: float | None, validade: date | None,
                     *, usuario: Usuario, ip: str | None) -> Destinacao:
    lote = movimentos.lote_ou_404(db, lote_id, travar=True)
    if tipo == "RESERVA" and kg is not None and kg > float(lote.saldo_kg) + 1e-6:
        raise ErroNegocio(f"A reserva ({kg_br(kg)}) é maior que o saldo do lote ({kg_br(float(lote.saldo_kg))}).")
    d = Destinacao(lote_id=lote.id, tipo=tipo, descricao=descricao.strip(), kg=kg if tipo == "RESERVA" else None,
                   validade=validade, criado_por_id=usuario.id)
    db.add(d)
    db.flush()
    auditoria.registrar(db, "DESTINACAO_CRIADA", usuario_id=usuario.id, entidade="lote", entidade_id=lote.id,
                        depois={"id": d.id, "tipo": tipo, "descricao": d.descricao, "kg": d.kg}, ip=ip)
    db.commit()
    return d


def encerrar_destinacao(db: Session, dest_id: int, *, usuario: Usuario, ip: str | None) -> Destinacao:
    d = db.get(Destinacao, dest_id)
    if d is None:
        raise NaoEncontrado("Reserva ou restrição não encontrada.")
    d.ativa = False
    auditoria.registrar(db, "DESTINACAO_ENCERRADA", usuario_id=usuario.id, entidade="lote", entidade_id=d.lote_id,
                        depois={"id": d.id}, ip=ip)
    db.commit()
    return d


# ---------------- T18 ----------------

def validar_ajuste(db: Session, lote_id: int, saldo_contado: float) -> Previa:
    lote = movimentos.lote_ou_404(db, lote_id)
    p = Previa()
    dif = round(saldo_contado - float(lote.saldo_kg), 3)
    if saldo_contado < 0:
        p.resultado.adicionar("PESO_INVALIDO", Nivel.ERRO, "O saldo contado não pode ser negativo.")
    if abs(dif) < 1e-6:
        p.resultado.adicionar("SEM_DIFERENCA", Nivel.ERRO, "O saldo contado é igual ao saldo do sistema.")
    p.frase = f"Lote {lote.codigo} passa de {kg_br(float(lote.saldo_kg))} para {kg_br(saldo_contado)} " \
              f"(diferença {'+' if dif > 0 else ''}{kg_br(dif)})."
    p.efeitos = [{"lote": lote.codigo, "antes_kg": round(float(lote.saldo_kg), 3), "depois_kg": saldo_contado}]
    p.extra["diferenca_kg"] = dif
    return p


def ajustar(db: Session, lote_id: int, saldo_contado: float, justificativa: str, *, usuario: Usuario,
            ip: str | None) -> Movimento:
    if not (justificativa or "").strip():   # sem mínimo de caracteres (spec v3.14 §9, Eduardo, 2026-11-17)
        raise ErroNegocio("Escreva a justificativa.")
    # trava ANTES de calcular a diferença: com um corte no meio, o saldo final continua igual ao contado
    lote = movimentos.lote_ou_404(db, lote_id, travar=True)
    previa = validar_ajuste(db, lote_id, saldo_contado)
    exigir_sem_pendencias(previa, {})
    m = movimentos.lancar(db, lote, "AJUSTE_INVENTARIO", previa.extra["diferenca_kg"], usuario_id=usuario.id,
                          justificativa=justificativa.strip())
    auditoria.registrar(db, "AJUSTE_INVENTARIO", usuario_id=usuario.id, entidade="lote", entidade_id=lote.id,
                        depois={"diferenca_kg": m.kg, "justificativa": m.justificativa}, ip=ip)
    db.commit()
    return m


def estornar(db: Session, mov_id: int, justificativa: str, *, usuario: Usuario, ip: str | None) -> Movimento:
    """Cria o movimento inverso ligado ao original. Corte RJ só antes do COP fechado (§8, T18)."""
    if not (justificativa or "").strip():   # sem mínimo de caracteres (spec v3.14 §9, Eduardo, 2026-11-17)
        raise ErroNegocio("Escreva a justificativa.")
    m = db.get(Movimento, mov_id)
    if m is None:
        raise NaoEncontrado("Movimento não encontrado.")
    if m.tipo == "ESTORNO" or m.estorno_de_id:
        raise ErroNegocio("Um estorno não pode ser estornado.")
    if m.origem_ref is not None:
        raise ErroNegocio("Movimento da carga inicial não é estornável: se estiver errado, corrija com um ajuste "
                          "de inventário (T18).")
    if db.scalar(select(Movimento.id).where(Movimento.estorno_de_id == m.id)):
        raise ErroNegocio("Este movimento já foi estornado.")
    if so_rj_no_rio(usuario) and m.usuario_id != usuario.id:
        raise ErroNegocio("O RJ só pode estornar os próprios lançamentos.")
    if m.tipo == "AJUSTE_INVENTARIO" and m.liberacao_id:
        # spec v3.24 T11: ajuste da correção de um corte no COP; desfazer = editar o item do COP de novo
        raise ErroNegocio("Este ajuste é a correção de um corte no COP: para desfazer, edite o item no COP.")
    lib = db.get(LiberacaoCorte, m.liberacao_id) if m.liberacao_id and m.tipo == "SAIDA_CORTE_RJ" else None
    if lib is not None:
        item = db.scalar(select(CopItem).where(CopItem.liberacao_id == lib.id))
        if item is not None:
            raise ErroNegocio("O corte já está num COP. Remova do COP aberto antes de estornar; com o COP fechado, "
                              "use \"Reabrir COP\".")
    elif so_rj_no_rio(usuario):
        raise ErroNegocio("O RJ só pode estornar o próprio corte, antes do COP fechado.")
    lote = movimentos.lote_ou_404(db, m.lote_id, travar=True)
    inv = movimentos.lancar(db, lote, "ESTORNO", -float(m.kg), usuario_id=usuario.id, estorno_de_id=m.id, op=m.op,
                            cop_numero=m.cop_numero, solicitacao_id=m.solicitacao_id, liberacao_id=m.liberacao_id,
                            corte_itu_id=m.corte_itu_id, justificativa=justificativa.strip())
    if lib is not None:
        lib.estornada = True
        db.flush()
        recalcular_solicitacao(db, db.get(SolicitacaoCorte, lib.solicitacao_id))
    auditoria.registrar(db, "ESTORNO", usuario_id=usuario.id, entidade="movimento", entidade_id=m.id,
                        depois={"estorno_id": inv.id, "kg": inv.kg, "justificativa": inv.justificativa}, ip=ip)
    db.commit()
    return inv


# ---------------- T05 Atribuir origem [P07] ----------------

def atribuir_origem(db: Session, lote_id: int, conteiner: str, lote_pai_id: int | None, justificativa: str, *,
                    usuario: Usuario, ip: str | None) -> Lote:
    if not (justificativa or "").strip():   # sem mínimo de caracteres (spec v3.14 §9, Eduardo, 2026-11-17)
        raise ErroNegocio("Escreva a justificativa.")
    lote = movimentos.lote_ou_404(db, lote_id, travar=True)
    if lote.origem_identificada:
        raise ErroNegocio("O lote já tem origem identificada.")
    ct = db.scalar(select(Conteiner).where(Conteiner.codigo == conteiner.strip().upper()))
    if ct is None:
        raise ErroNegocio("Contêiner não encontrado.")
    antes = {"conteiner_id": lote.conteiner_id, "lote_pai_id": lote.lote_pai_id}
    if lote_pai_id is not None:
        pai = movimentos.lote_ou_404(db, lote_pai_id)
        if pai.id == lote.id:
            raise ErroNegocio("O lote não pode ser pai dele mesmo.")
        lote.lote_pai_id = pai.id
    lote.conteiner_id, lote.origem_identificada = ct.id, True
    n_sas = sas.preencher_conteiner(db, lote, ct.codigo)
    auditoria.registrar(db, "ORIGEM_ATRIBUIDA", usuario_id=usuario.id, entidade="lote", entidade_id=lote.id,
                        antes=antes, depois={"conteiner": ct.codigo, "lote_pai_id": lote_pai_id,
                                             "justificativa": justificativa.strip(), "sas_preenchidos": n_sas}, ip=ip)
    db.commit()
    return lote
