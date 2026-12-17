# BKL-046 MARS/ZTF v9 — revisione della diagnostica M20

Il criterio richiede un solo avvio della ricerca MARS seguito da una sola riga diagnostica per assenza di dati di riferimento nel filtro R. Conserva l'offset e l'impronta dei byte originali della riga, anche se la console include timestamp o marcatori. Un altro filtro, dati parziali, mosaico, errori di file, trasformazione o astrometria e righe duplicate lasciano la diagnosi inconcludente.

L'estratto può essere qualificato solo con la firma di un revisore indipendente. La firma vincola anche le impronte del FITS, del modulo MGC e del controllo geometrico del piano. Il verificatore terminale continua a richiedere tentativo avvenuto, file di prima e dopo identici su oggetti distinti, assenza di modello e di pubblicazione del trattamento.

Il collaudo ha usato console sintetiche e una chiave Ed25519 effimera. Il caso nominale ha prodotto un riscontro pronto per revisione. Nove console difformi, un estratto alterato, una mancata firma e un modello inatteso hanno mantenuto lo stato non qualificato. Il formato effettivo della console di PixInsight e l'identità di produzione del revisore vanno confermati nella prova ammessa. Nessun avvio o chiusura scientifica.
