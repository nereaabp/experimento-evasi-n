import random

from otree.api import Bot, Submission, SubmissionMustFail, expect

from . import *


class PlayerBot(Bot):
    def play_round(self):
        cfg = self.session.config
        ultima = C.RONDAS_PRACTICA + cfg.get('rondas_pagadas', C.RONDAS_PAGADAS)
        if self.round_number > ultima:
            return
        if self.round_number == 1:
            yield Instrucciones
            q3 = round(1000 - 300 * (1 + cfg['multa']))
            q3_txt = ('−' if q3 < 0 else '') + f'{abs(q3):,}'.replace(',', '.') + ' ECU'
            correctas = dict(
                q1='700', q2='1.000', q3=q3_txt, q4='b',
                q5=f"{round(cfg['prob_inspeccion'] * 100)}%", q6=False, q7='final', q8='una',
            )
            # Primer intento con un fallo: debe mostrar la explicación.
            yield SubmissionMustFail(PreguntasControl, dict(correctas, q1='1.000'))
            yield PreguntasControl, correctas
            expect(self.player.intentos_control, 1)
            expect(self.player.fallo_control, False)

        yield Tarea, dict(tiempo_tarea=12.3)
        declarado = random.choice([0, 300, 600, 1000])
        yield Declaracion, dict(declarado=declarado)

        # Comprobación de las cuentas
        f = cfg['multa']
        esperado = 1000 - 0.3 * declarado - (0.3 * (1000 - declarado) * (1 + f) if self.player.inspeccionado else 0)
        expect(abs(self.player.ganancia - esperado) < 1e-9, True)

        if self.round_number <= C.RONDAS_PRACTICA:
            expect(self.player.inspeccionado, self.round_number == 2)
            yield ResultadoPractica
        if self.round_number == C.RONDAS_PRACTICA:
            yield EmpiezaExperimento
        if self.round_number == ultima:
            yield CuestionarioRiesgo, dict(riesgo=5)
            yield CuestionarioLoterias, dict(lot1=True, lot2=True, lot3=True, lot4=False, lot5=False, lot6=False)
            expect(self.player.loterias_rechazadas, 3)
            yield CuestionarioDatos, dict(edad=21, sexo='Mujer', titulacion='Economía', curso=4)
            yield Submission(Resultados, check_html=False)
            total = self.participant.payoff_plus_participation_fee()
            expect(3 <= float(total) <= 21, True)
