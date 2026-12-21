from os import environ

# Dos tratamientos con la misma sanción esperada: p × (1 + f) = 0,6
SESSION_CONFIGS = [
    dict(
        name='tratamiento_A',
        display_name='Tratamiento A: probabilidad alta (40 %), multa moderada (0,5)',
        app_sequence=['evasion_fiscal'],
        num_demo_participants=1,
        tratamiento='A',
        prob_inspeccion=0.40,
        multa=0.5,
    ),
    dict(
        name='tratamiento_B',
        display_name='Tratamiento B: probabilidad baja (5 %), multa alta (11)',
        app_sequence=['evasion_fiscal'],
        num_demo_participants=1,
        tratamiento='B',
        prob_inspeccion=0.05,
        multa=11,
    ),
]

# 200 ECU = 1 €  ->  1 ECU = 0,005 €. 3 € por participar.
SESSION_CONFIG_DEFAULTS = dict(
    real_world_currency_per_point=0.005,
    participation_fee=3.00,
    doc="Experimento sobre evasión fiscal (Economía Experimental, UJI).",
)

PARTICIPANT_FIELDS = []
SESSION_FIELDS = []

LANGUAGE_CODE = 'es'
REAL_WORLD_CURRENCY_CODE = 'EUR'
USE_POINTS = True
POINTS_CUSTOM_NAME = 'ECU'
POINTS_DECIMAL_PLACES = 1

ADMIN_USERNAME = 'admin'
ADMIN_PASSWORD = environ.get('OTREE_ADMIN_PASSWORD')

DEMO_PAGE_INTRO_HTML = """
<p>Demostración del experimento <b>«Probabilidad de inspección frente a cuantía de la multa»</b>.
Elige un tratamiento para verlo como lo vería un participante.</p>
"""

SECRET_KEY = '7337885574541'
