# BKL-046 · Dipendenze dei sette script installati emersi in v602

L’inventario parte dai sette punti di ingresso già identificati in v602 e legge ricorsivamente le direttive include letterali della copia installata di PixInsight 1.9.6. Il binario e i sette file iniziali sono verificati per impronta. Sono raggiungibili 69 file distinti, di cui 24 nella libreria include e 45 nell’albero degli script. Di questi ultimi, cinque compaiono fra i 368 script indicizzati in v600 e 40 non compaiono. Tutte le direttive letterali osservate si risolvono nelle directory installate. L’analisi segue anche direttive condizionali e conserva i riferimenti per riga. Non esegue il preprocessore o gli script.

| Punto di ingresso | Versione script | File raggiungibili, incluso il punto di ingresso |
| --- | --- | ---: |
| AstrometricRegistration | 1.1.0 | 17 |
| BlindSolver | 1.0.1 | 12 |
| FeatureRegistration | 1.1.0 | 13 |
| FilterGenerator | 1.2.0 | 15 |
| PhotometricAnalysis | 2.0.0 | 18 |
| SkyChartGenerator | 1.0.1 | 31 |
| WBPPLogAnalysis | 1.0.1 | 15 |

## Logica osservata nella sorgente

- AstrometricRegistration usa le soluzioni astrometriche delle immagini di riferimento e bersaglio. Nel ramo di registrazione rifiuta l’assenza del riferimento o di bersagli validi e tratta il riferimento incluso tra i bersagli come trasformazione identità. Il ramo non identità costruisce la mappa attraverso le due soluzioni, campiona sulla geometria di riferimento e rigenera la WCS di uscita preservando i dati osservativi. I punti di verifica sono MetadataOf e RunMatching nel file AstrometricRegistrationEngine.js, alle righe 1661 e 2621 della copia fissata.
- FeatureRegistration inoltra parametri di rilevazione, binning, modello e tolleranza all’oggetto nativo. Restituisce la trasformazione da pixel di riferimento a pixel bersaglio. Nel wrapper, la spline richiede una distorsione disponibile, almeno 16 punti e l’opzione spline abilitata. Un modello restituito dal core diverso da quello richiesto compare nei diagnostici. I punti di verifica sono SetReference, RegisterRaw e Result nel file FeatureRegistrationEngine.js, alle righe 135, 157 e 168.

I controlli comportamentali restano aperti. Per AstrometricRegistration servono casi identità, WCS non valida e trasformazione nota con astrometria di uscita. Per FeatureRegistration servono trasformazioni note, diagnostica del modello effettivo e confronto degli esiti con e senza spline. Lo stesso albero di dipendenze non prova che tutti i rami siano raggiunti. I 40 file sono candidati all’estensione del dominio, senza modifiche alla matrice v600, agli script installati o ai criteri scientifici.

Le due esecuzioni hanno prodotto lo stesso JSON. Passare a verifica.py la radice dell’installazione, scope.json di v602 e script_file.csv dell’indice pubblico. Su GitHub sono pubblicati i percorsi relativi, le impronte e il verificatore, senza copiare il contenuto degli script installati.