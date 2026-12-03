# IC 1805 · errore della guida su pixel esclusi dal fit

Il controllo usa due esperimenti congelati. Nel primo le immagini derivano dallo stesso mosaico. Nel secondo provengono da due acquisizioni IGAPS distinte, con proiezione su griglia WCS comune e scambio dei ruoli. In entrambi i casi il limite superiore è applicato digitalmente.

Per ogni caso si adatta la guida sui pixel integri del sottoinsieme di addestramento. L'errore RMS sul sottoinsieme disgiunto di pixel integri entro due dilatazioni della maschera è normalizzato con P90 meno P10 dell'immagine osservabile sui pixel integri dell'interno. Si richiedono 12 campioni. La verità di riferimento entra soltanto nel punteggio a posteriori. Una riparazione è classificata come favorevole se migliora sia l'RMS nell'area sotto maschera sia l'RMS dei gradienti sul bordo.

| Dati | Soglia | Ammessi | Migliorano | Ammessi che non migliorano | Migliorano ma respinti |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaico condiviso | 0,10 | 12 | 9 | 3 | 14 |
| Mosaico condiviso | 0,20 | 27 | 19 | 8 | 4 |
| Mosaico condiviso | 0,30 | 32 | 21 | 11 | 2 |
| Acquisizioni distinte | 0,10 | 0 | 0 | 0 | 11 |
| Acquisizioni distinte | 0,20 | 0 | 0 | 0 | 11 |
| Acquisizioni distinte | 0,30 | 7 | 3 | 4 | 8 |

Le tre soglie sono analisi di sensibilità. Nessuna è qualificata per la produzione. I campioni riusano regioni, livelli e ruoli, quindi i conteggi sono descrittivi. Nessun avvio PixInsight e nessuna chiusura scientifica.

Riproduzione con verify-holdout.py, usando rispettivamente gli argomenti <extended-clip.py> shared <mosaico.zip> e <independent-clip.py> separate <mosaico.zip> <dipendenze> <frames> <confmaps>. Il verificatore controlla l'hash del sorgente prima dell'esecuzione. Le dipendenze e gli ingressi sono documentati nei due esperimenti di partenza.
