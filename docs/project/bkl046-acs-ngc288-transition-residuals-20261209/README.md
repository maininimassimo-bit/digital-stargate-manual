# BKL-046 | Residui locali nel raccordo di nuclei saturi in NGC288

La replica riusa le misure ACS F606W della ricomposizione con WCS qualificata. Le soluzioni Gaia, il raccordo stimato sulle ali e la somma diretta sono confrontati sui medesimi pixel con la posa breve riservata. La maschera deriva dalla scia full well del rivelatore. Il codice ha riprodotto esattamente il rapporto precedente e ha conservato tutte le esclusioni. [Definizioni DQ di ACS](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-4-calacs-processing-steps)

Nella fascia fino a tre pixel fuori dalla scia, abbiamo contato i massimi stretti del residuo positivo e i minimi stretti del residuo negativo sui loro otto vicini comuni. I conteggi usano una soglia di tre volte la scala robusta dei residui nella corona esterna, comune ai tre metodi. La soglia è un indicatore diagnostico. I picchi residui non attestano nuove sorgenti.

| Metodo rispetto alla somma diretta | Più massimi positivi | Meno massimi positivi | Maggiore frazione di coda negativa |
| --- | ---: | ---: | ---: |
| Raccordo Gaia | 34/40 | 2/40 | 20/40 |
| Raccordo sulle ali | 28/40 | 4/40 | 32/40 |

Nel confronto precedente il raccordo Gaia riduceva il residuo RMS del gradiente al bordo in tutti i 40 casi. Il nuovo controllo mostra che il bordo più regolare può convivere con un maggior numero di picchi residui locali. Dopo aggregazione delle guide e degli anelli, il raccordo Gaia aumenta i massimi in tutte le 11 coppie sorgente–posa, con aumento mediano di due. Le coppie condividono sorgenti, guide e riferimenti. Restano aperti i falsi rilevamenti di sorgenti, il trasferimento a campi indipendenti e la verifica nativa.

Due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre, impostare `OPENBLAS_NUM_THREADS=1` ed eseguire `misura.py` con Python `-I -S -B`, passando la cartella della ricomposizione WCS qualificata, il runtime scientifico e un nuovo output.
