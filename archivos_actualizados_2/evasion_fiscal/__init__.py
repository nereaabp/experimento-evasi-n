import random

from otree.api import *

doc = """
Experimento sobre evasión fiscal: probabilidad de inspección frente a cuantía de la multa.
Tratamiento A: p = 40 %, f = 0,5. Tratamiento B: p = 5 %, f = 11. Sanción esperada p(1 + f) = 0,6.
Rondas 1-2: práctica (sin pago). Rondas 3-22: las 20 rondas del experimento.
El resultado de las inspecciones solo se muestra al final.
"""


class C(BaseConstants):
    NAME_IN_URL = 'evasion_fiscal'
    PLAYERS_PER_GROUP = None
    RONDAS_PRACTICA = 2
    RONDAS_PAGADAS = 20
    NUM_ROUNDS = RONDAS_PRACTICA + RONDAS_PAGADAS
    RENTA = 1000
    TIPO = 0.30
    DOTACION = 2600
    NUM_DESLIZADORES = 10
    LOTERIAS = [2, 3, 4, 5, 6, 7]  # pérdida si sale cara; si sale cruz se ganan 6 €


class Subsession(BaseSubsession):
    pass


class Group(BaseGroup):
    pass


def _loteria_field(perdida):
    return models.BooleanField(
        label=f'Si sale cara, pierdes {perdida}€; si sale cruz, ganas 6€.',
        choices=[[True, 'Acepto'], [False, 'Rechazo']],
        widget=widgets.RadioSelectHorizontal,
    )


class Player(BasePlayer):
    # --- Decisión de cada ronda ---
    declarado = models.IntegerField(
        min=0, max=C.RENTA, label='¿Cuánta renta declaras? (entre 0 y 1.000 ECU)'
    )
    inspeccionado = models.BooleanField(initial=False)
    impuesto_pagado = models.FloatField(initial=0)
    multa_pagada = models.FloatField(initial=0)
    ganancia = models.FloatField(initial=0)
    tiempo_tarea = models.FloatField(blank=True)  # segundos en la tarea de deslizadores

    # --- Preguntas de control (solo ronda 1) ---
    q1 = models.StringField(label='1. Si declaras toda tu renta (1.000 ECU), ¿con cuánto te quedas en esa ronda? (ECU)')
    q2 = models.StringField(label='2. Si no declaras nada y no te inspeccionan, ¿con cuánto te quedas? (ECU)')
    q3 = models.StringField(label='3. Si no declaras nada y te inspeccionan, ¿con cuánto te quedas? (ECU; puede ser negativo)')
    q4 = models.StringField(
        label='4. Si te inspeccionan, ¿qué pagas?',
        choices=[
            ['a', 'Solo la multa'],
            ['b', 'El impuesto no pagado más la multa'],
            ['c', 'Nada'],
        ],
        widget=widgets.RadioSelect,
    )
    q5 = models.StringField(label='5. ¿Cuál es la probabilidad de que te inspeccionen en cada ronda? (%)')
    q6 = models.BooleanField(
        label='6. Verdadero o falso: la probabilidad de inspección depende de lo que declares.',
        choices=[[True, 'Verdadero'], [False, 'Falso']],
        widget=widgets.RadioSelectHorizontal,
    )
    q7 = models.StringField(
        label='7. ¿Cuándo sabrás si te han inspeccionado?',
        choices=[
            ['ronda', 'Al final de cada ronda'],
            ['final', 'Al final del experimento'],
            ['nunca', 'Nunca'],
        ],
        widget=widgets.RadioSelect,
    )
    q8 = models.StringField(
        label='8. ¿Cuántas rondas se pagan y qué se les suma?',
        choices=[
            ['todas', 'Todas las rondas, sin sumar nada'],
            ['una', 'Una ronda, elegida al azar, más 2.600 ECU'],
            ['practica', 'Solo las rondas de práctica'],
        ],
        widget=widgets.RadioSelect,
    )
    intentos_control = models.IntegerField(initial=0)  # K_i: intentos fallidos
    fallo_control = models.BooleanField(initial=False)  # no superó las preguntas tras dos ayudas

    # --- Cuestionario final (última ronda) ---
    riesgo = models.IntegerField(
        label=(
            '¿Cómo se definiría a sí mismo? ¿Es usted, por lo general, una persona dispuesta a asumir '
            'riesgos o intenta evitarlos? (0 = nada dispuesto a asumir riesgos; 10 = muy dispuesto a asumir riesgos)'
        ),
        choices=list(range(0, 11)),
        widget=widgets.RadioSelectHorizontal,
    )
    lot1 = _loteria_field(2)
    lot2 = _loteria_field(3)
    lot3 = _loteria_field(4)
    lot4 = _loteria_field(5)
    lot5 = _loteria_field(6)
    lot6 = _loteria_field(7)
    edad = models.IntegerField(label='Edad', min=16, max=99)
    sexo = models.StringField(
        label='Sexo',
        choices=['Mujer', 'Hombre', 'Otro / prefiero no decirlo'],
        widget=widgets.RadioSelect,
    )
    titulacion = models.StringField(label='Titulación')
    curso = models.IntegerField(label='Curso', min=1, max=6)

    # --- Pago ---
    ronda_pagada = models.IntegerField()
    loterias_rechazadas = models.IntegerField()  # L_i


