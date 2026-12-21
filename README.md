# Experimento sobre evasión fiscal en oTree (demostración)

Versión en oTree del experimento «Probabilidad de inspección frente a cuantía de la multa».

- **Tratamiento A:** probabilidad de inspección del 40 %, multa de 0,5 veces el impuesto evadido.
- **Tratamiento B:** probabilidad de inspección del 5 %, multa de 11 veces el impuesto evadido.
- En ambos, sanción esperada p × (1 + f) = 0,6; renta de 1.000 ECU por ronda; impuesto del 30 %.

## Cómo ejecutarlo

1. Instala Python 3 (https://www.python.org) si no lo tienes.
2. Abre una terminal en esta carpeta e instala oTree:
   `pip install otree`
3. Arranca el servidor:
   `otree devserver`
4. Abre http://localhost:8000 en el navegador, ve a **Demo** y elige «Tratamiento A» o «Tratamiento B».

## Publicarlo en internet (para que otra persona lo abra con un enlace)

El proyecto incluye `render.yaml`, que configura un servidor gratuito en Render:

1. Sube el contenido de esta carpeta a un repositorio de GitHub.
2. En https://render.com, entra con tu cuenta de GitHub y elige **New → Blueprint**.
3. Selecciona el repositorio y pulsa **Apply**. Render instala oTree y arranca el servidor (tarda unos minutos).
4. El enlace para la demostración es `https://<nombre-del-servicio>.onrender.com/demo`.

Con el plan gratuito, el servidor se duerme tras 15 minutos sin visitas y tarda alrededor de un minuto en
despertar; al dormirse se borran los datos de las partidas. Para una demostración no es un problema.

## Desarrollo de la sesión

1. Instrucciones (las mismas del anexo del trabajo, con los valores del tratamiento).
2. Ocho preguntas de control con el protocolo del apartado 7: al primer fallo se muestra la explicación;
   al segundo, se pide levantar la mano; si se vuelve a fallar, el participante sigue pero queda marcado
   (`fallo_control`). El número de intentos fallidos se guarda en `intentos_control`.
3. Dos rondas de práctica: en la primera no hay inspección y en la segunda se muestra un ejemplo de inspección.
4. 20 rondas: tarea de 10 deslizadores → 1.000 ECU → declaración. La inspección se sortea, pero no se muestra.
   No se anuncia el número total de rondas.
5. Cuestionario final: pregunta de riesgo (0–10), seis loterías hipotéticas y datos sociodemográficos.
6. Resultados de las 20 rondas, ronda elegida al azar y pago: (ganancia + 2.600) / 200 + 3 €.

## Datos

Los datos se descargan desde la pestaña **Data** del panel de oTree. Variables por ronda: `declarado`,
`inspeccionado`, `impuesto_pagado`, `multa_pagada`, `ganancia`, `tiempo_tarea`. Variables por participante
(última ronda): `riesgo`, `lot1`–`lot6`, `loterias_rechazadas`, `edad`, `sexo`, `titulacion`, `curso`,
`ronda_pagada`; y en la ronda 1, `intentos_control` y `fallo_control`.

Las rondas 1 y 2 de oTree son las de práctica; las rondas 3 a 22 corresponden a las rondas 1 a 20 del experimento.

## Comprobación automática

`otree test tratamiento_A 5` y `otree test tratamiento_B 5` simulan participantes y comprueban las cuentas.
