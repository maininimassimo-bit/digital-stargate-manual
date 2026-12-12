# BKL-046 · DeMCELS prima e dopo la sottrazione del continuo

Le immagini DeMCELS N662 e r sono state aggiunte sul reticolo e sulle maschere dei 44 casi con pose MUSE brevi, WFPC2 e WFC3. Tutti i punti validi restano gli stessi. Il contrasto confronta la media dell'apertura con la mediana o la media dell'anello. La scomposizione lineare con la media è stata verificata sulle immagini pubblicate. [Rilascio DeMCELS](https://datalab.noirlab.edu/data/demcels)

| Tessera | Mediana anello, N662 | Mediana anello, continuo sottratto | Media anello, N662 | Media anello, continuo sottratto |
| --- | ---: | ---: | ---: | ---: |
| T09 | da +131 a +159 DN | da −46 a −21 DN | da +31 a +50 DN | da −110 a −85 DN |
| T08 | da +93 a +251 DN | da −573 a −373 DN | da −223 a −59 DN | da −364 a −172 DN |

In T09 il cambio di segno fra i due prodotti si ripete con entrambi gli stimatori in tutti i casi. In T08 il prodotto N662 è già negativo con la media dell'anello. La differenza fra i prodotti ha contrasto positivo in entrambe le tessere, con entrambi gli stimatori. La banda r ha contrasto positivo e contiene anche emissione di riga.

La differenza fra prodotti pubblicati include gli effetti della riduzione. Il confronto non assegna il cambio di segno al solo continuo fisico e non qualifica una correzione PSF. I casi riusano immagini e una sola posizione. Nessuna prova PixInsight.

Per riprodurre usare confronta.py con una cartella di uscita, il runtime Python con NumPy e Astropy, la cartella dei pacchetti SciPy e la radice dell'archivio coordinatore.
