# BKL-046 · Sensibilità del contrasto N11 alle larghezze delle bande DeMCELS

Lo script riproduce le 12 aperture della formula 6. Per cinque combinazioni regione–tessera sono disponibili misure appaiate dei nuclei stellari. Per ciascuna stella, i tre ingressi della formula sono convoluti nei pixel originali con gaussiane che portano le larghezze misurate al massimo osservato per quella stella, da 1,18″ a 1,32″. Si conservano griglia, maschere e supporto finito. Un controllo applica a tutti gli ingressi la stessa sfocatura usata per N662. Le due aperture N11C sono riprodotte e rimangono fuori dalla prova di convoluzione per assenza di stelle qualificate nel campione.

| Immagine r | Immagine N673 | Segni concordi dopo l'adeguamento | Errore mediano, da nativo ad adeguato |
| --- | --- | ---: | ---: |
| 8 s | 60 s | 15/16 | da 1,98 a 2,59 DN |
| 8 s | 800 s | 15/16 | da 1,88 a 2,77 DN |
| 60 s | 60 s | 16/16 | da 0,86 a 3,86 DN |
| 60 s | 800 s | 16/16 | da 0,84 a 3,69 DN |

Il termine nativo indica la griglia delle immagini di archivio. Il segno cambia nelle due varianti N673 per la stessa apertura da 5″ di N11F con r da 8 s. Il contrasto pubblicato di +2,24 DN è ricostruito a circa +2,08 DN prima della convoluzione e tra −1,40 e −1,33 DN dopo. Il controllo a sfocatura uguale produce anch'esso alcuni cambi di segno. Lo scarto massimo della ricostruzione rispetto al proprio valore prima della convoluzione è 10,61 DN.

Il riferimento per l'errore è il prodotto pubblicato alla sua risoluzione originale. Il confronto quantifica la sensibilità a gaussiane basate su misure reali dei nuclei. Le combinazioni riusano immagini e stelle. La PSF del prodotto finale, le ali e il kernel reale restano da qualificare. Nessun avvio PixInsight.

Per riprodurre usare `verifica.py` con cartella di uscita, runtime con NumPy e Astropy, cartella contenente SciPy e radice dell'archivio coordinatore. Il verificatore controlla gli ingressi congelati e riproduce i contrasti precedenti prima di usare i risultati.
