"""T25 Carga inicial, pela linha de comando (rodar dentro do container da API).

Prévia (não grava nada; gera o relatório):
    python -m app.carga --pasta /carga/planilhas --saida /carga/relatorios
Importar (limpa os dados operacionais e recarrega):
    python -m app.carga --pasta /carga/planilhas --saida /carga/relatorios --importar --limpar

Atualização diária (spec v3.36 §10.10; só acrescenta o que falta, nunca apaga; sem --importar é só a lista):
    python -m app.carga --pasta … --saida … --correcoes … --acrescentar [--conteineres CH01AA,CH02BB] [--importar]

Em produção (APP_ENV=prod) a limpeza exige também --confirmo-producao.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.exc import OperationalError

from app.core.config import get_config
from app.core.db import SessionLocal
from app.integrations.mega import fabrica
from app.models import Auditoria, Liga, Lote, MegaSaldo, Usuario
from app.services import estoque
from app.services.base import ErroNegocio

from . import acrescentar, gravar, planilhas, plano, relatorio

log = logging.getLogger("estoqueack.carga")


def _verificador_op():
    cache: dict[int, bool | None] = {}
    try:
        g = fabrica.obter()
    except Exception as e:  # noqa: BLE001
        log.warning("Mega indisponível, OPs não serão conferidas: %s", e)
        g = None

    def existe(op: int) -> bool | None:
        if g is None:
            return None
        if op not in cache:
            try:
                cache[op] = g.ordem_producao(op) is not None
            except Exception:  # noqa: BLE001
                cache[op] = None
        return cache[op]
    return existe


def contexto(db, conferir_ops: bool, correcoes: dict | None = None) -> plano.Contexto:
    # ligas criadas por uma carga anterior continuam aparecendo como "liga nova" na lista de pendências
    ligas = {l.codigo: float(l.densidade) for l in db.scalars(select(Liga)) if not l.nome.endswith("(criada na carga)")}
    mega = {m.codigo: {"saldo_kg": m.saldo_kg, "descricao": m.descricao, "peso_especifico": m.peso_especifico}
            for m in db.scalars(select(MegaSaldo))}
    quando = db.scalar(select(func.max(MegaSaldo.atualizado_em)))
    return plano.Contexto(ligas, mega, quando.strftime("%Y-%m-%d %H:%M") if quando else None,
                          _verificador_op() if conferir_ops else (lambda _op: None), date.today(), _kardex(),
                          correcoes or {}, estoque.mapa_mesma_linha(db))


def _kardex():
    """§10.7 item 4: códigos com movimento no kardex do Mega nos últimos 2 anos (730 dias)."""
    def consultar(codigos: list[int]) -> set[int] | None:
        try:
            return fabrica.obter().codigos_com_movimento(codigos, date.today() - timedelta(days=730))
        except Exception:  # noqa: BLE001 - erro inesperado: guarda o rastro para o diagnóstico
            log.exception("kardex do Mega indisponível")
            return None
    return consultar


def correcoes_manuais(db) -> int:
    """T27 (spec v3.22): correções manuais de lote (auditoria LOTE_CORRIGIDO) feitas depois da última carga, que a
    recarga apaga (Eduardo, 2026-11-25: "recarga apaga as correções")."""
    desde = db.scalar(select(func.min(Lote.criado_em)))
    if desde is None:
        return 0
    return db.scalar(select(func.count(Auditoria.id)).where(Auditoria.acao == "LOTE_CORRIGIDO",
                                                            Auditoria.quando >= desde)) or 0


def _acrescentar(db, pl: plano.Plano, a: argparse.Namespace, carimbo: str) -> int:
    """§10.10: compara as planilhas com o sistema e, com --importar, lança só o que falta. O resultado sai em JSON."""
    if a.importar:
        try:
            acrescentar.travar(db)
        except OperationalError as e:                 # impasse com um lançamento no mesmo instante
            db.rollback()
            log.error("Atualização recusada, nada gravado: %s", e)
            return 5
    d = acrescentar.comparar(db, pl, set((a.conteineres or "").split(",")) - {""})
    rel = {"quando": carimbo, "gravado": False, **acrescentar.relatorio(pl, d)}
    if a.importar and not d.vazia:
        u = db.scalar(select(Usuario).where(Usuario.login == a.usuario))
        try:
            rel["resumo"] = acrescentar.gravar(db, pl, d, usuario_id=u.id if u else None, limite=a.limite)
            rel["gravado"] = True
        except (gravar.CargaRecusada, ErroNegocio, OperationalError) as e:
            db.rollback()
            log.error("Atualização recusada, nada gravado: %s", e)
            return 5
    p = a.saida / f"atualizacao_{'gravada' if rel['gravado'] else 'previa'}_{carimbo}.json"
    p.write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    if rel["gravado"]:
        db.commit()                                   # por último: erro no relatório não deixa gravação sem resposta
    log.info("%s: %d lotes, %d baixas, %d solicitações, %d SAs, %d itens novos; %d contêiner(es) aguardando "
             "conferência; %d ponto(s) a conferir · %s", "gravado" if rel["gravado"] else "nada gravado", len(d.lotes),
             len(d.baixas), len(d.solicitacoes), len(d.sas), len(d.itens), len(d.aguardando), len(d.conferir), p)
    return 0


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(prog="python -m app.carga", description="Carga inicial das planilhas (T25)")
    ap.add_argument("--pasta", required=True, type=Path, help="Pasta com as 4 planilhas")
    ap.add_argument("--saida", required=True, type=Path, help="Pasta para o relatório")
    ap.add_argument("--importar", action="store_true", help="Grava (sem isso, só a prévia)")
    ap.add_argument("--limpar", action="store_true", help="Apaga os dados operacionais antes de gravar")
    ap.add_argument("--confirmo-producao", action="store_true")
    ap.add_argument("--sem-conferir-ops", action="store_true", help="Não consulta as OPs no Mega")
    ap.add_argument("--correcoes", type=Path, help="JSON com as correções respondidas (fora do repositório)")
    ap.add_argument("--usuario", default="eduardo.macedo", help="Login gravado como autor da carga")
    ap.add_argument("--acrescentar", action="store_true", help="Só acrescenta o que falta; não apaga nada (§10.10)")
    ap.add_argument("--conteineres", help="Contêineres novos já conferidos, separados por vírgula (--acrescentar)")
    ap.add_argument("--limite", type=int, default=acrescentar.LIMITE_NOVOS,
                    help="Máximo de baixas + solicitações + SAs numa atualização")
    a = ap.parse_args(argv)
    if a.acrescentar and a.limpar:
        ap.error("--acrescentar nunca apaga: não combina com --limpar")
    cfg = get_config()
    t0 = time.time()
    try:
        est, hist = planilhas.ler_estoque_2026(a.pasta)
        geral = planilhas.ler_geral(a.pasta)
    except planilhas.EstruturaMudou as e:
        log.error("PAROU: a estrutura de uma planilha mudou: %s", e)
        return 2
    correcoes = {}
    if a.correcoes:
        try:
            correcoes = json.loads(a.correcoes.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            log.error("PAROU: arquivo de correções ilegível (%s): %s", a.correcoes, e)
            return 2
    try:
        from .correcoes import linhas_planilha1
        corte = planilhas.ler_corte(a.pasta, linhas_planilha1(correcoes))
        sas = planilhas.ler_sa(a.pasta)
    except planilhas.EstruturaMudou as e:
        log.error("PAROU: a estrutura de uma planilha mudou: %s", e)
        return 2
    log.info("planilhas lidas em %.1f s", time.time() - t0)
    carimbo = datetime.now().strftime("%Y%m%d_%H%M")
    with SessionLocal() as db:
        pl = plano.montar(contexto(db, not a.sem_conferir_ops, correcoes), est, hist, geral, corte, sas)
        log.info("plano: %s", pl.contagens)
        if a.acrescentar:
            return _acrescentar(db, pl, a, carimbo)
        n_corr = correcoes_manuais(db)
        if n_corr:
            log.warning("ATENÇÃO: %d correção(ões) manual(is) de lote feitas na T27 (Admin) desde a última carga "
                        "serão APAGADAS pela recarga (spec v3.22 T27).", n_corr)
        if not a.importar:
            p = relatorio.gerar(pl, a.saida / f"carga_previa_{carimbo}.xlsx", titulo=f"PRÉVIA {carimbo} (nada gravado)")
            log.info("prévia: %s", p)
            return 0
        if not gravar.base_vazia(db) and not a.limpar:
            log.error("A base já tem lotes/solicitações. Use --limpar para recarregar.")
            return 3
        if a.limpar and cfg.app_env == "prod" and not a.confirmo_producao:
            log.error("Em produção, a limpeza exige --confirmo-producao.")
            return 4
        u = db.scalar(select(Usuario).where(Usuario.login == a.usuario))
        try:
            em_processo = gravar.limpar(db) if a.limpar else None
            resumo = gravar.gravar(db, pl, usuario_id=u.id if u else None, em_processo=em_processo,
                                   arquivos={n: str(a.pasta / n) for n in planilhas.arquivos(a.pasta)})
            db.flush()
            conf = gravar.conferencia_banco(db)
            db.commit()
        except gravar.CargaRecusada as e:
            db.rollback()
            log.error("Carga recusada: %s", e)
            return 5
        p = relatorio.gerar(pl, a.saida / f"carga_resultado_{carimbo}.xlsx", titulo=f"CARGA GRAVADA {carimbo}",
                            conferencia_banco=conf, resumo_gravado=resumo)
        log.info("gravado: %s · relatório: %s · %.1f s", resumo, p, time.time() - t0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
