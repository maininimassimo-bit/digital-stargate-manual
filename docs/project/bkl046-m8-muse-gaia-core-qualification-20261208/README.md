# M8 · Controllo del nucleo della PSF MUSE su sorgenti Gaia

Il banco rilegge i tre cubi MUSE e riprende tutti i dieci posizionamenti Gaia del controllo precedente. Usa due finestre di continuo separatamente e poi insieme. Il fondo locale è stimato in un anello fisso. Il profilo circolare gaussiano è integrato sul pixel nel nucleo. Il protocollo rifiuta nuclei senza supporto, centri o larghezze sul bordo della griglia, segnale basso e scarti di profilo alti.

| Prodotto | Tentativi | Motivi del rifiuto delle sorgenti | Controlli di offset valutabili |
| --- | ---: | --- | ---: |
| 30 agosto | 2 | 1 limite di centro, 1 bordo | 3 |
| 31 agosto | 4 | 3 limite di centro, 1 bordo | 6 |
| 1 settembre | 4 | 1 bordo, 3 segnale insufficiente | 7 |

Nessuna sorgente o controllo di offset qualifica un profilo stabile nelle tre bande. I tre candidati al limite di centro del secondo prodotto raggiungono lo stesso angolo della griglia. Il primo prodotto conserva un candidato ad alto segnale al limite in x. Lacune di supporto, centri incerti e segnale basso non consentono una stima empirica della PSF effettiva. Rimane da verificare l'ipotesi di una traslazione comune usando sorgenti tenute fuori dalla stima.

Il controfattuale sintetico recupera larghezza e centro noti e respinge un nucleo mancante e un fondo senza sorgente. Le esecuzioni dai FITS su H: e dal pacchetto K: hanno prodotto SHA-256 180DD7669503BDA4DFA84A8A9BC8488E57942521636CDBB310F108F63ADCE9CA. Astropy ha segnalato una normalizzazione testuale dell'unità Å nel WCS. Nessuna prova PixInsight.

Riproduzione con Python 3.12 e il runtime NumPy/Astropy fissato. Passare a misura.py runtime, directory dei FITS, catalogo Gaia, rapporto dei tentativi Gaia, codice produttore MUSE e nuovo output. Impostare OPENBLAS_NUM_THREADS a 1.