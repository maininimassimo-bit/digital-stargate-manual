# BKL-046 · Contrasto appaiato con le pose MUSE più brevi

L'analisi mantiene le aperture fissate e le coppie WFC3 già confrontate con WFPC2 e DeMCELS. Il campo C integra i punti in cui non è disponibile il campo A. Le coppie MUSE A818/C003 e A785/C037 permettono di mantenere il requisito del 50% di copertura sia in apertura sia in anello in tutti i 44 casi. La copertura dell'anello raggiunge al massimo il 51,8%.

In tutti i 44 casi le misure sulle immagini hanno contrasto positivo in WFPC2 e WFC3 e negativo nelle due tessere DeMCELS. Il modello MUSE con le sole righe Hα e [N II] e la passabanda nominale N662 dà contrasto positivo in tutti i 132 scenari. Le altre passabande sintetiche danno contrasto positivo nella maggior parte dei casi. In quattro scenari il segno WFC3 sintetico è negativo, mentre i dati WFC3 restano positivi. I casi riusano le stesse immagini e aperture.

Sono state confrontate la scala unitaria tra campi A e C e due correzioni ricavate su metà distinte della sovrapposizione. La mediana C/A è 0,994 per la serie più breve e 0,992 per la serie successiva. Nella verifica fra metà distinte il P90 dello scarto relativo resta 43–54%. La scala comune non è qualificata.

Il calcolo esclude che il solo modello adottato per le righe e le passabande riproduca il segno DeMCELS su questo campione. Restano aperti PSF, continuo, fondo e calibrazione fotometrica. Nessuna prova PixInsight.

Per riprodurre usare confronta.py con una cartella di uscita, il runtime Python con NumPy e Astropy, la cartella dei pacchetti SciPy e la radice dell'archivio coordinatore.
