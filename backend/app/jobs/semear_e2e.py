"""Semente do ponta a ponta pelas telas (deploy/e2e/telas): banco SQLite descartável com dados fictícios e o Mega
falso que a API usa com MEGA_FALSO=true.

Tudo aqui é inventado (regra 7 do CLAUDE.md): OPs 9001xx–9003xx, "CLIENTE FICTICIO", contêineres TST…, códigos do Mega
99xxxx. O catálogo segue o de backend/tests/fluxo_util.py (liga H13 7,8, lotes por SALDO_INICIAL), sem importar o
pacote de testes (o conftest troca APP_ENV e não vai na imagem).

Uso (o Playwright chama sozinho antes de subir a API, ver deploy/e2e/telas/playwright.config.ts):
    APP_ENV=e2e MEGA_FALSO=true DATABASE_URL=sqlite:///<pasta temporária>/e2e.db python -m app.jobs.semear_e2e

Recusa rodar fora de APP_ENV=e2e e em banco que não seja SQLite (o arquivo é apagado e recriado).
"""
from __future__ import annotations

import os
import sys
from datetime import date, timedelta
from pathlib import Path

# Senha de teste fixa e fraca de propósito (só existe neste banco descartável). A mesma em deploy/e2e/telas/dados.ts.
SENHA_E2E = "teste123"

USUARIOS = (  # login, nome, perfil, planta
    ("teste.estoque", "Estoque Teste", "ESTOQUE", "ITU"),
    ("teste.rj", "Operacao Teste", "OPERACAO_RJ", "RJ"),
    ("teste.analise", "Analise Teste", "ANALISE", "ITU"),
    ("teste.financeiro", "Financeiro Teste", "FINANCEIRO", "ITU"),
    ("teste.sa", "Cadastro Sa Teste", "CADASTRO_SA", "ITU"),
    ("teste.admin", "Admin Teste", "ADMIN", "ITU"),
)

# Lotes da semente (o lote RJ no Rio do caminho a–g nasce na tela, no "a" da Entrada por NF; o 70×610 é o da peça
# inteira, caminho i)
CT_RJ_EM_ITU = "TSTITU01"
CT_RJ_70 = "TSTRJ70"
CT_RJ_CURTO, CT_RJ_LONGO = "TSTCURTO", "TSTLONGO"   # OP 900501: o primeiro não tem peso para as 8 peças
MEGA_60X400 = 990060
MEGA_70X450 = 990070
MEGA_RETO_H13 = 990900

# OPs do Mega falso: (número, item, descrição, quantidade, estrutura). A medida da peça sai da descrição.
SA_OP_RJ = 990501
OPS = (
    (900101, 880101, "PECA TESTE 45X600X200MM", 2, ("SA", SA_OP_RJ)),       # a–g: corte no RJ → COP → SA → Itu
    (900201, 880201, "PECA TESTE 35X280X150MM", 1, ("SA", 990502)),         # h: corte em Itu de lote RJ em Itu
    (900301, 880301, "PECA TESTE 55X380X120MM", 1, ("MP", MEGA_60X400)),    # h: Estoque Mega, sem sobra
    (900302, 880302, "PECA TESTE 65X440X100MM", 1, ("MP", MEGA_70X450)),    # h: Estoque Mega, sobra fora da bitola
    (900401, 880401, "PECA TESTE 60X580X300MM", 1, ("SA", 990503)),         # i: peça inteira do RJ 70×610 → Itu
    (900501, 880501, "PECA TESTE 18X180X1080MM", 8, ("SA", 990504)),        # peças que cabem no lote (spec v3.34)
)


def _arquivo_sqlite(url: str) -> Path | None:
    return Path(url.removeprefix("sqlite:///")) if url.startswith("sqlite:///") else None


def mega_falso_e2e():
    """Mega falso com as OPs e os SAs acima. Datas relativas a hoje (o teste não depende do dia em que roda).
    O SA da OP existe e está ativo, mas ainda sem carga (qtd_entrada 0): fica "Aguardando Mega" até a confirmação de
    teste do Admin (contrato §7.1), como no aceite manual."""
    from app.integrations.mega.gateway import ComponenteOp, MegaFalso, OrdemProducao, SaldoMega, SemiAcabado, SituacaoSa
    hoje = date.today()
    ops, estruturas, sas, situacoes = [], {}, [], {}
    for n, item, desc, qtd, (tipo, codigo) in OPS:
        ops.append(OrdemProducao(n, item, desc, "CLIENTE FICTICIO", "AB", hoje - timedelta(days=5), qtd,
                                 hoje + timedelta(days=30), pedido=f"9-{n % 10000}", cliente_codigo=9000, tipo="OP001"))
        if tipo == "SA":
            sa_desc = f"SA {desc} - CÓD.{item}"
            estruturas[n] = [ComponenteOp(codigo, sa_desc, "CO", "PC", float(qtd))]
            sas.append(SemiAcabado(codigo, sa_desc, hoje - timedelta(days=60)))
            situacoes[codigo] = SituacaoSa(codigo, True, sa_desc, True, hoje - timedelta(days=60), 0.0, None,
                                           "84669490", 0.0)
        else:
            estruturas[n] = [ComponenteOp(codigo, f"IMP-H13 {'60X400' if codigo == MEGA_60X400 else '70X450'}MM",
                                          "MP", "KG", 30.0)]
    saldos = [SaldoMega(MEGA_60X400, "IMP-H13 60X400MM", "KG", 600.0, 7.8),
              SaldoMega(MEGA_70X450, "IMP-H13 70X450MM", "KG", 800.0, 7.8)]
    return MegaFalso(saldos=saldos, ops=ops, sas=sas, situacoes_sa=situacoes, estruturas=estruturas)


