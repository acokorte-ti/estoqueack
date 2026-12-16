"""T11 COP, T12 Receber COP e T14 SA. Contrato: docs/api/01_contrato_api.md §7–§9."""
from __future__ import annotations

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api import deps
from app.core.config import Config
from app.core.db import get_db
from app.models import Usuario
from app.services import cops, sas

router = APIRouter(tags=["COP e SA"])

RJ = deps.exigir_perfil("OPERACAO_RJ")
ITU = deps.exigir_perfil("ESTOQUE")
VER_COP = deps.exigir_perfil("OPERACAO_RJ", "ESTOQUE", "ANALISE", "FINANCEIRO", "CADASTRO_SA")
VER_SA = deps.exigir_perfil("ESTOQUE", "OPERACAO_RJ", "ANALISE", "FINANCEIRO", "CADASTRO_SA")
# Eduardo, 2026-12-07 (spec v3.27 T14): só a Amanda (perfil Cadastro de SA) e o Admin gravam o código do SA; só a Bruna
# (Financeiro) e o Admin gravam o PREÇO/KG. O Estoque Itu edita os outros dados do SA.
EDITA_SA = deps.exigir_perfil("ESTOQUE", "FINANCEIRO")
INFORMA_SA = deps.exigir_perfil("CADASTRO_SA")
SituacaoCop = Literal["ABERTO", "FECHADO", "ENVIADO", "RECEBIDO_PARCIAL", "RECEBIDO"]
# Lançamento novo só Fio Certo (Eduardo, 2026-11-17); NFs antigas (MEDIO_VALE, OUTRO, carga) seguem na leitura
Emitente = Literal["FIO_CERTO"]


# ---------------- T11 ----------------

@router.get("/cops")
def listar(situacao: list[SituacaoCop] = Query(default=[]), db: Session = Depends(get_db),
           _: Usuario = Depends(VER_COP)) -> list[dict]:
    return [cops.cop_dict(db, c, com_itens=False) for c in cops.listar(db, situacao)]


@router.get("/cops/proximo-numero")
def proximo(db: Session = Depends(get_db), _: Usuario = Depends(VER_COP)) -> dict:
    return {"numero": cops.proximo_numero(db)}


@router.get("/cops/cortes-prontos")
def cortes_prontos(db: Session = Depends(get_db), _: Usuario = Depends(VER_COP)) -> list[dict]:
    return [cops.pronto_dict(l) for l in cops.cortes_prontos(db)]


class NovoCop(BaseModel):
    numero: int | None = Field(None, gt=0)
    observacao: str | None = Field(None, max_length=1000)


@router.post("/cops", status_code=201)
def criar(c: NovoCop, request: Request, db: Session = Depends(get_db), u: Usuario = Depends(RJ)) -> dict:
    return cops.cop_dict(db, cops.criar(db, c.numero, c.observacao, usuario=u, ip=deps.ip_cliente(request)))


@router.get("/cops/{cop_id}")
def detalhe(cop_id: int, db: Session = Depends(get_db), _: Usuario = Depends(VER_COP)) -> dict:
    return cops.cop_dict(db, cops.obter(db, cop_id))


class Itens(BaseModel):
    liberacao_ids: list[int] = Field(min_length=1, max_length=200)


@router.post("/cops/{cop_id}/itens")
def adicionar(cop_id: int, c: Itens, request: Request, db: Session = Depends(get_db), u: Usuario = Depends(RJ)) -> dict:
    return cops.cop_dict(db, cops.adicionar_itens(db, cop_id, c.liberacao_ids, usuario=u, ip=deps.ip_cliente(request)))


@router.delete("/cops/{cop_id}/itens/{item_id}")
def remover(cop_id: int, item_id: int, request: Request, db: Session = Depends(get_db),
            u: Usuario = Depends(RJ)) -> dict:
    return cops.cop_dict(db, cops.remover_item(db, cop_id, item_id, usuario=u, ip=deps.ip_cliente(request)))


