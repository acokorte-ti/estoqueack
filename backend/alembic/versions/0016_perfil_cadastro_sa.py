"""Perfil Cadastro de SA (Eduardo, 2026-12-07: só a Amanda e o Admin gravam o código do SA): grava o código do SA e
consulta o resto (spec v3.27 §1.2, §4.1; responde a P36(b)).

Só alarga a regra do campo `usuario.perfil`; nenhum dado muda.

Revision ID: 0016
Revises: 0015
Create Date: 2026-12-07
"""
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None

COM = "perfil IN ('ADMIN','ESTOQUE','OPERACAO_RJ','ANALISE','FINANCEIRO','CADASTRO_SA')"
SEM = "perfil IN ('ADMIN','ESTOQUE','OPERACAO_RJ','ANALISE','FINANCEIRO')"


def upgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.drop_constraint("ck_usuario_perfil", "usuario", type_="check")
        op.create_check_constraint("ck_usuario_perfil", "usuario", COM)


def downgrade() -> None:
    if op.get_bind().dialect.name == "postgresql":
        op.drop_constraint("ck_usuario_perfil", "usuario", type_="check")
        op.create_check_constraint("ck_usuario_perfil", "usuario", SEM)
