# 30 Doradus · Sensibilità alla posizione radiale dell’anello di fondo

Lo script riproduce i 44 confronti storici tra due tessere DeMCELS e le mappe di riga ricostruite dalle coppie MUSE di posa breve, con passabanda nominale N662. Mantiene fissa la media nell’apertura e cambia solo la fascia usata per la mediana dell’anello. Per ogni fascia conserva la maschera comune e il requisito del 50% di copertura. [Confronto storico](../../bkl046-evidenze-native/30dor-muse-contrasto-pose-brevi-20261203/README.md)

| Fascia | Casi con copertura sufficiente | Casi con tutti i segni DeMCELS negativi e tutti i segni MUSE positivi | Casi con almeno un cambio di segno |
| --- | ---: | ---: | ---: |
| 6–8″ | 44/44 | 44/44 | 0/44 |
| 6–7″, escluso il bordo a 7″ | 44/44 | 12/44 | 32/44 |
| 6,5–7,5″ | 12/44 | 6/12 | 6/12 |
| 7–8″ | 0/44 | — | — |

Con 6–7″ il risultato originario persiste in 6 casi su 11 per ciascuna coppia MUSE con apertura di 3″ e in zero casi su 11 per ciascuna coppia con apertura di 5″. La fascia 7–8″ è osservata per il 45,7–47,4% sul supporto comune. La sua insufficiente copertura lascia aperta la caratterizzazione della parte esterna del fondo. La fascia 6,5–7,5″ copre un sottoinsieme dei confronti e i relativi conteggi sono condizionati da questa selezione.

Il disaccordo è sensibile alla scelta radiale della mediana. I casi riusano immagini, aperture e maschere. L’analisi quantifica questa dipendenza e lascia aperte l’attribuzione fisica, la comparabilità della PSF, il contributo del continuo e la calibrazione assoluta. [Soglie per i pixel esclusi](../30dor-anello-soglia-inversione-20261204/README.md)

Le due esecuzioni hanno riprodotto esattamente il rapporto storico e generato lo stesso SHA-256 per il nuovo riscontro. Per ripetere usare verifica.py con una directory di destinazione vuota, il runtime Python 3.12 con NumPy e Astropy, la directory con SciPy e la radice dell’archivio coordinatore.