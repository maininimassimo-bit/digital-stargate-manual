# BKL-046 · Ripetibilità del colore nelle pose del Quintetto di Stephan

La prova parte dagli otto identificatori Gaia del controllo precedente. Per ogni puntamento, le pose di riferimento e le due repliche per filtro sono state raggruppate secondo il loro ordine temporale. Ogni terna rientra nei 0,05 giorni tra inizi delle esposizioni. Le posizioni Gaia DR3 sono propagate alla singola posa e trasformate nel chip fisico. Il confronto conserva condizioni DQ, fondo, raggio di misura e distanza massima del centro. Nel ramo diagnostico è consentito proseguire oltre il solo veto di isolamento, come nella misura di riferimento.

| Terna | Casi valutati | Ammessi dal protocollo originale nelle tre bande | Misurabili nel ramo diagnostico |
|---|---:|---:|---:|
| Riferimento | 8 | 0 | 8 |
| Replica precedente | 8 | 0 | 0 |
| Replica successiva | 8 | 0 | 3 |

Nella replica precedente nessuno degli otto casi è misurabile in F606W anche nel ramo diagnostico. Tre ricadono nel veto DQ centrale e cinque nel controllo DQ o dell'incertezza delle aperture. La replica successiva consente un confronto con il riferimento per tre sorgenti. Le differenze assolute mediane nella variazione di colore da 5 a 10 pixel sono 112,75 mmag per F438W−F606W, 57,21 mmag per F438W−F814W e 23,51 mmag per F606W−F814W. Nessuna sorgente è misurabile in tutte e tre le terne.

Il controllo precedente stabiliva la persistenza del segnale centrale. Qui la fotometria ripetuta mostra che quella persistenza, da sola, non garantisce la ripetibilità dei colori d'apertura. I tre confronti nella replica successiva sono descrittivi e le pose appartengono allo stesso campo. Tutti i veti sono conservati. Zero chiusure scientifiche e zero esecuzioni native.

Le due esecuzioni indipendenti del calcolo hanno prodotto rapporti identici. Le impronte dei pacchetti che contengono FITS, catalogo Gaia, mappe PAM e misure iniziali sono registrate in `ingressi.json`.

Fonte [Controllo precedente sulle sorgenti Gaia](../bkl046-wfc3-stephan-gaia-seeded-replay-v1/README.md).

