# 30 Doradus · Trasferimento della sottrazione del continuo dall'anello all'apertura

Si riproduce byte per byte il rapporto delle due aperture selezionate in base alla copertura. Per ognuna, si mantengono le due tessere e i due scenari di convoluzione precedenti. Si stimano una costante e una correzione lineare in r su tre quadranti dell'anello. Il quarto quadrante e tutta l'apertura restano esclusi dalla stima. Si lascia una fascia di 0,75″ da entrambi gli assi dei quadranti. Tutti i 32 casi soddisfano le soglie di supporto fissate.

| Ricostruzione | Errore assoluto mediano del contrasto in DN, fisso → costante → costante e r | RMS mediana nel quadrante escluso in DN, stesso ordine |
| --- | ---: | ---: |
| N662 − r | 31,09 → 31,09 → 29,37 | 257,94 → 55,26 → 55,43 |
| Equazione 6, N673 60 s | 11,88 → 11,88 → 16,22 | 84,98 → 26,22 → 28,81 |
| Equazione 6, N673 400 s | 11,92 → 11,92 → 16,35 | 84,98 → 26,43 → 28,63 |

La costante riduce il disaccordo puntuale nell'anello e si cancella nel contrasto. La correzione in r peggiora l'errore mediano del contrasto dell'equazione 6 e migliora solo 12 casi su 32 per ciascuna durata N673. Tutte le varianti riproducono il segno del prodotto pubblicato sui supporti ristretti. Il segno del contrasto pubblicato cambia in alcuni casi al variare del quadrante dell'anello. Il rapporto conserva questi casi e i coefficienti stimati.

Le due aperture condividono tessere e pose. I punti ricampionati possono essere correlati. Il risultato riguarda i prodotti della riduzione DeMCELS e lascia aperte la PSF comune e la calibrazione del diffuso. 30 Doradus fornisce un confronto distinto da M8 con filtri e immagini diversi. Nessuna prova PixInsight è stata eseguita.

Per riprodurre usare verifica.py con le directory Astropy/NumPy e SciPy, la radice dell'archivio e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256. [Rapporto delle aperture e dell'equazione 6](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/e1bbb91f3ad9e3fc7fbcb3b6a99caa5f5ac90e72/docs/project/bkl046-30dor-nuove-aperture-continuo-20261207/riscontro.json)