class EdicaoItem(BaseModel):
    """Spec v3.24 T11 "Editar" no item do COP aberto. Campo ausente ou null = não muda."""
    op: int | None = Field(None, gt=0)
    pecas: int | None = Field(None, gt=0, lt=100_000)
    peso_kg: float | None = Field(None, gt=0, lt=1_000_000)
    motivo: str | None = Field(None, max_length=400)
    confirmacoes: dict[str, str] = Field(default_factory=dict)

    def entrada(self) -> cops.EdicaoItem:
        return cops.EdicaoItem(op=self.op, pecas=self.pecas, peso_kg=self.peso_kg, motivo=self.motivo,
                               confirmacoes=self.confirmacoes)


@router.post("/cops/{cop_id}/itens/{item_id}/validar")
def validar_edicao(cop_id: int, item_id: int, c: EdicaoItem, db: Session = Depends(get_db),
                   cfg: Config = Depends(deps.config), _: Usuario = Depends(RJ)) -> dict:
    return cops.validar_edicao(db, cfg, cop_id, item_id, c.entrada()).como_dict()


@router.patch("/cops/{cop_id}/itens/{item_id}")
def editar_item(cop_id: int, item_id: int, c: EdicaoItem, request: Request, db: Session = Depends(get_db),
                cfg: Config = Depends(deps.config), u: Usuario = Depends(RJ)) -> dict:
    return cops.cop_dict(db, cops.editar_item(db, cfg, cop_id, item_id, c.entrada(), usuario=u,
                                              ip=deps.ip_cliente(request)))


@router.post("/cops/{cop_id}/fechar")
def fechar(cop_id: int, request: Request, db: Session = Depends(get_db), u: Usuario = Depends(RJ)) -> dict:
    return cops.cop_dict(db, cops.fechar(db, cop_id, usuario=u, ip=deps.ip_cliente(request)))


class Justificativa(BaseModel):
    justificativa: str = Field(min_length=1, max_length=500)


@router.post("/cops/{cop_id}/reabrir")
def reabrir(cop_id: int, c: Justificativa, request: Request, db: Session = Depends(get_db),
            u: Usuario = Depends(RJ)) -> dict:
    return cops.cop_dict(db, cops.reabrir(db, cop_id, c.justificativa, usuario=u, ip=deps.ip_cliente(request)))


class Motivo(BaseModel):
    motivo: str | None = Field(None, max_length=500)


@router.post("/cops/{cop_id}/excluir", status_code=204)
def excluir(cop_id: int, request: Request, c: Motivo | None = None, db: Session = Depends(get_db),
            u: Usuario = Depends(deps.usuario_liberado)):
    """Spec v3.23 T11: só quem abriu o COP ou o Admin."""
    if not cops.pode_excluir(cops.obter(db, cop_id), u):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Só quem abriu o COP (ou o Admin) pode excluí-lo.")
    cops.excluir(db, cop_id, c.motivo if c else None, usuario=u, ip=deps.ip_cliente(request))


class NfCorpo(BaseModel):
    numero: str = Field(min_length=1, max_length=20)
    emitente: Emitente = "FIO_CERTO"
    data: date | None = None
    item_ids: list[int] | None = Field(None, description="Vazio: todos os itens. Senão: 'NF diferente para itens "
                                                          "selecionados'")


@router.post("/cops/{cop_id}/nf")
def nf(cop_id: int, c: NfCorpo, request: Request, db: Session = Depends(get_db), u: Usuario = Depends(RJ)) -> dict:
    return cops.cop_dict(db, cops.informar_nf(db, cop_id, c.numero, c.emitente, c.data, c.item_ids, usuario=u,
                                              ip=deps.ip_cliente(request)))


@router.post("/cops/{cop_id}/enviar/validar")
def validar_envio(cop_id: int, db: Session = Depends(get_db), _: Usuario = Depends(RJ)) -> dict:
    return cops.validar_envio(db, cops.obter(db, cop_id)).como_dict()


@router.post("/cops/{cop_id}/enviar")
def enviar(cop_id: int, request: Request, db: Session = Depends(get_db), u: Usuario = Depends(RJ)) -> dict:
    return cops.cop_dict(db, cops.enviar(db, cop_id, usuario=u, ip=deps.ip_cliente(request)))


# ---------------- T12 ----------------

@router.get("/recebimentos")
def em_transito(db: Session = Depends(get_db), _: Usuario = Depends(deps.exigir_perfil("ESTOQUE", "OPERACAO_RJ"))
                ) -> list[dict]:
    return [cops.cop_dict(db, c, com_itens=False) for c in cops.listar(db, ["ENVIADO", "RECEBIDO_PARCIAL"])]


