# BKL-046 · NGC 104 · Fit delle ali dei nuclei saturi

Sulle 64 stelle con saturazione DQ 256 in entrambe le visite GO-9433 si confronta il fit ePSF F606W pre-SM4 nelle ali con la fotometria ad apertura comprendente la scia di carica. Il registro delle aperture v762 è riprodotto integralmente prima del confronto. Le ampiezze ottenute sulle pose da 10 s e 340 s sono corrette con il valore PAM al centro e normalizzate per durata. Le due esposizioni usano gli stessi offset interi con DQ zero, a distanza maggiore di 3 e non superiore a 6 pixel dal centro arrotondato. Si adattano ampiezza e fondo costante con centro fissato dalla registrazione oppure libero nel fit ePSF.

| Visita e fit | Coppie valide / candidate | P90 assoluto dello scarto, ali | P90 assoluto, apertura sulle stesse stelle |
| --- | ---: | ---: | ---: |
| 01, centro fisso | 63/64 | 15,27% | 1,68% |
| 95, centro fisso | 64/64 | 20,53% | 1,78% |
| 01, centro libero | 62/64 | 22,61% | 1,71% |
| 95, centro libero | 62/64 | 21,74% | 1,79% |

Ci sono almeno 79 pixel comuni nelle ali. La variante libera non recupera la ripetibilità dell'apertura. L'esito riguarda questo modello, questo intervallo radiale e i nuclei selezionati con scia di carica già misurabile. Il confronto non usa un riferimento di flusso assoluto e non qualifica i casi con saturazione A/D. Nessuna prova PixInsight e nessuna chiusura scientifica.

Per riprodurre, passare a verifica.py flux-aperture.py e flux-ledger.json v762, compare_epsf.py, il FITS ePSF pre-SM4, la directory FITS v756, short-matches.json v757, una directory temporanea, le dipendenze Python, la directory PAM v759 e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. I due rapporti osservati coincidono byte per byte.
