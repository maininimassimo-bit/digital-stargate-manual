# BKL-046 · Console della finestra originale IGAPS

Il lettore riusa il controllo console Primary2048 con impronte fissate e usa l'handle custodito dal supervisore IGAPS per verificare HWND, PID, istante di creazione e sessione. Cerca un solo marcatore esatto nel testo ottenuto dalla stessa finestra. Rilegge il transcript dopo la cattura e prima della chiusura. Un testo cambiato impedisce WM_CLOSE.

Due repliche usano finestre Win32 reali con controlli Edit e titolo identico. Il caso positivo legge la console effettiva del testimone, acquisisce la stessa finestra e ne osserva l'uscita ordinaria. I casi negativi rifiutano un marcatore duplicato, un marcatore presente solo nella finestra estranea e una modifica della console successiva alla cattura. La finestra estranea resta viva durante il controllo.

La firma Ed25519 lega acquisizione, testo ed esito reale del testimone. Sigillo, registro e archivio sono quelli del collaudo. Il provider console esposto da PixInsight resta da verificare sulla build reale dopo l'ammissione. Le immagini e i transcript sono conservati su storage e sono esclusi dalla pubblicazione GitHub. PixInsight non è stato avviato.
