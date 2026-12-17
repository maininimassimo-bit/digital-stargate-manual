# BKL-046 — Ripetibilità dei flussi sui FLT ricalibrati di NGC288

CALACS 10.4.1 senza correzione CTE ha riprodotto esattamente i valori SCI ed ERR dei FLT MAST sui quattro chip, per 33.554.432 elementi per estensione. Tutte le 106.290 differenze DQ sono uguali al solo bit 4096. Gli altri bit coincidono. Anche i massimi SCI nelle finestre di due pixel coincidono con tutti i 24 centri già fissati.

Il test applica le mappe PAM e divide i conteggi per il tempo di esposizione. Misura i flussi delle 12 sorgenti nelle due pose da 10 s, conservando i centri interi originali. Richiede il nucleo completo entro tre pixel e almeno il 97% di offset comuni validi nell'apertura. Il fondo viene stimato sia tra 16 e 22 pixel sia tra 20 e 28 pixel.

| Raggio | Misure valide per entrambi i fondi | Entro 5% con entrambi | Scarto assoluto massimo |
|---|---:|---:|---:|
| 3 px | 11/12 | 11/12 | 2,54% |
| 6 px | 11/12 | 11/12 | 1,46% |
| 9 px | 9/12 | 9/12 | 1,42% |
| 12 px | 8/12 | 8/12 | 1,22% |

Il riferimento da 12 pixel è disponibile per otto sorgenti secondo il criterio di ripetibilità relativa adottato. È una misura su due pose e sulla calibrazione FLT verificata. Restano da quantificare gli effetti di CTE, il modello di affollamento e PSF, l'incertezza di flusso e la validazione del recupero sulle pose lunghe sature.

- [STScI — pixel area maps ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/pixel-area-maps)
- [Origine dei FLT CALACS](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e654134436a95db71c8d2f113ca09378f91a7823)
