# BKL-046 · Ingressi differenziali congelati per la prova MGC

Il caso usa tre ingressi. Il primo è il FITS DECam originale di Orione già archiviato. Il secondo aggiunge un gradiente analitico liscio. Il terzo aggiunge lo stesso gradiente e due sorgenti gaussiane con sigma di 4 e 192 pixel. Il manifest conserva le impronte di tutti e tre gli ingressi, la geometria, la ricetta e gli errori numerici Float32.

I due derivati hanno 8.376.324 pixel ciascuno. I checksum FITS sono validi, CCD, filtro ed epoca coincidono con l’originale e la separazione su 1.089 coordinate WCS è pari a zero. La seconda generazione, eseguita in memoria, ha riprodotto i due FITS byte per byte. I due nuovi FITS risiedono sull’archivio fisico H:. Su O: e nella PR sono conservati manifest e codice per la rigenerazione.

## Confronti previsti dopo ammissione

1. Conservare calibrazione, inquadratura e impostazioni MGC identiche per i tre ingressi. Archiviare configurazione, impronta, console ed esito di ciascuna esecuzione. Rileggere i prodotti senza normalizzare e verificare prima che orientamento, unità e segno consentano la sottrazione.
2. Sottrarre il modello dell’originale dal modello con gradiente. Confrontare quella differenza con il gradiente iniettato e riportare separatamente offset costante, guadagno proiettato sul gradiente ed errore RMS relativo.
3. Sottrarre l’immagine corretta con gradiente dall’immagine corretta con gradiente e sorgenti. Misurare sulle posizioni congelate le ampiezze recuperate, separando la componente locale planare dal profilo gaussiano. Conservare entrambe le frazioni recuperate e la statistica di sfondo.
4. Registrare un esito indeterminato in caso di scala non verificabile, ingresso difforme, modello assente o ricevuta incompleta. Questi ingressi costituiscono un caso di studio riproducibile, in attesa di revisione. Il manifest non è un descrittore di lancio approvato.

Riproduzione con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare a prepara.py la cartella di uscita, il percorso dei pacchetti, la radice dell’archivio H: e la modalità generate, verify oppure regenerate. Per generare su disco serve una cartella vuota. La modalità regenerate confronta la ricostruzione in memoria con i file esistenti.
