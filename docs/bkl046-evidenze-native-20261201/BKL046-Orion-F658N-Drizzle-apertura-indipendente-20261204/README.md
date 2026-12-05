# BKL-046 · Controllo indipendente della fotometria in apertura su Orione

Il confronto usa quattro FLC ACS/WFC F658N di Orione, due da 150 s del GO-9898 e due da 509 s del GO-9825. Ogni esposizione viene ricostruita separatamente con Drizzle 2.2.0, kernel Square, due scale, due pixfrac e due fasi. Il rateo sul rivelatore usa le mappe PAM STScI. Entro ciascuna esposizione, rivelatore e ricostruzione condividono centro, apertura angolare e piano di fondo. Per la ripetibilità tra esposizioni della stessa coppia il confronto usa il rateo corretto con PHOTFLAM.

I 62 candidati sono stati selezionati per contrasto e separazione sul rivelatore solo nella prima posa da 150 s, con al massimo due massimi per riquadro di 500 × 500 pixel. Per entrare nel campione devono essere misurabili in entrambe le esposizioni della coppia, con apertura interamente pulita secondo DQ, SNR formale almeno 20 a 0,25″ e scarto simmetrico dei ratei sul rivelatore entro 10%. Le esclusioni e i riscontri per singola esposizione sono conservati. Diciassette sorgenti superano i criteri nella coppia breve e cinque nella coppia lunga. Tre appartengono a entrambi i campioni. Tutte le configurazioni Drizzle hanno supporto completo per questi due campioni.

| Coppia | Raggio | Mediana dello scarto a 0,05″ | Mediana dello scarto a 0,025″ | Sorgenti con scarto assoluto medio ridotto |
|---|---:|---:|---:|---:|
| 150 s | 0,10″ | −3,10% | −0,64% | 17/17 |
| 509 s | 0,10″ | −3,13% | −0,73% | 5/5 |
| 150 s | 0,25″ | −0,19% | −0,07% | 17/17 |
| 509 s | 0,25″ | −0,48% | −0,11% | 5/5 |

La tabella fissa pixfrac a 1 e fase a zero. La mediana aggrega le due esposizioni della coppia, mentre l'ultima colonna confronta a parità di sorgente la media degli scarti assoluti delle due esposizioni. A 0,10″ la riduzione mediana appaiata è di 2,54 punti percentuali nella coppia breve e 2,40 nella lunga. Le altre configurazioni sono riportate nella sintesi e mostrano dipendenza dalla fase e da pixfrac. Per esempio a 0,25″, scala 0,025″ e pixfrac 0,7, la coppia lunga arriva a +3,07% in una delle esposizioni. La scala da sola non determina lo scarto.

Il risultato estende il confronto già eseguito su N11B a una seconda popolazione di sorgenti, preselezionata su un solo fotogramma. Restano aperti la verifica indipendente su una diversa selezione di sorgenti, la propagazione della covarianza per questa popolazione e la prova nativa con ammissione R4. Nessuna chiusura scientifica viene dichiarata.

Le quattro esposizioni e il manifesto sono archiviati su H. acquisisci.py richiede il riscontro storico delle intestazioni MAST, verifica ETag e prefisso prima di registrare gli hash integrali, e scrive gli ingressi nella directory di destinazione. verifica.py richiede radice archivio, cartella ingressi, nuova cartella di uscita, runtime Astropy/NumPy, runtime Drizzle, runtime SciPy e SHA-256 del manifesto. sintesi.py ricava i conteggi dal riscontro. Due esecuzioni riproducono entrambi i JSON byte per byte.

[Programma HST di Orione](https://archive.stsci.edu/prepds/orion/) · [Confronto con PAM su N11B](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/64cede18824dab0a3288e585b73628e9958df904)

## Rettifica delle coordinate

Nel JSON storico, skyIcrs riporta i valori del WCS FK5. La fotometria usava il sistema del WCS correttamente. Per riusare i centri come ICRS, usare le coordinate convertite nel [nuovo riscontro di registrazione](../BKL046-Orion-F658N-registrazione-LOO-20261204/README.md).
