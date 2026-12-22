"""Regras de validação antecipada das movimentações de matéria-prima.

Cada função recebe valores simples e devolve um `Resultado`. Nenhuma grava nada.
Tolerância de excesso: padrão 5 % sobre o peso previsto (que JÁ inclui o sobremetal).
Revisão do Eduardo em 28/10/2026 (antes: 20 %). Valor configurável em TOLERANCIA_EXCESSO_PCT.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .formato import kg_br, pct_br
from .validacao import Nivel, Resultado

EPS = 1e-9


def validar_quantidade_kg(kg: float, campo: str = "peso") -> Resultado:
    r = Resultado()
    if kg is None or kg <= 0:
        r.adicionar("PESO_INVALIDO", Nivel.ERRO, f"O {campo} deve ser maior que zero.", campo=campo, valor=kg)
    return r


def pecas_que_cabem(kg: float, por_peca_kg: float, acabada_kg: float | None = None) -> int:
    """Quantas peças saem de `kg` de material (peso previsto por peça, já com o sobremetal), para baixo.

    Fim de lote (Eduardo, 2026-11-17): o que não chega a 1 peça com sobremetal, mas cobre a peça acabada, vale 1."""
    if not por_peca_kg or por_peca_kg <= 0:
        return 0
    n = int(max(kg, 0.0) / por_peca_kg + EPS)
    return 1 if n == 0 and acabada_kg is not None and kg > 0 and kg + EPS >= acabada_kg else n


def validar_saldo(saldo_kg: float, reservado_outros_kg: float, solicitado_kg: float,
                  peso_peca_kg: float | None = None, lote: str | None = None,
                  pecas: int | None = None) -> Resultado:
    """Saldo físico do lote menos reservas de outros destinos deve cobrir o solicitado.

    Com `peso_peca_kg` (pedido ao RJ, Eduardo 2026-11-17): saldo menor que o previsto, mas que cobre o peso da peça
    acabada sem sobremetal, só AVISA "o lote será consumido por inteiro" (Eduardo, 2026-11-19, pendências item 4:
    "o sistema deve apenas informar"; antes pedia "estou ciente") e a reserva fica com o saldo todo.
    Continua ERRO se o saldo não cobrir nem a peça acabada [proposta, P39].

    Com `pecas` (cortar no RJ) maior que 1, saldo menor que o previsto é ERRO e diz quantas peças o lote comporta
    (Eduardo, 2026-12-22, OP com 8 peças num lote que dava 6): o pedido só promete o que o material dá, e o restante
    sai de outro lote. O "consumido por inteiro" fica só para 1 peça (fim de lote)."""
    r = validar_quantidade_kg(solicitado_kg)
    if r.erros:
        return r
    # nunca negativo: reserva antiga maior que o saldo (ex.: depois de um ajuste) não "invade" mais que o lote
    disponivel = round(max(saldo_kg - max(reservado_outros_kg, 0), 0.0), 3)
    if solicitado_kg > saldo_kg + EPS and pecas is not None and pecas > 1:
        por_peca = solicitado_kg / pecas
        cabem = min(pecas_que_cabem(saldo_kg, por_peca, peso_peca_kg / pecas if peso_peca_kg else None), pecas - 1)
        nome = f"O lote {lote}" if lote else "O lote escolhido"
        cada = f"{kg_br(por_peca)} por peça, já com o sobremetal"
        resto = "a peça que falta" if pecas - cabem == 1 else f"as {pecas - cabem} que faltam"
        r.adicionar("SALDO_INSUFICIENTE", Nivel.ERRO,
                    f"{nome} tem {kg_br(saldo_kg)} e comporta só {cabem} das {pecas} peças ({cada}). Use no máximo "
                    f"{cabem} deste lote e escolha outro lote para {resto}." if cabem else
                    f"{nome} tem {kg_br(saldo_kg)} e não comporta nenhuma das {pecas} peças ({cada}). "
                    "Escolha outro lote.",
                    saldo_kg=saldo_kg, solicitado_kg=solicitado_kg, pecas=pecas, pecas_cabem=cabem,
                    faltam=pecas - cabem, por_peca_kg=round(por_peca, 3))
    elif solicitado_kg > saldo_kg + EPS and peso_peca_kg is not None and saldo_kg + EPS >= peso_peca_kg:
        r.adicionar("CONSUMO_LOTE_INTEIRO", Nivel.ALERTA,
                    f"O lote {lote or 'escolhido'} será consumido por inteiro ({kg_br(saldo_kg)}); previsto "
                    f"{kg_br(solicitado_kg)}.",
                    saldo_kg=saldo_kg, previsto_kg=solicitado_kg, reserva_kg=saldo_kg)
        if reservado_outros_kg > EPS:
            r.adicionar("USA_SALDO_RESERVADO", Nivel.CIENCIA,
                        f"O lote inteiro ({kg_br(saldo_kg)}) invade {kg_br(saldo_kg - disponivel)} reservados "
                        f"para outro destino. Disponível livre: {kg_br(disponivel)}.",
                        disponivel_kg=disponivel, solicitado_kg=saldo_kg)
    elif solicitado_kg > saldo_kg + EPS and peso_peca_kg is not None:
        r.adicionar("SALDO_INSUFICIENTE", Nivel.ERRO,
                    f"Saldo do lote ({kg_br(saldo_kg)}) não cobre nem o peso da peça acabada "
                    f"({kg_br(peso_peca_kg)}); previsto {kg_br(solicitado_kg)}.",
                    saldo_kg=saldo_kg, solicitado_kg=solicitado_kg, peso_peca_kg=peso_peca_kg)
    elif solicitado_kg > saldo_kg + EPS:
        r.adicionar("SALDO_INSUFICIENTE", Nivel.ERRO,
                    f"Saldo do lote ({kg_br(saldo_kg)}) é menor que o solicitado ({kg_br(solicitado_kg)}).",
                    saldo_kg=saldo_kg, solicitado_kg=solicitado_kg)
    elif solicitado_kg > disponivel + EPS:
        r.adicionar("USA_SALDO_RESERVADO", Nivel.CIENCIA,
                    f"O solicitado ({kg_br(solicitado_kg)}) invade {kg_br(solicitado_kg - disponivel)} reservados "
                    f"para outro destino. Disponível livre: {kg_br(disponivel)}.",
                    disponivel_kg=disponivel, solicitado_kg=solicitado_kg)
    return r


def validar_pecas_da_op(quantidade_op: float | None, pecas_pedido: int, *, so_corte: bool = True) -> Resultado:
    """Soma das peças dos lotes do pedido × quantidade da OP (Eduardo, 2026-11-17, OP de 50 com 50 + 1).

    Acima = ERRO; abaixo = ALERTA (só quando todos os itens são "cortar no RJ": em "trazer inteira" a quantidade
    é de barras, não de peças da OP). Sem quantidade da OP (Mega fora do ar) não compara."""
    r = Resultado()
    if not quantidade_op or quantidade_op <= 0:
        return r
    q = int(round(quantidade_op)) if abs(quantidade_op - round(quantidade_op)) < EPS else quantidade_op
    if pecas_pedido > quantidade_op + EPS:
        r.adicionar("PECAS_ACIMA_OP", Nivel.ERRO,
                    f"A soma das peças ({pecas_pedido}) passa da quantidade da OP ({q}).",
                    pecas=pecas_pedido, quantidade_op=quantidade_op)
    elif so_corte and pecas_pedido < quantidade_op - EPS:
        falta = quantidade_op - pecas_pedido
        falta = int(round(falta)) if abs(falta - round(falta)) < EPS else falta
        r.adicionar("PECAS_ABAIXO_OP", Nivel.ALERTA, f"Faltam {falta} peça(s) da OP ({pecas_pedido} de {q}).",
                    pecas=pecas_pedido, quantidade_op=quantidade_op, faltam=falta)
    return r


def validar_peso_real(previsto_kg: float, real_kg: float,
                      tolerancia_excesso_pct: float = 5.0,
                      tolerancia_falta_pct: float = 20.0, limite_de: str | None = None) -> Resultado:
    """Compara peso real (balança) com o previsto.

    O previsto já é calculado com sobremetal, então o excedente aceito é pequeno.
    > previsto + 5 %   → CIÊNCIA obrigatória: o operador justifica o uso a mais de MP.
    < previsto − 20 %  → ALERTA (provável erro de digitação/pesagem).
    `limite_de` entra na mensagem para dizer qual limite foi usado (T13, spec v3.5): "material inteiro do RJ".
    """
    r = validar_quantidade_kg(real_kg, "peso real")
    if r.erros or not previsto_kg or previsto_kg <= 0:
        return r
    desvio_pct = (real_kg - previsto_kg) / previsto_kg * 100
    if desvio_pct > tolerancia_excesso_pct + EPS:
        excedente = round(real_kg - previsto_kg, 3)
        r.adicionar("EXCESSO_TOLERANCIA", Nivel.CIENCIA,
                    f"Peso real {kg_br(real_kg)} está {pct_br(desvio_pct, 1)} acima do previsto "
                    f"({kg_br(previsto_kg)}). "
                    f"Limite: {pct_br(tolerancia_excesso_pct)}"
                    + (f" para {limite_de}" if limite_de else "")
                    + f". Justifique o uso de {kg_br(excedente)} a mais de matéria-prima.",
                    excedente_kg=excedente, previsto_kg=previsto_kg, real_kg=real_kg,
                    desvio_pct=round(desvio_pct, 2), limite_pct=tolerancia_excesso_pct, limite_de=limite_de)
    elif -desvio_pct > tolerancia_falta_pct + EPS:
        r.adicionar("ABAIXO_PREVISTO", Nivel.ALERTA,
                    f"Peso real {kg_br(real_kg)} está {pct_br(-desvio_pct, 1)} abaixo do previsto "
                    f"({kg_br(previsto_kg)}). "
                    "Verifique a pesagem.",
                    previsto_kg=previsto_kg, real_kg=real_kg, desvio_pct=round(desvio_pct, 2))
    return r


def validar_barra_inteira(previsto_peca_kg: float | None, peso_barra_kg: float) -> Resultado:
    """T10, peça inteira (P26 item 2a, decisão do Eduardo de 2026-11-11): a barra inteira NÃO passa pela faixa de 5 %
    ou 8 % (é naturalmente maior que a peça), mas se pesar MENOS que o previsto da peça → aviso (não bloqueia)."""
    r = Resultado()
    if not previsto_peca_kg or previsto_peca_kg <= 0 or not peso_barra_kg or peso_barra_kg <= 0:
        return r
    if peso_barra_kg < previsto_peca_kg - EPS:
        r.adicionar("BARRA_MAIS_LEVE_QUE_PECA", Nivel.ALERTA,
                    f"A barra ({kg_br(peso_barra_kg)}) pesa menos do que a peça prevista ({kg_br(previsto_peca_kg)}); "
                    "confira a pesagem ou a bitola.", previsto_kg=previsto_peca_kg, peso_barra_kg=peso_barra_kg)
    return r


def validar_sobremetal(peso_bruto_kg: float, peso_peca_kg: float,
                       tolerancia_pct: float = 20.0) -> Resultado:
    """Na solicitação: material bruto (bitola × comprimento) versus peso da peça acabada.

    Acima de `tolerancia_pct` (padrão 20 %, TOLERANCIA_SOBREMETAL_PCT) → CIÊNCIA: o operador
    só solicita se justificar (ex.: "OP urgente, só havia bitola 50×610"). Decisão de 29/10/2026.
    Depois, na pesagem, vale a regra de 5 % sobre o previsto (`validar_peso_real`).
    """
    r = Resultado()
    if not peso_peca_kg or peso_peca_kg <= 0 or not peso_bruto_kg or peso_bruto_kg <= 0:
        return r
    excesso_pct = (peso_bruto_kg - peso_peca_kg) / peso_peca_kg * 100
    if excesso_pct > tolerancia_pct + EPS:
        r.adicionar("SOBREMETAL_ACIMA_TOLERANCIA", Nivel.CIENCIA,
                    f"O material bruto ({kg_br(peso_bruto_kg)}) gera sobremetal de {pct_br(excesso_pct, 1)} "
                    f"sobre a peça "
                    f"({kg_br(peso_peca_kg)}). Limite: {pct_br(tolerancia_pct)}. Verifique se há bitola mais "
                    "próxima da medida acabada ou justifique o uso desta.",
                    peso_bruto_kg=peso_bruto_kg, peso_peca_kg=peso_peca_kg, excesso_pct=round(excesso_pct, 2))
    return r


def maior_que_peca(bitola: float | None, peca: float | None) -> bool:
    """Medida do lote ESTRITAMENTE maior que a da peça (Eduardo, 2026-11-17: 45x600 não serve para 45x600)."""
    return float(bitola or 0) > float(peca or 0) + EPS


def validar_bitola(bitola_esp: float | None, bitola_larg: float | None, bitola_diam: float | None,
                   peca_esp: float | None, peca_larg: float | None, peca_diam: float | None,
                   bitola_comp: float | None = None, peca_comp: float | None = None) -> Resultado:
    """A bitola precisa ser ESTRITAMENTE maior que a medida acabada em todas as medidas (comparação dimensão a
    dimensão, ordenada; redondo: Ø do lote > Ø da peça). Decisão do Eduardo de 2026-11-17 (antes: maior ou igual).
    Comprimento: só quando o lote e a peça têm comprimento [proposta da COORDENAÇÃO, 2026-11-17]."""
    r = Resultado()
    bit = sorted([float(v) for v in (bitola_esp, bitola_larg) if v]) if not bitola_diam else [bitola_diam] * 2
    pec = sorted([float(v) for v in (peca_esp, peca_larg) if v]) if not peca_diam else [peca_diam] * 2
    if len(bit) == 2 and len(pec) == 2 and not all(maior_que_peca(b, p) for p, b in zip(pec, bit, strict=True)):
        r.adicionar("BITOLA_MENOR_QUE_PECA", Nivel.ERRO,
                    "A bitola precisa ser maior que a peça em todas as medidas.",
                    bitola=bit, peca=pec)
    if bitola_comp and peca_comp and not maior_que_peca(bitola_comp, peca_comp):
        r.adicionar("COMPRIMENTO_MENOR_QUE_PECA", Nivel.ERRO,
                    "O comprimento do lote precisa ser maior que o da peça.",
                    comprimento_lote=float(bitola_comp), comprimento_peca=float(peca_comp))
    return r


def validar_perda_corte(peso_antes_kg: float, consumo_kg: float, sobra_kg: float,
                        max_pct: float = 6.0) -> Resultado:
    """Material usado = consumo + sobra + perda. Justificativa se a perda passar de `max_pct` % do material usado.

    Especificação v3.3 (T13, §9, T23 `PERDA_CORTE_MAX_PCT` = 6), decisão do Eduardo de 2026-11-04 [R024]:
    substitui a regra antiga "serra 3 mm × seção + 50 %". Ex.: barra de 1.288 kg → até 77,3 kg é normal.
    """
    r = Resultado()
    if consumo_kg < 0 or sobra_kg < 0:
        return r.adicionar("PESO_INVALIDO", Nivel.ERRO, "Consumo e sobra não podem ser negativos.")
    perda_real = round(peso_antes_kg - consumo_kg - sobra_kg, 3)
    if perda_real < -EPS:
        r.adicionar("SOMA_MAIOR_QUE_LOTE", Nivel.ERRO,
                    f"Consumo + sobra ({kg_br(consumo_kg + sobra_kg)}) é maior que o peso do lote "
                    f"({kg_br(peso_antes_kg)}).",
                    perda_real_kg=perda_real)
        return r
    limite = round(peso_antes_kg * max_pct / 100, 3)
    pct = perda_real / peso_antes_kg * 100 if peso_antes_kg > 0 else 0.0
    if perda_real > limite + EPS:
        r.adicionar("PERDA_CORTE_ALTA", Nivel.CIENCIA,
                    f"Perda de corte de {kg_br(perda_real)} ({pct_br(pct, 1)} do material usado, "
                    f"{kg_br(peso_antes_kg)}). Limite: {pct_br(max_pct)} ({kg_br(limite)}). Confirme a pesagem e "
                    "justifique.", perda_kg=perda_real, perda_pct=round(pct, 2), limite_kg=limite, limite_pct=max_pct)
    return r


@dataclass(frozen=True)
class Destinacao:
    tipo: str            # "RESERVA" ou "RESTRICAO"
    descricao: str       # ex.: "Reservado CPR", "Não usar para guilhotinas"
    validade: date | None = None


def validar_destinacoes(destinacoes: list[Destinacao], hoje: date | None = None) -> Resultado:
    """Toda destinação/restrição vigente exige ciência de quem está baixando (decisão 10)."""
    r = Resultado()
    hoje = hoje or date.today()
    for i, d in enumerate(destinacoes):
        if d.validade and d.validade < hoje:
            continue
        r.adicionar(f"DESTINACAO_{i}", Nivel.CIENCIA,
                    f"{'Reserva' if d.tipo == 'RESERVA' else 'Restrição'} no lote: {d.descricao}. "
                    "Confirme que está ciente e que o uso está correto.",
                    tipo=d.tipo, descricao=d.descricao)
    return r


def validar_op(op_existe: bool, op_aberta: bool, ja_tem_solicitacao: bool) -> Resultado:
    r = Resultado()
    if not op_existe:
        return r.adicionar("OP_INEXISTENTE", Nivel.ERRO, "OP não encontrada no Mega.")
    if not op_aberta:
        r.adicionar("OP_ENCERRADA", Nivel.ERRO, "OP está encerrada/cancelada no Mega.")
    if ja_tem_solicitacao:
        r.adicionar("OP_DUPLICADA", Nivel.CIENCIA,
                    "Já existe solicitação/baixa para esta OP. Confirme que é uma nova necessidade.")
    return r


def _mm(v: float) -> str:
    return f"{v:g}".replace(".", ",")


def regra_reto(espessura_mm: float, largura_mm: float, esp_limite_mm: float, larg_max_ate_limite_mm: float,
               larg_max_acima_mm: float) -> tuple[bool, str, str]:
    """Regra do RETO para sobra de placa/blooming (spec v3.13 T13, Eduardo, 2026-11-17).

    E ≤ `esp_limite` e L < `larg_max_ate_limite` → RETO; E > `esp_limite` e L < `larg_max_acima` → RETO; largura no
    limite ou acima → não vai para RETO. E e L são usados como o operador informou (leitura literal; E > L só gera
    aviso em quem chama). Devolve (vai_para_reto, texto da regra, texto do resultado), prontos para a tela."""
    texto_regra = (f"Regra do RETO: espessura até {_mm(esp_limite_mm)} mm → largura abaixo de "
                   f"{_mm(larg_max_ate_limite_mm)} mm; espessura acima de {_mm(esp_limite_mm)} mm → largura abaixo "
                   f"de {_mm(larg_max_acima_mm)} mm.")
    ate_limite = espessura_mm <= esp_limite_mm + EPS
    limite = larg_max_ate_limite_mm if ate_limite else larg_max_acima_mm
    vai = largura_mm < limite - EPS
    faixa = f"até {_mm(esp_limite_mm)}" if ate_limite else f"acima de {_mm(esp_limite_mm)}"
    medida = f"Sobra {_mm(espessura_mm)} × {_mm(largura_mm)} mm"
    if vai:
        resultado = f"{medida}: largura abaixo de {_mm(limite)} mm (espessura {faixa} mm) → vai para RETO."
    else:
        resultado = (f"{medida}: largura de {_mm(limite)} mm ou mais (espessura {faixa} mm) → não vai para RETO; "
                     "vira lote novo com a medida da sobra.")
    return vai, texto_regra, resultado