class ItemRecebido(BaseModel):
    cop_item_id: int
    peso_conferido_kg: float | None = Field(None, gt=0)


class Recebimento(BaseModel):
    itens: list[ItemRecebido] = Field(min_length=1, max_length=200)
    confirmacoes: dict[str, str] = Field(default_factory=dict)


def _rec(c: Recebimento) -> cops.RecebimentoEntrada:
    return cops.RecebimentoEntrada([cops.ItemRecebido(**i.model_dump()) for i in c.itens], c.confirmacoes)


@router.post("/cops/{cop_id}/receber/validar")
def validar_recebimento(cop_id: int, c: Recebimento, db: Session = Depends(get_db), _: Usuario = Depends(ITU)) -> dict:
    return cops.validar_recebimento(db, cops.obter(db, cop_id), _rec(c)).como_dict()


@router.post("/cops/{cop_id}/receber")
def receber(cop_id: int, c: Recebimento, request: Request, db: Session = Depends(get_db),
            u: Usuario = Depends(ITU)) -> dict:
    return cops.cop_dict(db, cops.receber(db, cop_id, _rec(c), usuario=u, ip=deps.ip_cliente(request)))


class Divergencia(BaseModel):
    cop_item_id: int
    tipo: Literal["FALTANDO", "DANIFICADO", "PESO_DIFERENTE"]
    pecas: int | None = Field(None, ge=0)
    kg: float | None = Field(None, ge=0)
    observacao: str = Field(min_length=3, max_length=1000)


@router.post("/cops/{cop_id}/divergencias", status_code=201)
def divergencia(cop_id: int, c: Divergencia, request: Request, db: Session = Depends(get_db),
                u: Usuario = Depends(ITU)) -> dict:
    d = cops.registrar_divergencia(db, cop_id, c.cop_item_id, c.tipo, c.pecas, c.kg, c.observacao, usuario=u,
                                   ip=deps.ip_cliente(request))
    return {"id": d.id}


# ---------------- T14 ----------------

SituacaoSa = Literal["PENDENTE", "PREPARADO", "AGUARDANDO_MEGA", "CONFIRMADO"]
OrigemSa = Literal["COP", "CORTE_ITU", "CARGA"]


@router.get("/sas")
def listar_sas(situacao: list[SituacaoSa] = Query(default=[]), origem: list[OrigemSa] = Query(default=[]),
               op: int | None = None, cop: int | None = None, nao_exportados: bool = False,
               de: date | None = None, ate: date | None = None,
               pagina: int = Query(1, ge=1), por_pagina: int = Query(100, ge=1, le=500),
               db: Session = Depends(get_db), u: Usuario = Depends(VER_SA)) -> dict:
    """`de`/`ate` (2026-12-16): pela data do SA (a "Data" do cartão), inclusive."""
    if not situacao and not op and not cop:
        situacao = ["PENDENTE", "PREPARADO", "AGUARDANDO_MEGA"]
    linhas = sas.listar(db, {"situacao": situacao, "origem": origem or ["COP", "CORTE_ITU"], "op": op, "cop": cop,
                             "nao_exportados": nao_exportados, "de": de, "ate": ate}, u)
    ini = (pagina - 1) * por_pagina
    segurando = [cops.cop_dict(db, c, com_itens=False) for c in cops.listar(db, ["FECHADO"])
                 if cops.situacao_exibida(db, c) == "FECHADO"]
    return {"itens": [sas.para_dict(db, s) for s in linhas[ini:ini + por_pagina]], "total": len(linhas),
            "pagina": pagina, "por_pagina": por_pagina, "cops_aguardando_sa": segurando}


@router.get("/sas/{sa_id}")
def detalhe_sa(sa_id: int, db: Session = Depends(get_db), u: Usuario = Depends(VER_SA)) -> dict:
    return sas.para_dict(db, sas.obter(db, sa_id, usuario=u))


class EdicaoSa(BaseModel):
    rs_kg: float | None = Field(None, ge=0)
    sa_descricao: str | None = Field(None, max_length=200)
    ncm: str | None = Field(None, max_length=15)
    icms: str | None = Field(None, max_length=10)
    ipi: str | None = Field(None, max_length=10)
    pedido: str | None = Field(None, max_length=40)
    quantidade: int | None = Field(None, gt=0)
    peso_kg: float | None = Field(None, gt=0)