# ----------------------------------------------------------------- funciones auxiliares

def ultima_ronda(player: Player):
    return C.RONDAS_PRACTICA + player.session.config.get('rondas_pagadas', C.RONDAS_PAGADAS)


def en_juego(player: Player):
    return player.round_number <= ultima_ronda(player)


def es_practica(player: Player):
    return player.round_number <= C.RONDAS_PRACTICA


def ronda_mostrada(player: Player):
    return player.round_number - C.RONDAS_PRACTICA


def parametros(player: Player):
    cfg = player.session.config
    p = cfg['prob_inspeccion']
    f = cfg['multa']
    return dict(
        tratamiento=cfg['tratamiento'],
        p=p,
        f=f,
        p_pct=round(p * 100),
        f_txt=f'{f:g}'.replace('.', ','),
        multa_ejemplo=fmt(120 * f),
        queda_ejemplo=fmt(1000 - 180 - 120 * (1 + f)),
        queda_evadir_todo=round(1000 - 300 * (1 + f)),
        queda_evadir_todo_txt=fmt(1000 - 300 * (1 + f)),
        multa_evadir_todo=fmt(300 * f),
    )


def calcular_ganancia(player: Player):
    impuesto = C.TIPO * player.declarado
    evadido = C.TIPO * (C.RENTA - player.declarado)
    f = player.session.config['multa']
    player.impuesto_pagado = impuesto
    player.multa_pagada = evadido * (1 + f) if player.inspeccionado else 0
    player.ganancia = C.RENTA - impuesto - player.multa_pagada


def a_numero(texto):
    """Convierte respuestas como '1.000', '-2.600 ECU', '−2600', '40%' o '0,4' en número."""
    if texto is None:
        return None
    t = str(texto).strip().replace('−', '-').replace('–', '-')
    t = t.replace('ECU', '').replace('ecu', '').replace('%', '').replace(' ', '')
    t = t.replace('.', '').replace(',', '.')
    try:
        return float(t)
    except ValueError:
        return None


def fmt(x):
    """Formato español: 1.234,5 → sin decimales si es entero."""
    s = f'{abs(x):,.1f}'.replace(',', 'X').replace('.', ',').replace('X', '.')
    s = s[:-2] if s.endswith(',0') else s
    return ('−' + s) if x < 0 else s


# ----------------------------------------------------------------- páginas

class Instrucciones(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def vars_for_template(player: Player):
        return parametros(player)


class PreguntasControl(Page):
    form_model = 'player'
    form_fields = ['q1', 'q2', 'q3', 'q4', 'q5', 'q6', 'q7', 'q8']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == 1

    @staticmethod
    def vars_for_template(player: Player):
        return parametros(player)

    @staticmethod
    def error_message(player: Player, values):
        par = parametros(player)
        correctas = dict(
            q1=700,
            q2=1000,
            q3=par['queda_evadir_todo'],
            q4='b',
            q5=par['p_pct'],
            q6=False,
            q7='final',
            q8='una',
        )
        explicaciones = dict(
            q1='Pagas un impuesto del 30% sobre 1.000 ECU, es decir, 300 ECU: te quedan 700.',
            q2='Si no te inspeccionan, no pagas nada: te quedas con los 1.000 ECU.',
            q3=(
                f'Devuelves el impuesto que no pagaste (300 ECU) y además una multa de {par["f_txt"]} veces '
                f'ese impuesto ({par["multa_evadir_todo"]} ECU): 1.000 − 300 − {par["multa_evadir_todo"]} = '
                f'{par["queda_evadir_todo_txt"]} ECU.'
            ),
            q4='Si te inspeccionan, pagas el impuesto que dejaste de pagar y, además, la multa.',
            q5=f'La probabilidad de inspección es del {par["p_pct"]}% en todas las rondas.',
            q6='Es falso: la probabilidad es la misma declares lo que declares.',
            q7='Solo sabrás si te han inspeccionado al final del experimento.',
            q8='Se paga una sola ronda, elegida al azar, y se le suman 2.600 ECU.',
        )
        def correcta(k, v):
            if k in ('q1', 'q2', 'q3'):
                return a_numero(values[k]) == v
            if k == 'q5':
                n = a_numero(values[k])
                return n is not None and (n == v or n * 100 == v)  # admite 40 o 0,4
            return values[k] == v

        errores = {k: explicaciones[k] for k, v in correctas.items() if not correcta(k, v)}
        if not errores:
            return
        player.intentos_control += 1
        if player.intentos_control >= 3:
            # Protocolo, paso 3: participa igualmente, pero queda identificado.
            player.fallo_control = True
            return
        if player.intentos_control == 2:
            return {
                k: v + ' (Levanta la mano: el experimentador se acercará a explicártelo.)'
                for k, v in errores.items()
            }
        return errores


class Tarea(Page):
    form_model = 'player'
    form_fields = ['tiempo_tarea']

    @staticmethod
    def is_displayed(player: Player):
        return en_juego(player)

    @staticmethod
    def vars_for_template(player: Player):
        rnd = random.Random(f'{player.participant.code}-{player.round_number}')
        iniciales = [rnd.choice([v for v in range(0, 101) if abs(v - 50) > 15]) for _ in range(C.NUM_DESLIZADORES)]
        return dict(
            practica=es_practica(player),
            ronda=player.round_number if es_practica(player) else ronda_mostrada(player),
            deslizadores=list(enumerate(iniciales, start=1)),
            demo_rapida=player.session.config.get('demo_rapida', False),
        )


class Declaracion(Page):
    form_model = 'player'
    form_fields = ['declarado']

    @staticmethod
    def is_displayed(player: Player):
        return en_juego(player)

    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            practica=es_practica(player),
            ronda=player.round_number if es_practica(player) else ronda_mostrada(player),
            **parametros(player),
        )

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        if player.round_number == 1:
            player.inspeccionado = False  # práctica 1: sin inspección
        elif player.round_number == 2:
            player.inspeccionado = True  # práctica 2: ejemplo de inspección
        else:
            player.inspeccionado = random.random() < player.session.config['prob_inspeccion']
        calcular_ganancia(player)


