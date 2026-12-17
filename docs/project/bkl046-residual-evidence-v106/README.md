# BKL-046 — Sensibilità della calibrazione IGAPS alla maschera Gaia

Il controllo esclude i riquadri che hanno una sorgente Gaia DR3 con G < 15,5 entro 22 secondi d'arco dal centro. Propaga i moti propri disponibili alla data della posa di riferimento ed esclude le sorgenti brillanti allo stesso modo in addestramento, calibrazione e verifica. Il confronto usa gli stessi riquadri puliti per ricalcolare i punteggi delle due versioni. Le stime senza maschera sono quelle della prova prospettica precedente.

| Campo | Riquadri comuni | Errore trasferito senza / con maschera | Errore locale 7×7 con quattro riquadri senza / con maschera |
|---|---:|---:|---:|
| 7299 | 616 | 74,5% / 70,9% | 18,6% / 18,8% |
| 7585 | 479 | 46,7% / 47,8% | 15,6% / 15,9% |
| 2127 | 197 | 77,2% / 77,6% | 15,8% / 15,9% |
| 3079 | 499 | 97,8% / 93,6% | 16,9% / 16,5% |

Restano 213 riquadri dei 253 del campo di addestramento e 1.791 dei 1.948 riquadri di verifica. La stima locale mantiene il vantaggio sui quattro campi del 2013. La maschera riguarda solo le sorgenti luminose incluse in Gaia. Le misure riusano i riquadri esistenti e le selezioni di calibrazione possono sovrapporsi. Il criterio NOISE_FLUX/3 resta aperto per la verifica su immagini di applicazione, il confronto tra epoche e la prova nativa. Il rendiconto e il file di conoscenza v106 registrano la prova prospettica e la sensibilità Gaia.

L'analisi usa dati della missione ESA Gaia elaborati da Gaia DPAC, distribuiti dal servizio Gaia@AIP del Leibniz-Institut für Astrophysik Potsdam. [Catalogo Gaia DR3](https://gaia.aip.de/metadata/gaiadr3/gaia_source/) · [Servizio TAP](https://gaia.aip.de/tap/)