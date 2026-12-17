# BKL-046 — Attribuzione dei flag nei nuclei brevi ACS10775

Il test rilegge le posizioni esatte dei massimi brevi per tutte le 856 proiezioni classificate con nucleo flaggato. I conteggi di supporto a 3 e 10 pixel coincidono con lo screening originario. Le proiezioni ripetute sulla stessa posizione breve vengono raggruppate per descrivere la dipendenza fra pose lunghe.

| Campo | Proiezioni rifiutate | Posizioni brevi distinte | Solo flag diversi dalla saturazione | Saturazione e altri flag | Proiezioni con copertura a 10 px almeno 97% |
|---|---:|---:|---:|---:|---:|
| NGC6397 | 110 | 62 | 109 | 1 | 75 |
| NGC7078 | 746 | 430 | 734 | 12 | 463 |

Il valore DQ esatto 4096 è il più frequente fra i pixel scartati nel nucleo. È il flag con cui AstroDrizzle segnala pixel respinti come raggi cosmici. Il valore non dimostra da solo la causa fisica di ogni picco. Tutte le 492 posizioni hanno un flag di esclusione anche al massimo locale. La copertura a 10 pixel, considerata da sola, lascerebbe passare 538 proiezioni con un picco flaggato. Le regole del controllo originario restano in vigore. Nessun flusso ricostruito, etichetta di sorgente indipendente, prova nativa o chiusura scientifica.

Serve verificare l'origine di DQ 4096 nei prodotti o cercare una misura breve indipendente. Accorciare l'esposizione affronta il full well, che è osservato soltanto in una minoranza di questi rifiuti. Il rapporto conserva gli istogrammi dei flag, gli offset e le posizioni in coordinate del rivelatore. [Definizione dei flag ACS](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-4-calacs-processing-steps) · [Screening originario](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/c6597f56f6332278c4873761de67c864ee65a647/docs/project/bkl046-acs10775-saturation-short-reference-screen-v1)
