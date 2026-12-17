# BKL-051 F06 — riconnessione, deriva e numero di pose

Il disegno congelato include due coppie di riconnessione per sessione, una a D1 e una a D2. Dentro ogni coppia si confronta riconnessione meno connessione mantenuta. L’ordine si inverte fra le sessioni. In una singola sessione, se si ammette una deriva lineare, nessuno dei due effetti di riconnessione è separabile dal tempo. L’inversione fra sessioni può cancellare la deriva solo se le pendenze si compensano secondo il modello. La verifica razionale del rango e le prove sintetiche riproducono questo limite.

| Disegno | Coppie di connessione per sessione | Pose complessive del disegno F06 | Cosa verifica il banco |
|---|---:|---:|---|
| Congelato | 2 | 240 | Gli effetti a D1 e D2 sono confusi con la deriva lineare entro la sessione |
| Variante a ordine inverso | 4 | 288 | A ciascuna durata, la media di due coppie opposte cancella la deriva lineare sintetica |
| Variante con più coppie | 6 | 336 | Stima due effetti di durata, deriva lineare e quadratica e differenza di pausa, con un grado di libertà residuo |

Il conteggio mantiene i sedici blocchi connessi e sei pose per blocco per sessione. Nella variante da 288 pose resta un errore con la deriva quadratica inserita. La variante da 336 pose è dimostrativa: con le differenze di pausa sintetiche, il rango è cinque in entrambe le sessioni. Se le differenze di pausa sono tutte nulle oppure legate alla sola durata, l’analisi rifiuta la stima con quel termine. Per interpretare una futura misura occorrono tempi monotoni effettivi, pause appaiate e un piano revisionato. Il confronto non attesta che un aggiustamento statistico possa rimediare a pause non controllate sulla camera.

Le due esecuzioni hanno prodotto lo stesso JSON su K:. Il CSV congelato è stato solo letto e verificato per SHA-256. Nessuna acquisizione fisica, richiesta R4 o esecuzione PixInsight.

[Analisi del primo fotogramma corretta per l’ordine](../bkl051-f06-analisi-corretta-ordine-20261204/README.md)
