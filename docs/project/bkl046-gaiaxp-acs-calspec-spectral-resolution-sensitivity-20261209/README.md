# BKL-046 | Sensibilità dei rapporti Gaia XP–ACS alla risoluzione spettrale

La prova riproduce byte per byte il confronto Gaia XP, CALSPEC e ACS per GD71 e GD153, con sei pose per sorgente. Convolvendo gli spettri CALSPEC con nuclei gaussiani in log-lunghezza d'onda, misura la sensibilità a cinque poteri risolutivi costanti, R = 22, 40, 55, 78 e 100. Il nucleo è normalizzato sulla densità energetica in log-lunghezza d'onda. Ogni spettro allargato viene riportato sulla stessa griglia Gaia da 2 nm e integrato con le stesse curve ACS all'epoca di ogni posa. Le due griglie computazionali di convoluzione concordano entro la tolleranza predefinita. Il modello non riproduce la risposta specifica di BP/RP, che varia con la lunghezza d'onda. [Calibrazione spettrale Gaia DR3](https://doi.org/10.1051/0004-6361/202243880)

| Sorgente | F658N/F660N CALSPEC sulla griglia Gaia | Gaia XP | CALSPEC allargato R=22 | CALSPEC allargato R=78 |
| --- | ---: | ---: | ---: | ---: |
| GD71 | 2,53734 | 2,63839 | 2,63709 | 2,61502 |
| GD153 | 2,56255 | 2,64475 | 2,63740 | 2,61991 |

Una risoluzione più bassa porta il rapporto stretto verso Gaia XP. A R=78 resta uno scarto di −0,89% per GD71 e −0,94% per GD153. A R=22, il rapporto stretto si avvicina ulteriormente, mentre F658N/F606W supera Gaia del 7,75% e del 5,74%, rispettivamente. Nessuna risoluzione è stata stimata dalle osservazioni. La sensibilità del rapporto stretto all'allargamento non basta per attribuire gli scarti all'effettiva risposta Gaia o per qualificare una calibrazione indipendente.

Il confronto conserva l'apertura ACS di tre pixel e le dipendenze tra ACS e CALSPEC. Restano aperti il modello fisico della diffusione spettrale, la correzione di apertura e la prova nativa con PixInsight.

Riproduzione con `OPENBLAS_NUM_THREADS=1`, `PYTHONPATH` impostato al runtime ACS NumPy/Astropy e `python -S -B misura.py RADICE_PACCHETTI RADICE_H OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.