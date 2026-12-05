# BKL-046 · Ricevuta Drizzle letta dalla console della finestra vincolata

L'adattatore riusa l'osservatore Sky e il lettore di stato fissati dal launcher Stream34. Verifica l'HWND e il contesto prima e dopo il campione. Richiede che la console sia attestata nel testo accessibile della finestra, che il frame coincida con quello revisionato e che la finestra sia inattiva, priva di immagini e dialoghi. Il marcatore singolo deve coincidere con il digest della ricevuta riletta. Il produttore PJSR chiama console.flush dopo aver scritto il marcatore.

Due esecuzioni con input Sky e API PJSR simulati hanno prodotto lo stesso rapporto, con un'accettazione e otto rifiuti. Il test usa i byte della ricevuta e del marcatore prodotti nel checkpoint precedente. Resta da collegare l'adattatore al launcher e verificarne il comportamento nativo nella VM dopo revisione indipendente e ammissione.
