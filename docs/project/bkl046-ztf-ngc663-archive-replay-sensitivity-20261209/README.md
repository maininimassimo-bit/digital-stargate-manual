# BKL-046 | Replica da archivio e sensibilità NGC 663

La replica ha verificato cinque coppie di archivi H: e K: e ricostruito i dodici FITS mediante le impronte del manifest. Il fit è stato eseguito sui file estratti, senza usare i FITS della cartella di lavoro. Il JSON risultante coincide con l'originale pubblicato.

Nelle sei coppie a separazione 2–3″, la mediana dello scarto totale rispetto alla PSF nominale resta favorevole a larghezza 0,90 con entrambi i donatori, togliendo una visita oppure una coppia alla volta. Tre singole visite su quattro mostrano un miglioramento con ciascun donatore. A 1,10 il peggioramento della fascia stretta resta presente in tutte le omissioni.

| Donatore a larghezza 0,90 | Tutte le visite | Intervallo omettendo una visita | Intervallo omettendo una coppia |
| --- | ---: | ---: | ---: |
| Cigno | −0,00804 | [−0,01363, −0,00191] | [−0,00915, −0,00693] |
| Orione | −0,01814 | [−0,02940, −0,00299] | [−0,01832, −0,01795] |

Valori in magnitudini. Sull'intero campione delle 67 coppie, la mediana a 0,90 resta positiva dopo ogni omissione di coppia. Omettendo una visita, il valore può avvicinarsi a zero oppure cambiare segno per il donatore Orione. Il risultato si riferisce ai dati e alle calibrazioni congelati, con gli stessi oggetti ripetuti nelle visite. Le omissioni non offrono una stima di confidenza o una prova nativa.

Per riprodurre, impostare `OPENBLAS_NUM_THREADS=1`. Con Python `-I -S -B`, passare a `replica-archivi.py` le cartelle dei due archivi, il runtime scientifico e un percorso di uscita assente. Passare a `sensibilita.py` il rapporto fotometrico congelato, il JSON della coorte e un nuovo output. [Rapporto fotometrico](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b803215ab17897f324525b592510c09d9b7bccd2) · [Coorte congelata](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/96df8121affe0994e796f4183b865bb3a10e7344)
