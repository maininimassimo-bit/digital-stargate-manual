# BKL-046 · Ripetibilità del contrasto DeMCELS nelle tessere sovrapposte di N11

Per N11B e N11E ho confrontato i prodotti con continuo sottratto, N662 e le quattro ricostruzioni della formula 6. Le due tessere di ciascun campo sono campionate sugli stessi punti del cielo e con la stessa esclusione Gaia. Le quattro aperture rilette coincidono con il confronto congelato. Per ciascuna ho misurato anche il contrasto escludendo a turno un quadrante sia dall’apertura sia dall’anello.

| Apertura completa | Contrasto pubblicato, prima tessera | Contrasto pubblicato, seconda tessera |
| --- | ---: | ---: |
| N11B 3″ | −86,27 DN | −93,14 DN |
| N11B 5″ | +43,74 DN | +39,41 DN |
| N11E 3″ | +20,77 DN | +19,37 DN |
| N11E 5″ | +11,69 DN | +10,49 DN |

Il segno del prodotto pubblicato concorda in 19 dei 20 confronti. La discordanza è a N11E, nell’apertura da 3″ dopo l’esclusione del quadrante nord-est, con −1,10 DN e +0,75 DN. Tutte le ricostruzioni della formula 6 riproducono questa discordanza fra le tessere. Nelle aperture complete di N11E, la ricostruzione con r da 8 s dà differenze fra tessere di circa 8–10 DN, contro 1,2–1,4 DN nel prodotto pubblicato. Usando r da 60 s le differenze ricostruite rimangono entro 1,7 DN.

Il test misura la ripetibilità tra prodotti sovrapposti sulle regioni analizzate. I quadranti e le aperture riusano immagini e pixel, e l'indipendenza delle esposizioni di origine non è stata verificata. La dispersione delle differenze nell’anello è riportata per ciascun confronto e non viene convertita in un intervallo di confidenza. Restano da qualificare la calibrazione del flusso e il modello d’incertezza.

Per riprodurre usare `verifica.py` con cartella di uscita, runtime con NumPy e Astropy, cartella contenente SciPy e radice dell'archivio coordinatore. Nessun avvio PixInsight.
