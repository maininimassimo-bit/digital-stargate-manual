# BKL-046 ? Verifica prospettica del residuo fotometrico su CCD 2

Tutte le otto coppie congelate hanno almeno 12 stelle ammissibili sul CCD 2 e presentano una mediana negativa. Il test esatto unilaterale fissato prima delle misure restituisce p = 1/256 = 0,00390625 sotto l'ipotesi nulla di segni indipendenti equiprobabili per coppia. Le otto coppie appartengono a otto notti e non riusano pose o famiglie di campo del campione di partenza.

| Campo | Stelle CCD 2 | Residuo mediano con segno | Entro 1 sigma | Entro 2 sigma |
|---|---:|---:|---:|---:|
| 7072 | 47 | -3,81% | 11 | 44 |
| 7165 | 24 | -2,85% | 12 | 24 |
| 0060 | 12 | -2,88% | 5 | 11 |
| 0429 | 50 | -3,92% | 10 | 46 |
| 1292 | 17 | -1,34% | 11 | 17 |
| 2310 | 40 | -3,91% | 8 | 33 |
| 2780 | 47 | -3,26% | 17 | 45 |
| 2691 | 23 | -1,12% | 23 | 23 |

Tra le 260 stelle del CCD 2, 246 hanno un residuo negativo e 243 rientrano entro due sigma. Su tutti i CCD rientrano entro due sigma 1.201 stelle su 1.306. Il voto del test appartiene alle coppie. Il conteggio per stelle descrive il campione.

La misura conserva la selezione Gaia e il coefficiente 2013 congelato. La scala della coppia e' stimata su CCD diversi dal CCD valutato. L'esito replica il segno nel dominio osservato, con geometria puntamento/offset, ordine delle pose, correzioni e strumento condivisi. Le misure non isolano quale di questi fattori generi il residuo. Per la diagnosi, la successiva prova deve distinguere il CCD della posa di riferimento dal CCD della posa associata, l'ordine delle pose e la posizione sul piano focale. Il replay nativo dei 562 casi congelati rimane distinto. NOISE_FLUX/3 resta aperto.

La verifica indipendente ricostruisce le mediane dai flussi e enumera tutti i 256 esiti possibili dei segni. Una seconda esecuzione riproduce byte per byte misure e riepilogo. Dati Gaia elaborati da Gaia DPAC e distribuiti da Gaia@AIP. [Gaia DR3](https://gaia.aip.de/metadata/gaiadr3/gaia_source/) e [IGAPS](https://www.star.ucl.ac.uk/IGAPS/images/).
