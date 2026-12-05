# BKL-046 — Trasferimento del controllo di recupero carica a NGC104

Applichiamo il criterio NGC288 alla sorgente Gaia DR3 4689641598997168000 in NGC104, programma ACS17656 F606W, gain 2. I prodotti FLT e FLC delle due pose da 150 s e delle due da 40 s sono verificati per SHA-256. I quattro centri del controllo precedente sono stati conservati. L'identità Gaia è univoca entro 0,48 pixel e il vicino corrispondente alla soglia di contrasto è oltre 51 pixel.

Il protocollo usa apertura da 12 pixel, fondo su due anelli, supporto minimo 97%, scia DQ 256 connessa e interamente contenuta, assenza di clipping ADC e accordo entro il 5% con entrambe le pose brevi. La scia è lunga sei pixel e contiene undici pixel. Il confronto non ricompone il nucleo. Usa la carica misurata nella scia.

| Posa da 150 s | FLT | FLC |
|---|---|---|
| jfdp02vfq | 439/441 pixel, scarti +2,73% a +3,51% | 436/441 pixel, scarti +1,82% a +2,58% |
| jfdp02vdq | 421/441 pixel, supporto insufficiente | 425/441 pixel, supporto insufficiente |

Per la prima posa l'intersezione dei supporti FLT, FLC e delle pose brevi conserva 429 pixel su 441 (97,28%). Su questo supporto comune, gli scarti passano da +2,66–3,46% in FLT a +1,79–2,56% in FLC. La differenza FLT–FLC è compresa tra −0,96 e −0,85 punti percentuali se calcolata come FLC meno FLT. Il confronto a supporto comune non determina la CTE fisica residua. La seconda posa resta esclusa in entrambe le rappresentazioni.

Il risultato estende il controllo a una sorgente distinta e a un secondo campo dello stesso filtro e strumento. La replica dell'effetto su altri oggetti, scie più estese e filtri resta aperta.

- [Metodo osservato NGC288](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/4c2a4cd490f940fa37e4f04ede496b401dd80b66)
- [Confronto FLT/FLC precedente a raggio 10](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/793bd3a8de5e6b7bfa71832b53b48f8c02cd7273)
