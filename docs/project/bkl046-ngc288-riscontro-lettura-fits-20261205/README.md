# NGC288 · Sonda candidata per il lettore FITS di PixInsight

La sonda usa 12 FITS originali del pacchetto congelato. I sei piani provengono da un caso misurato e da un caso che recupera la misura quando si azzera il solo bit 4096. Per ciascun piano verifica dimensioni e canali e confronta tutti i campioni. Cerca un orientamento comune e una relazione affine fra valori letti e valori attesi. Registra eventuali piani costanti, residui, errori di lettura e orientamenti ambigui.

Il banco Node ha verificato le impronte dei 12 ingressi e ha riconosciuto una lettura affine diretta e una con inversione verticale. Ha respinto l'orientamento incoerente fra piani, un campione alterato e un piano troncato. Due esecuzioni hanno prodotto lo stesso riscontro. Il lettore era simulato. Il ramo PJSR usa ImageWindow.open, Image.sample e chiusura delle sole finestre ottenute dal lettore, secondo la documentazione installata.

La sonda è conservata su H. Prima dell'uso reale il processo padre deve vincolare le impronte dello script, del piano e dei 12 FITS ed essere ammesso da R4. L'esito del lettore PixInsight e l'applicabilità a tutti i 64 casi restano da verificare.
