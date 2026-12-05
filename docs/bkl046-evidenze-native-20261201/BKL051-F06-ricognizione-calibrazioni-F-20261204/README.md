# BKL-051 F06 · Ricognizione delle calibrazioni in F: viste dalla VM

Tra 3.977 percorsi immagine sotto F:\Astrofotografia, la ricerca ha individuato 465 file dai nomi coerenti con flat, dark o una serie di caratterizzazione. Gli header sono stati letti tutti senza errori. Riportano tre modelli, ATR294C, QHY183C e QHY294PROC. Nessuno dichiara la camera 695A-M richiesta per la misura F06, e nessuno dei 465 header data dal 21 al 23 marzo 2026. Non emerge una serie F06 idonea da questi file.

La copertura riguarda i file riconoscibili dai nomi della radice accessibile, esclusi i percorsi M27 e la cartella di elementi irrisolti. La ricognizione non estende la copertura al D: storico, a contenuti senza indicazioni nel nome o a radici non montate. Il rapporto pubblicato omette i suffissi identificativi delle camere non pertinenti.

Il prossimo ingresso utile e una serie originale della 695A-M con identita della camera attestata, gain 15, offset 132, binning 1×1 e setpoint -10 °C. Servono livelli di illuminazione o esposizione controllati a filtro e configurazione fissi, con coppie di flat e dark alla stessa durata. Per la ripetibilita serve una seconda sessione indipendente con gli stessi controlli. La metodologia a coppie e la correzione per il dark sono documentate nelle sezioni 2.5 e 6.5–6.6 di EMVA 1288 Linear. Questo censimento non misura la linearita e non attesta conformita allo standard. Nessuna lettura dei pixel, prova PixInsight o richiesta di ammissione.

[EMVA 1288 Linear, documento ufficiale](https://www.emva.org/wp-content/uploads/EMVA1288Linear_4.0Release.pdf)

## Riconciliazione con i dark di settembre

I 20 dark 695A-M gia usati nel confronto F06 di settembre sono ancora individuabili nella radice di una campagna esclusa dalla nuova scansione. Sono quindi esterni ai 465 header appena riletti. In questo riscontro sono state controllate soltanto le appartenenze dei percorsi note nell'indice e la presenza dei file. Il risultato storico resta valido per quei gruppi di settembre e non documenta una serie a illuminazione controllata o dark contemporanei a marzo.
