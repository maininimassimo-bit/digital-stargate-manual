# BKL-046 — Covarianza da ricampionamento WCS nelle aperture UVIS

La prova usa le WCS, le maschere DQ256 e i valori ERR archiviati delle pose lunghe di Omega Centauri e NGC 2808. Propaga un rumore ipotizzato indipendente all'ingresso attraverso l'interpolazione bilineare, poi confronta la deviazione standard completa con quella ottenuta sommando solo la varianza di ogni pixel ricampionato. La statistica è la differenza fra due somme d'apertura con fondo compensato, tenendo conto dei tempi di esposizione.

| Campo | Raggio in pixel | Misurabili su 144 | Mediana del rapporto fra deviazioni standard completa e diagonale |
| --- | ---: | ---: | ---: |
| Omega Centauri | 3 | 53 | 1,107 |
| Omega Centauri | 5 | 51 | 1,119 |
| Omega Centauri | 9 | 45 | 1,117 |
| NGC 2808 | 3 | 91 | 1,147 |
| NGC 2808 | 5 | 102 | 1,131 |
| NGC 2808 | 9 | 116 | 1,171 |

Nei 458 casi misurabili su 864, la deviazione standard completa supera quella diagonale dal 7,3% al 26,2%. Gli altri 406 casi mantengono il motivo di esclusione per supporto insufficiente. Il controllo senza ricampionamento dà la stessa varianza con i due calcoli. Sei controlli Monte Carlo di 16.384 estrazioni indipendenti confermano la propagazione a meno del 4% sulla varianza.

Il risultato usa geometrie e valori ERR reali, con indipendenza e varianze d'ingresso imposte dal modello. Non stima la covarianza empirica del rivelatore, non esegue AstroDrizzle o PixInsight e non qualifica l'intero processo. Zero chiusure scientifiche.
