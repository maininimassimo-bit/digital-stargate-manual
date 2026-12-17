# BKL-046 | Propagazione lineare della covarianza Drizzle in Orione

Il controllo usa la prima sorgente idonea di ciascuna coppia di pose, secondo l'ordine del campione fotometrico congelato prima della stima della covarianza. Per le due sorgenti si mantengono le due scale, i due pixfrac, i raggi 0,10″ e 0,25″, il supporto DQ e il fondo sullo stesso anello della prova precedente. [Stima Monte Carlo sull'intero campione](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/399f7a9d88595be3ebdcc55de605fd5532c3bd70)

Il motore proietta 17.044 immagini con un solo pixel di ingresso non nullo, pesato con la sua deviazione standard ERR. La somma dei quadrati delle risposte fornisce la varianza d'uscita a partire dagli ERR indipendenti. La deviazione standard completa si ottiene applicando i coefficienti dell'apertura e del fondo prima della somma dei quadrati. Il calcolo diagonale applica gli stessi coefficienti alle sole varianze dei pixel di uscita. Una proiezione a più pixel verifica la sovrapposizione con uno scarto relativo L2 inferiore a 1,0 × 10⁻⁷ nel motore Float32.

| Scala | Configurazioni | Rapporto fra deviazione completa e diagonale | Massimo scarto relativo della stima Monte Carlo |
| --- | ---: | ---: | ---: |
| 0,025″/pixel | 8 | 2,048–2,326 | 8,39% |
| 0,05″/pixel | 8 | 1,104–1,460 | 7,82% |

Su questo sottoinsieme il calcolo lineare conferma l'aumento dell'incertezza in tutte le configurazioni, eliminando l'errore di campionamento Monte Carlo. La propagazione assume ERR indipendenti in ingresso e non stima la loro covarianza fisica. Rimangono aperti il confronto nativo e la generalizzazione a più campi.

Riproduzione con `python -I -S -B misura.py MONTE_CARLO TRANSFER_ORIONE BASE_ORIONE METODO_N11B ARCHIVIO RUNTIME_ASTROPY RUNTIME_DRIZZLE RUNTIME_SCIPY OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.