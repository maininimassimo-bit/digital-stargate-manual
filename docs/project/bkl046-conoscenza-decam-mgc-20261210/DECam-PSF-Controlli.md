# BKL‑046 · Controlli di sensibilità e verifica su stelle reali DECam

Nelle iniezioni sintetiche su fondi reali, il massimo P90 dell’escursione tra orientamenti varia tra 0,891 e 1,089 punti percentuali su M83, e tra 0,788 e 1,003 su NGC 1365, escludendo una delle tre esposizioni alla volta. Nella configurazione al massimo del campione completo, il calcolo della sola apertura sul profilo senza fondo dà 0,0142 punti percentuali. L’analisi per omissione descrive questi campioni.

Su 93 ritagli di 31 stelle Gaia in NGC 1291 e NGC 253, l’estensione ellittica del profilo Moffat ha ridotto l’errore sull’intero cerchio in 9 casi, l’ha lasciato invariato in 31 e l’ha aumentato in 53. Nelle ali i conteggi sono rispettivamente 24, 31 e 38. Il confronto verifica ciascuna metà contigua sui pixel esclusi dal fit. Centro, FWHM maggiore e beta provengono dal fit circolare sui pixel di apprendimento.

Il criterio scientifico resta aperto. Il confronto sulle stelle riguarda l’estensione a forma e orientamento a centro e larghezza fissati. La PSF strumentale richiede ancora una misura indipendente e una valutazione delle incertezze. Risultati aggregati e impronte nel [riscontro](DECam-PSF-Controlli-riscontro.json).

## Sensibilità alla stima congiunta di centro e larghezza

Sugli stessi 93 ritagli, il confronto aggiuntivo ristima centro e larghezza anche nel modello circolare, con gli stessi passi di ricerca usati per il modello a forma libera. Beta è comune. L’intero profilo sui pixel di verifica migliora in 1 caso su 54 a NGC 1291 e in 15 su 39 a NGC 253. Resta invariato rispettivamente in 50 e 19 casi e peggiora in 3 e 5. La variazione mediana è zero in entrambi i campi.

Il guadagno osservato dipende dal campo e dai parametri lasciati liberi. La ricerca locale, le esposizioni condivise e l’assenza di una misura strumentale indipendente mantengono aperto il criterio. Le impronte e i risultati aggregati sono nel [riscontro del fit congiunto](DECam-PSF-Fit-Congiunto.json).
