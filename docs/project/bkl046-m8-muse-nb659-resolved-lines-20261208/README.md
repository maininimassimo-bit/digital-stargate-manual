# M8 · Hα e [N II] risolti con MUSE e ripiegati nella risposta NB659

Tre ritagli pubblici MUSE di NGC 6523 coprono 6500–6650 Å. I FITS conservano DATA, STAT e WCS. Il rapporto associa i centri dei campioni all'estensione 23 di OmegaCAM, CCD #79 dell'esposizione NB659, che ricade nel segmento B secondo la tabella 2 di Drew et al. Sono stati misurati 148, 137 e 118 riquadri di 4″ nei tre puntamenti. Si associano ai riquadri i livelli di qualità, il flusso di ciascuna riga e le loro coordinate. Eventuali zone di sovrapposizione fra puntamenti non sono trattate come campioni indipendenti.

La frazione mediana di segnale di riga NB659 attribuibile a [N II] è 45,5%, 46,8% e 60,3% nei tre puntamenti. Con il controllo sul doppietto 6583/6548 tra 2,7 e 3,4 e maggiore SNR diagonale in Hα, rimangono 135, 132 e 39 riquadri, con mediane rispettivamente 47,7%, 47,0% e 67,4%. La varianza diagonale viene usata per lo screening delle righe, senza stimare la covarianza dei cubi ricampionati.

Per la curva media misurata del segmento B e il modello di continuo Fλ piatto, la sottrazione di r scalato al continuo rimuove una mediana di circa 8,08% del segnale di riga NB659. Includere il doppietto misurato cambia questa frazione di circa 0,74–1,02% in termini relativi fra le mediane dei tre puntamenti, pur cambiando sensibilmente la composizione del segnale. Il ventaglio di modelli con le traslazioni del segmento B da −6,5 a +10,7 Å e le pendenze Fλ −2, 0 e +2 produce 7,17–10,40%. Le curve di laboratorio, la ponderazione fotonica e i modelli di continuo determinano questa previsione. La risposta locale effettiva sui dati acquisiti nel 2012 e rilasciati nel 2015, il continuo di tutta la banda r, la fotometria assoluta e il confronto sul resto di M8 restano da qualificare.

I due rapporti sono stati riprodotti su DSG-Shared. I ritagli SODA sono conservati negli archivi H e K con i descrittori DataLink e le impronte nel codice. Per riprodurre usare `misura.py <FITS-MUSE> <FITS-VPHAS> <riscontro.json>` e poi `controlla-doppietto.py <doppietto.json>`, con il rapporto principale accanto agli script e percorsi nuovi. Nessuna prova PixInsight.

- [ESO DataLink e SODA](https://www.eso.org/cms/eso-data/programmatic-access.html)
- [Drew et al., tabella 2 e figura 9](https://www.vphasplus.org/vphas-def-rev.pdf#page=10)
- [Esempio del rapporto atomico per il doppietto di [N II]](https://doi.org/10.1051/0004-6361/200810841)