def semear() -> dict:
    from app.core import seguranca
    from app.core.config import get_config
    from app.core.db import Base, SessionLocal, engine
    from app.models import Conteiner, ItemMP, Liga, Usuario
    from app.services import movimentos as mov

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for login, nome, perfil, planta in USUARIOS:
            db.add(Usuario(login=login, nome=nome, email=None, perfil=perfil, planta=planta,
                           senha_hash=seguranca.gerar_hash_senha(SENHA_E2E), trocar_senha=False, ativo=True))
        h13 = Liga(codigo="H13", nome="H13", densidade=7.8, apelidos=[])
        db.add(h13)
        db.flush()
        b40 = ItemMP(descricao="H13 40X300", liga_id=h13.id, formato="RETANGULAR", espessura=40, largura=300)
        b70 = ItemMP(descricao="H13 70X610", liga_id=h13.id, formato="RETANGULAR", espessura=70, largura=610)
        m60 = ItemMP(descricao="IMP-H13 60X400MM", liga_id=h13.id, formato="RETANGULAR", espessura=60, largura=400,
                     codigo_mega=MEGA_60X400)
        m70 = ItemMP(descricao="IMP-H13 70X450MM", liga_id=h13.id, formato="RETANGULAR", espessura=70, largura=450,
                     codigo_mega=MEGA_70X450)
        reto = ItemMP(descricao="IMP-H13 RETO", liga_id=h13.id, formato="RETO", codigo_mega=MEGA_RETO_H13)
        b22 = ItemMP(descricao="H13 22X210", liga_id=h13.id, formato="RETANGULAR", espessura=22, largura=210)
        b21 = ItemMP(descricao="H13 21,5X212", liga_id=h13.id, formato="RETANGULAR", espessura=21.5, largura=212)
        ct, ct70 = Conteiner(codigo=CT_RJ_EM_ITU), Conteiner(codigo=CT_RJ_70)
        curto, longo = Conteiner(codigo=CT_RJ_CURTO), Conteiner(codigo=CT_RJ_LONGO)
        db.add_all([b40, b70, m60, m70, reto, b22, b21, ct, ct70, curto, longo])
        db.flush()
        lotes = {}
        for nome, item, conteiner, kg, pf, lf in (("rj_em_itu", b40, ct.id, 300, "RJ", "ITU"),
                                                  ("mega_60x400", m60, None, 600, "ITU", "ITU"),
                                                  ("mega_70x450", m70, None, 800, "ITU", "ITU"),
                                                  ("rj_70x610", b70, ct70.id, 3000, "RJ", "RJ"),
                                                  ("rj_curto", b22, curto.id, 235, "RJ", "RJ"),
                                                  ("rj_longo", b21, longo.id, 5000, "RJ", "RJ")):
            lote = mov.criar_lote(db, item=item, planta_fiscal=pf, local_fisico=lf, conteiner_id=conteiner,
                                  peso_inicial_kg=kg)
            mov.lancar(db, lote, "SALDO_INICIAL", kg, usuario_id=None)
            lotes[nome] = lote.codigo
        db.commit()
    return {"banco": get_config().database_url, "usuarios": [u[0] for u in USUARIOS], "lotes": lotes,
            "ops": [o[0] for o in OPS]}


def main() -> int:
    if os.environ.get("APP_ENV") != "e2e":
        print("Recusado: a semente do ponta a ponta pelas telas só roda com APP_ENV=e2e.")
        return 2
    arquivo = _arquivo_sqlite(os.environ.get("DATABASE_URL", ""))
    if arquivo is None:
        print("Recusado: a semente do ponta a ponta pelas telas só usa SQLite (DATABASE_URL=sqlite:///…).")
        return 2
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    for f in (arquivo, arquivo.with_name(arquivo.name + "-journal")):
        f.unlink(missing_ok=True)
    from app.core.config import get_config
    get_config()   # confere APP_ENV/MEGA_FALSO antes de criar qualquer coisa
    r = semear()
    print(f"Semente do ponta a ponta pelas telas: {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
