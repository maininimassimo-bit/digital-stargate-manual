# BKL-046 — trasferimento 2D tra immagini N662 brevi e lunghe

Per ciascuna coppia DeMCELS, la differenza di covarianza gaussiana fra le immagini lunghe e brevi e la traslazione sono state stimate dalle stelle Gaia appaiate. La loro mediana fissa il kernel e la traslazione prima di leggere il profilo nebuloso. Le WCS delle due immagini sono state confrontate sugli stessi punti e il supporto di convoluzione è contenuto nel ritaglio. Si usano gli stessi criteri e la stessa traslazione per il confronto senza allargamento e per quello con il kernel stellare.

Per ciascuna previsione, ampiezza e fondo sono adattati sui pixel entro 1,5″ dal centro. L'errore nel disco esterno da 1,5″ a 3,5″ è calcolato su pixel tenuti fuori dal fit ed è riportato come RMS rispetto al picco dell'immagine lunga nel nucleo.

| Sorgente | Tessera | RMS nelle ali senza allargamento | RMS nelle ali con kernel stellare |
|---|---|---:|---:|
| SMP16 | LMC_c32_T16 | 15,91% | 1,24% |
| SMP16 | LMC_c36_T01 | 10,62% | 0,77% |
| SMP31 | LMC_c35_T15 | 26,57% | 23,03% |
| SMP34 | LMC_c36_T11 | 14,77% | 1,41% |
| SMP34 | LMC_c36_T12 | 14,75% | 1,42% |
| SMP71 | LMC_c43_T12 | 10,02% | 4,78% |

L'RMS diminuisce in tutte e sei le coppie. Il segno del miglioramento si conserva anche nelle 51 ripetizioni ottenute omettendo una stella alla volta nella rispettiva tessera. Per SMP31 il residuo resta al 23,03% del picco. I dati non identificano la causa del residuo e i pixel della stessa nebulosa non costituiscono campi indipendenti. La qualifica generale del trasferimento fisico rimane aperta.

Il risultato delle due esecuzioni ha SHA-256 48caea4355f3c7e2eef694df428181241e9df55bb1eb8c65bb3eed53adb78208. La prova sintetica ha verificato la normalizzazione del kernel, la covarianza incrociata e il rifiuto di una covarianza con autovalore negativo. Gli script usano NumPy, Astropy e SciPy. I FITS e i dati Gaia rimangono in custodia su H:. [Manifesto dei dati e misure stellari](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/5272d9d10fd1944cf9119647f885a5a75f12d7c7)
