# BKL-046 · Riscontro F656N con ritaglio Gaia e flag reali

Quattro immagini HST UVIS2 di 30 Doradus forniscono due confronti appaiati. I ritagli, l'anello e la ricerca del centro usano la posizione Gaia. Il fit non usa intensità o ERR dei pixel segnalati come caldi. Lo spettro dei modelli comprende Gauss e Moffat con forma stimata sui soli ritagli integri del blocco di addestramento. Confronti e zero point usano blocchi distinti. La prova applica il protocollo congelato prima delle misure e produce lo stesso JSON in due esecuzioni su DSG-Shared.

| Coppia | Stelle integre di addestramento | Stelle integre per zero point | Solo prima posa mascherata | Solo seconda posa mascherata | Entrambe mascherate |
| --- | ---: | ---: | ---: | ---: | ---: |
| ib6wd2btq / ib6wd3fdq | 57 | 115 | 12 | 4 | 2 |
| ib6wd5gdq / ib6wd7hdq | 55 | 106 | 5 | 5 | 2 |

I conteggi delle categorie mascherate coincidono nei due modelli. Nessuna categoria mascherata raggiunge 20 stelle per coppia. Nelle quattro combinazioni di coppia e modello la frazione nominale nelle sorgenti integre varia da 54/94 a 69/101. Gli intervalli hanno valore diagnostico perché il calcolo usa il centro selezionato e il profilo fissato e non propaga la loro incertezza. I confronti sono rapporti di flusso osservati.

I controlli su una matrice sintetica confermano che alterare i valori SCI ed ERR del pixel caldo lascia identico l'ingresso del fit, mentre la saturazione e un pixel non finito senza flag vengono respinti. La prova lascia aperta la qualifica del recupero con reali pixel caldi. NGC 6440 resta fuori campione.
