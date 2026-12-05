# BKL-046 — Conteggi stellari di apertura in immagini WFC3 narrowband

Il protocollo v667 parte dai sei FITS verificati di v666 e dal catalogo Gaia DR3 con indicatore XPcont. Per ogni sorgente sono applicati il moto proprio alla data della posa, il WCS SCI completo del chip 2, l'isolamento nel catalogo, il controllo dei pixel DQ e la verifica del picco. La misura usa raggi di 3 e 5 pixel, un anello di fondo fra 6 e 9 pixel e il rapporto segnale-rumore diagonale come filtro numerico. I tassi sono espressi in elettroni al secondo. [Catalogo Gaia DR3 di VizieR](https://vizier.cds.unistra.fr/local/viz-bin/VizieR-3?-source=I%2F355%2Fgaiadr3)

| Campo | Sorgenti XP nella ricerca | Sorgenti con controlli Gaia nella copertura comune | Misurate in tutti e tre i filtri |
| --- | ---: | ---: | ---: |
| NGC 1850, programma 11923 | 539 | 10 | 3 |
| Omega Centauri, programma 17693 | 708 | 20 | 0 |

In Omega Centauri le pose da 350 secondi respingono per DQ tutte le candidate all'interno di almeno una posa considerata separatamente. Il bit di saturazione nel raggio di 5 pixel è presente in 25, 24 e 22 candidati nei tre filtri. In NGC 1850 le tre sorgenti misurate passano tutte le condizioni dichiarate. I tassi e le misure nei due raggi sono riportati nel riscontro.

Le misure sono fattibilità di apertura. Servono ancora i coefficienti XP individuali, la correzione di apertura, il confronto della risposta all'epoca delle pose, la valutazione CTE dei prodotti FLT e la verifica di contaminanti stellari non catalogati. Il proxy da ERR assume indipendenza e lascia aperta la validazione dell'incertezza. Il test copre una posa per filtro per campo e il chip 2.

I sei FITS, le risposte Gaia e i manifesti sono custoditi sul volume H: fisico. Il client ESA ha restituito HTTP 429 e AIP una pagina HTML. Il replay usa le risposte del mirror VizieR di Harvard con SHA-256 fissato. Le due esecuzioni hanno prodotto lo stesso JSON. Nessuna chiusura scientifica è attribuita a questo incremento.