# M8 · Traslazione comune tra ancoraggi Gaia e profili MUSE

Il test esplorativo omette una sorgente Gaia alla volta. Sceglie sugli altri ancoraggi una traslazione comune entro ±2″ in est e nord, massimizzando il contrasto del continuo con una soglia anche per la sorgente di addestramento più debole. Il profilo della sorgente esclusa viene quindi misurato alla posizione traslata con le stesse finestre, il medesimo modello di nucleo e i criteri del controllo iniziale. Si aggiunge la verifica che il centro ricostruito disti al massimo 0,35″ dalla posizione traslata.

Nel prodotto del 31 agosto, quattro esclusioni consentono una stima. Le traslazioni stimate sono tra +0,50″ e +0,75″ in est e tra −1,00″ e −0,50″ in nord. Per tre sorgenti il contrasto di nucleo passa da 1,39–3,61 a 13,16–14,89. Tutte e tre raggiungono ancora il limite di ricentraggio di −0,60″ lungo l'asse y dell'immagine, in entrambe le finestre e nella banda combinata. Il quarto caso è respinto al bordo. Gli altri due prodotti conservano sei esclusioni con addestramento insufficiente.

Nessun puntamento soddisfa il criterio di traslazione comune. Il guadagno di contrasto in tre casi resta una traccia per l'astrometria. Non qualifica le larghezze gaussiane, una correzione WCS operativa o la PSF diffusa. Si mantengono tutti i rifiuti.

Le esecuzioni dai FITS su H: e dal pacchetto K: hanno prodotto SHA-256 F3642535B79F761D6B36796FB10613B926BA8894B5F1DF5575994C222F37BCDC. Astropy ha segnalato una normalizzazione testuale dell'unità Å nel WCS. Nessuna prova PixInsight.

Riproduzione con Python 3.12 e il runtime NumPy/Astropy fissato. Passare a misura.py runtime, directory dei FITS, catalogo Gaia, rapporto dei precedenti tentativi Gaia, codice produttore MUSE, directory del controllo di nucleo precedente e un nuovo output. Impostare OPENBLAS_NUM_THREADS a 1. [Controllo di nucleo precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/440c4e955bbddc93faab1a3a92619eb2a64b6041)