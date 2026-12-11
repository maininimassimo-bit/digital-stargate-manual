# ZTF · Due notti concordi e unanimità per la maschera del fondo

Entrambe le regole escludono la notte misurata e usano le stesse intensità, soglie, celle, aperture e regressione. La regola con tre notti concordi produce un sottoinsieme della maschera con due notti concordi, prima e dopo l'iniezione. Sono stati riprodotti il confronto precedente e i 112 casi valutabili. Le due regole hanno gli stessi casi individuali entro il 5% sul flusso e su L2 del solo segnale.

| Campo | P90 offset spurio assoluto, due → tre notti | Casi con offset minore / maggiore / invariato | Casi entro soglia su flusso, L2 e offset, due → tre notti |
| --- | ---: | ---: | ---: |
| Orione | 8,43% → 2,73% | 24 / 7 / 1 | 20 → 24 |
| Cigno | 8,23% → 7,19% | 14 / 30 / 4 | 24 → 23 |
| M20 | 2,13% → 1,62% | 4 / 1 / 27 | 0 → 0 |

I valori dell'offset sono espressi come frazione del flusso iniettato in apertura. In Orione l'unanimità riduce anche il massimo da 15,21% a 4,26%. Nel Cigno riduce la coda pur aumentando l'offset in 30 casi su 48. Ciò distingue la riduzione di un quantile dalla riduzione caso per caso. Il rapporto conserva le 32 esclusioni originarie, 16 in M20 e 16 in Orione, per copertura insufficiente.

Due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre, usare gli stessi argomenti di forma.py e aggiungere come ultimo argomento la cartella di quello studio. I risultati riguardano il banco già congelato. Restano aperti la verifica su ulteriori morfologie e il confronto PixInsight nativo.
