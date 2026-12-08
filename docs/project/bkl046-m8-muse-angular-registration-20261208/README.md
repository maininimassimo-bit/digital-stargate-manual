# M8 · Spostamenti angolari sui riquadri MUSE esclusi dalla stima

Il confronto rigioca i tre FITS originali. Il primo cubo di ogni coppia è campionato a 13 traslazioni entro 1″, il secondo è campionato sulle coordinate nominali. Per ogni griglia si usa l'intersezione dei campioni validi per tutti gli spostamenti, anche per il riferimento senza correzione. Si conservano i riquadri di partenza con almeno 12 campioni comuni, gli stessi split di addestramento e verifica e tutti i casi rifiutati. I modelli stimano traslazione, guadagno positivo o entrambi usando le sole righe NB659 integrate nei riquadri di addestramento.

| Coppia | Riquadri utilizzati nelle due fasi | Traslazione | Guadagno | Traslazione + guadagno |
| --- | ---: | ---: | ---: | ---: |
| 1 settembre / 30 agosto | 15 / 15 | 1,087 · 0/4 | 1,476 · 0/4 | 2,010 · 0/4 |
| 1 settembre / 31 agosto | 17 / 15 | 0,959 · 2/4 | 0,697 · 4/4 | 0,669 · 4/4 |

I valori sono le mediane dell'RMS delle righe NB659 sui riquadri esclusi rispetto al riferimento senza correzione, seguite dal numero di miglioramenti. La sola traslazione peggiora tutte e quattro le verifiche della prima coppia. Nella seconda il guadagno migliora tutte e quattro, con un ulteriore miglioramento quando si aggiunge la traslazione. Le traslazioni stimate non sono concordi. La terza coppia rimane senza supporto sufficiente. In tutto sono valutabili 8 divisioni su 24.

Il risultato circoscrive la sensibilità a spostamenti e guadagni su questi riquadri. Una correzione astrometrica da applicare, la PSF, la riduzione e la risposta effettiva restano da qualificare. Le fasi riusano lo stesso cielo e le date in tabella identificano i prodotti. Nessuna prova PixInsight.

Riproduzione con Python 3.12 e il runtime NumPy/Astropy fissato. Passare a misura.py runtime, directory dei tre FITS, directory baseline, directory degli split spaziali e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. Le esecuzioni dai FITS su H: e dal pacchetto K: hanno prodotto SHA-256 F3AF6EDF5CE6B0A057D5B3414BFF1ADEF9EDF4F0CD53B1755F00AEABFDBD9B54. Astropy ha segnalato una normalizzazione della grafia dell'unità Å nel WCS.