class ResultadoPractica(Page):
    @staticmethod
    def is_displayed(player: Player):
        return es_practica(player)

    @staticmethod
    def vars_for_template(player: Player):
        return dict(
            renta=fmt(C.RENTA),
            declarado=fmt(player.declarado),
            impuesto=fmt(player.impuesto_pagado),
            multa=fmt(player.multa_pagada),
            ganancia=fmt(player.ganancia),
            evadido=fmt(C.TIPO * (C.RENTA - player.declarado)),
            declaro_todo=player.declarado == C.RENTA,
        )


class EmpiezaExperimento(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == C.RONDAS_PRACTICA


class CuestionarioRiesgo(Page):
    form_model = 'player'
    form_fields = ['riesgo']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == ultima_ronda(player)


class CuestionarioLoterias(Page):
    form_model = 'player'
    form_fields = ['lot1', 'lot2', 'lot3', 'lot4', 'lot5', 'lot6']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == ultima_ronda(player)

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        respuestas = [player.lot1, player.lot2, player.lot3, player.lot4, player.lot5, player.lot6]
        player.loterias_rechazadas = sum(1 for r in respuestas if not r)


class CuestionarioDatos(Page):
    form_model = 'player'
    form_fields = ['edad', 'sexo', 'titulacion', 'curso']

    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == ultima_ronda(player)

    @staticmethod
    def before_next_page(player: Player, timeout_happened):
        # Se elige al azar una de las 20 rondas pagadas.
        pagadas = player.in_rounds(C.RONDAS_PRACTICA + 1, ultima_ronda(player))
        elegida = random.choice(pagadas)
        player.ronda_pagada = elegida.round_number - C.RONDAS_PRACTICA
        elegida.payoff = elegida.ganancia + C.DOTACION


class Resultados(Page):
    @staticmethod
    def is_displayed(player: Player):
        return player.round_number == ultima_ronda(player)

    @staticmethod
    def vars_for_template(player: Player):
        pagadas = player.in_rounds(C.RONDAS_PRACTICA + 1, ultima_ronda(player))
        filas = [
            dict(
                ronda=p.round_number - C.RONDAS_PRACTICA,
                declarado=fmt(p.declarado),
                inspeccion='Sí' if p.inspeccionado else 'No',
                ganancia=fmt(p.ganancia),
                elegida=(p.round_number - C.RONDAS_PRACTICA) == player.ronda_pagada,
            )
            for p in pagadas
        ]
        elegida = pagadas[player.ronda_pagada - 1]
        euros_ronda = (elegida.ganancia + C.DOTACION) / 200
        total = euros_ronda + player.session.config['participation_fee']
        return dict(
            filas=filas,
            num_rondas=len(pagadas),
            ganancia_elegida=fmt(elegida.ganancia),
            suma=fmt(elegida.ganancia + C.DOTACION),
            euros_ronda=f'{euros_ronda:.2f}'.replace('.', ','),
            total=f'{total:.2f}'.replace('.', ','),
        )


page_sequence = [
    Instrucciones,
    PreguntasControl,
    Tarea,
    Declaracion,
    ResultadoPractica,
    EmpiezaExperimento,
    CuestionarioRiesgo,
    CuestionarioLoterias,
    CuestionarioDatos,
    Resultados,
]