@router.patch("/sas/{sa_id}")
def editar_sa(sa_id: int, c: EdicaoSa, request: Request, db: Session = Depends(get_db),
              u: Usuario = Depends(EDITA_SA)) -> dict:
    dados = c.model_dump(exclude_unset=True)
    if u.perfil == "FINANCEIRO":      # só o PREÇO/KG
        dados = {k: v for k, v in dados.items() if k == "rs_kg"}
    elif u.perfil == "ESTOQUE" and "rs_kg" in dados:
        raise HTTPException(403, "O PREÇO/KG é gravado pelo Financeiro (Bruna) ou pelo Administrador.")
    return sas.para_dict(db, sas.editar(db, sa_id, dados, usuario=u, ip=deps.ip_cliente(request)))


class Ids(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=500)


@router.post("/sas/preparar")
def preparar(c: Ids, request: Request, db: Session = Depends(get_db), u: Usuario = Depends(ITU)) -> list[dict]:
    return [sas.para_dict(db, s) for s in sas.preparar(db, c.ids, usuario=u, ip=deps.ip_cliente(request))]


class CodigoSa(BaseModel):
    sa_codigo: int = Field(gt=0)
    confirmacoes: dict[str, str] = Field(default_factory=dict)


@router.post("/sas/{sa_id}/codigo/validar")
def validar_codigo(sa_id: int, c: CodigoSa, db: Session = Depends(get_db), _: Usuario = Depends(INFORMA_SA)) -> dict:
    return sas.validar_codigo(db, sas.obter(db, sa_id), c.sa_codigo).como_dict()


@router.post("/sas/{sa_id}/codigo")
def informar_codigo(sa_id: int, c: CodigoSa, request: Request, db: Session = Depends(get_db),
                    u: Usuario = Depends(INFORMA_SA)) -> dict:
    return sas.para_dict(db, sas.informar_codigo(db, sa_id, c.sa_codigo, c.confirmacoes, usuario=u,
                                                 ip=deps.ip_cliente(request)))


class Verificar(BaseModel):
    ids: list[int] | None = None


@router.post("/sas/verificar")
def verificar(c: Verificar, db: Session = Depends(get_db), _: Usuario = Depends(ITU)) -> dict:
    alvo = [sas.obter(db, i) for i in c.ids] if c.ids else sas.listar(db, {"situacao": ["AGUARDANDO_MEGA"]})
    res = sas.verificar(db, alvo)
    db.commit()
    return res


class ConfirmarTeste(BaseModel):
    sa_codigo: int | None = Field(None, gt=0)


def _exigir_modo_teste(cfg: Config = Depends(deps.config)) -> None:
    """Ferramenta de teste (contrato §7.1): só com MODO_TESTE=true fora de produção; senão 404 antes de qualquer outra
    checagem (login, perfil, corpo), igual a uma rota que não existe."""
    if not cfg.modo_teste_ativo:
        raise HTTPException(404, "Not Found")


@router.post("/sas/{sa_id}/confirmar-teste", include_in_schema=False, dependencies=[Depends(_exigir_modo_teste)])
def confirmar_teste(sa_id: int, request: Request, c: ConfirmarTeste | None = None, db: Session = Depends(get_db),
                    u: Usuario = Depends(deps.exigir_perfil())) -> dict:
    return sas.para_dict(db, sas.confirmar_teste(db, sa_id, c.sa_codigo if c else None, usuario=u,
                                                 ip=deps.ip_cliente(request)))


class NfB2(BaseModel):
    ids: list[int] = Field(min_length=1, max_length=500)
    numero: str = Field(min_length=1, max_length=20)
    emitente: Emitente = "FIO_CERTO"
    data: date | None = None


@router.post("/sas/nf")
def nf_b2(c: NfB2, request: Request, db: Session = Depends(get_db), u: Usuario = Depends(RJ)) -> list[dict]:
    """NF do corte em Itu (B2): emitida no RJ e informada pela Operação RJ (Eduardo, 2026-11-19, pendências 17)."""
    return [sas.para_dict(db, s) for s in sas.informar_nf_b2(db, c.ids, c.numero, c.emitente, c.data, usuario=u,
                                                             ip=deps.ip_cliente(request))]
