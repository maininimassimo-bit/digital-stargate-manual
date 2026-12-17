# BKL-046 · NGC 1850 · rapporto diretto F673N/F502N v693

Si elimina F656N usando direttamente F673N/F502N. Nella serie MUSE si sottrae la media logaritmica dei cinque controlli per ogni banda, visita e modello. L'identità fra il logaritmo del rapporto diretto e la differenza dei due colori con denominatore F656N è verificata numericamente.

| Visita MUSE rispetto al 2021-02-06 | F673N/F502N differenziale |
| --- | ---: |
| 2019-01-14, quattro modelli con fondo piano | −8,20% … −3,25% |
| 2019-01-14, fondo quadratico | +6,99% |
| 2020-11-21, tutti e cinque i modelli | −4,03% … −1,64% |

La visita 2020 conserva il segno dopo la cancellazione di F656N. Per la visita 2019 il segno dipende dalla modellazione del fondo, che cambia soprattutto la misura in F502N. Gli intervalli descrivono le configurazioni e non intervalli di confidenza.

## Confronto tra strumenti

Per la coppia 4661271076597871488 / 4661271072268077952 si divide il colore F673N/F502N della prima stella per quello della seconda. Si accoppiano gli stessi scenari HST di padding e rumore e gli stessi modelli MUSE.

| Fonte | Doppio rapporto F673N/F502N | HST rispetto a MUSE |
| --- | ---: | ---: |
| HST corretto | 1,1391–1,1430 | |
| MUSE, visita 2021-02-06 | 1,1709–1,2127 | −6,07% … −2,38% |
| MUSE, cubo combinato | 1,1777–1,2043 | −5,41% … −2,94% |
| Gaia XP | 1,1996 | |

F656N non è necessario affinché si osservi il disaccordo HST–MUSE su questa coppia. Ciò non identifica lo strumento responsabile, la causa del residuo o la variabilità intrinseca.

## Corrispondenza pubblicata

Il catalogo fotometrico Kamann et al. associa Gaia EDR3 4661271076597871488 alla sorgente 617, con separazione riportata di 0,001″, contrassegno di disponibilità spettrale e F656N 17,266 ± 0,011 mag. L'interrogazione dell'elenco separato degli spettri non ha restituito una riga utilizzabile nel tentativo all'archivio. L'identità fotometrica è confermata, mentre non si usa uno spettro pubblicato né si assegna una classe di variabilità. [Catalogo CDS](https://tapvizier.u-strasbg.fr/viz-bin/VizieR-3?-source=J%2FMNRAS%2F518%2F1505) · [Kamann et al.](https://academic.oup.com/mnras/article/518/1/1505/6795941)

## Riproduzione

Passare a senza-f656n.py la radice dell'archivio BKL-046 e la directory v693. L'ingresso catalogo-kamann.tsv è conservato su H:. È stato interrogato J/MNRAS/518/1505/ngc1850 con centro 77.16855186683 −68.76546284541, raggio 2,5″ e tutte le colonne. Lo script verifica le impronte del TSV e delle evidenze v684, v685, v687 e v689. Due esecuzioni hanno prodotto JSON identici. Nessuna chiusura scientifica BKL-046.
