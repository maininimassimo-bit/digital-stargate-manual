# BKL-046 | Contrasto e flusso totale con PSF da stelle donatrici

Si riproducono i fit congelati a due componenti e si conserva anche il coefficiente del membro brillante. Tolto il nuovo campo, il rapporto del fit coincide con quello già pubblicato. I residui nominali rispetto a PS1 e i residui precedenti del membro debole sono riprodotti. Tutti i 287 timbri con 29 coppie restano ammessi. Il contrasto elimina qualunque zero scalare comune. Per il flusso totale, la somma dei flussi dei due membri usa lo stesso zero isolato per tutte le PSF.

| Separazione | Coppie | Scarto del contrasto, variazione globale / locale | Scarto del totale, variazione globale / locale |
| --- | ---: | ---: | ---: |
| 2–3″ | 7 | +0,0054 / −0,0056 mag | +0,0467 / +0,0488 mag |
| 3–4,5″ | 7 | +0,0037 / +0,0037 mag | +0,0540 / +0,0557 mag |
| 4,5–6″ | 15 | +0,0012 / +0,0013 mag | +0,0583 / +0,0396 mag |

Le variazioni sono appaiate per coppia dopo aver aggregato le visite. Valori positivi indicano maggiore scarto rispetto a PS1. Il totale peggiora in 23/29 coppie per entrambe le selezioni dei donatori. Il contrasto migliora in 12/29 coppie con tutti i donatori e in 14/29 con quelli locali. L'analisi confronta le fotometrie dei cataloghi e mantiene lo zero fissato. Passabanda, epoca, sovrapposizione delle sorgenti e calibrazione residua continuano a limitare l'interpretazione fisica. Nessuna prova nativa.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando M20-Coppie-PS1-PSF-Donatori, M20-Coppie-PS1-Donatori-Endpoint, M20-Coppie-PS1-Contrasto-Fotometrico, M20-PSF-Empirica-Riservata, M20-Coppie-PS1-Osservate, Orion-FWHM-Fit-Riservato, M20-Censimento-Regione-Ampia, M20-PSF-Stelle-Reali/fonti, M20-Recupero-IRSA-Alternativo e un percorso JSON assente. [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)
