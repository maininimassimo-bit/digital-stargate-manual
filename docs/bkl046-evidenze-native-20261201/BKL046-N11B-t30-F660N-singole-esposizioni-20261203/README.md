# BKL-046 · Riscontro F660N nei singoli FLC ACS sulla fibra t30

Otto FLC MAST ricalibrati con la stessa versione CALACS sono stati campionati direttamente con il loro WCS. Il test usa la fibra t30 da 1,20″, una corona locale da 1,40″ a 2,10″ e soltanto pixel con DQ zero prima della convoluzione. Il rapporto visita 02 su visita 01 confronta le medie di due esposizioni per visita sulla stessa maschera.

| Banda | Configurazioni con copertura comune accettata | Rapporto nella fibra | Rapporto dopo sottrazione della corona |
|---|---:|---|---|
| F658N | 3 | 1,062–1,064 | 1,080–1,124 |
| F660N | 2 | 1,939–1,943 | 1,859–1,860 |

Con seeing aggiunto da 1″, entrambe le esposizioni F660N di ogni visita concordano sullo scarto. Anche la mediana della corona F660N cresce quasi di un fattore due. Sottrarre la corona riduce lo scarto della sorgente ma lo lascia evidente. Il risultato è presente prima della combinazione HLA. Il vecchio MDRIZSKY è riportato per esposizione in sola lettura e non applicato ai FLC ricalibrati.

Le configurazioni più restrittive sono respinte per copertura insufficiente e rimangono nel JSON. Il controllo riguarda t30 e non attribuisce la causa dello scarto F660N. La calibrazione assoluta e il confronto sul cerchio scientifico restano aperti.

Eseguire verifica.py con una directory nuova, i runtime Astropy/NumPy e SciPy e la radice dell'archivio. I FLC, i mosaici di provenienza e lo spettro di riferimento sono riletti per impronta.