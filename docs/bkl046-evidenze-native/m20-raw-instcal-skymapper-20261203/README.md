# BKL-046 · M20, RAW e InstCal contro SkyMapper

Confronto sulla griglia TAN già archiviata, con due esposizioni SkyMapper in comune fra centro e periferia e quattro esposizioni DECam. Per ogni zona si usano **gli stessi punti** per RAW e InstCal, dopo WCS, maschere, saturazione e taglio Gaia. La terza esposizione SkyMapper centrale contribuisce solo al vincolo di supporto, come nel confronto precedente. Il RAW usa overscan per riga e guadagno per amplificatore. Restano 311 punti centrali e sei zone periferiche con 10–14 sottotessere appaiate. Due zone del confronto storico non conservano supporto sul CCD RAW N11 selezionato.

| Regione | SkyMapper–RAW, Spearman | SkyMapper–InstCal, Spearman | Variazione appaiata InstCal meno RAW |
| --- | ---: | ---: | ---: |
| Centro, grezzo | +0,994–+0,998 | +0,988–+0,996 | −0,0044–0 |
| Periferia, grezzo | +0,050–+0,705 | +0,018–+0,605 | −0,248–+0,037 |
| Centro, dopo il controllo del fondo | +0,886–+0,964 | +0,846–+0,964 | −0,031–+0,005 |
| Periferia, dopo il controllo del fondo | −0,155–+0,624 | −0,005–+0,690 | −0,132–+0,053 |

Gli intervalli coprono le mediane delle sei zone. La variazione è calcolata prima su ogni coppia di esposizioni, poi riassunta per zona. Il controllo del fondo usa il piano stimato escludendo a turno una colonna. Il codice verifica le impronte delle sorgenti e conserva i risultati per singola coppia e per punto di confronto. Due esecuzioni hanno prodotto lo stesso JSON.

Il disaccordo periferico è presente già nel RAW. InstCal lo accentua in alcune zone, mentre l'effetto sul centro è contenuto. Questo limita l'ipotesi che la sola riduzione InstCal spieghi la perdita di accordo periferica. Restano aperti la comparabilità della PSF, il fondo e il confronto con un'ulteriore serie indipendente. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Eseguire `verifica.py` con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare una directory scrivibile, la directory dei pacchetti Python, il volume delle analisi precedenti e l'archivio coordinatore BKL‑046 su H:.

