# BKL-046 · Contributo del centro e dell'anello agli scarti di colore WFC3

La prova riprende le dieci coppie sorgente/replica ottenute dopo il trattamento diagnostico dei pixel caldi per omissione. Rilegge i FITS alle stesse posizioni, con gli stessi centri, maschere e livelli di fondo. Le somme dei pixel validi a 5 e 10 pixel coincidono con quelle già pubblicate.

Per separare i contributi, l'analisi scrive F10 = F5 + R, dove R è il flusso nell'anello 5–10 pixel. Scompone la variazione di 2,5 log10(1 + R/F5) mediando i due ordini di sostituzione di F5 e R fra pose. La loro somma riproduce la variazione esatta in ogni banda. Per ciascun colore si calcola la differenza fra le due bande anche per i due contributi.

Dei 30 scarti di colore, 13 raggiungono 100 mmag in valore assoluto. In tutti e 13 il contributo dell'anello è maggiore in valore assoluto di quello del flusso entro 5 pixel. I 30 scarti derivano dalle stesse coppie e da colori correlati.

La prova di sensibilità limita il valore del massimo o dei tre massimi dell'anello al primo valore rimasto, sia nella posa di riferimento sia nella replica. Il flusso entro 5 pixel rimane fisso.

| Ricalcolo | Mediana assoluta dei 13 scarti inizialmente grandi | Scarti grandi portati sotto 100 mmag | Scarti inizialmente piccoli portati sopra soglia |
|---|---:|---:|---:|
| Originale | 357,37 mmag | 0 | 0 |
| Un massimo limitato | 291,23 mmag | 2 | 2 |
| Tre massimi limitati | 197,95 mmag | 5 | 0 |

Limitare tre massimi peggiora sei dei 17 scarti inizialmente piccoli. Un massimo brillante nell'anello può includere flusso celeste o segnale spurio. Questa sensibilità identifica dove cercare la causa degli scarti, senza convalidare la rimozione dei pixel più brillanti come procedura fotometrica. Non stabilisce la causa fisica dei singoli valori. Zero chiusure scientifiche.

Le due esecuzioni hanno prodotto byte identici. Fonte [Trattamento dei pixel caldi sulle stesse pose](../bkl046-wfc3-gaia-real-hot-pixel-repeat-v1/README.md).

