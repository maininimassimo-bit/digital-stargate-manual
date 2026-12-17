# BKL-046 — Istruzione diretta sul campione degli addenda v93 e v94

Sono state ripetute 48 richieste locali con gli operandi già risolti. La verifica appaiata accerta che codice, addenda, profili di inferenza, seed, operatori, valori e risultati attesi coincidono. Cambia soltanto l'istruzione di sistema. La formulazione diretta indica le due chiavi JSON da leggere e parla di valori, così da includere sia numeri sia booleani.

| Contesto | Corrette con l'istruzione precedente | Corrette con l'istruzione diretta | Astensioni su casi decidibili, istruzione diretta | Errori su casi decidibili, istruzione diretta |
| --- | ---: | ---: | ---: | ---: |
| v93 | 10/16 | 14/16 | 2 | 0 |
| v94 isolata | 5/16 | 11/16 | 3 | 2 |
| v94 con v93 verificata | 1/16 | 11/16 | 3 | 2 |

Con la catena verificata il modello risponde correttamente a tutti e quattro i quesiti recuperabili grazie al predecessore e a sei dei nove quesiti resi decidibili da v94. Restano due errori di confronto e tre astensioni pur con operandi disponibili. Tutti i 16 esiti con operandi mancanti rimangono UNKNOWN. Nessuna risposta è malformata.

La nuova formulazione riduce le astensioni del modello. Il conteggio aggregato di v94 isolata e della catena coincide perché gli stessi quattro quesiti richiedono un'astensione nella prima e una risposta nella seconda. La verifica riguarda casi già noti, un solo modello e un seed per richiesta. Consultazione e confronto deterministici restano il riferimento per questa classe di domande verificabili per percorso e tipo. VERSION_BACKEND/1 resta aperto. Nessun provider a pagamento, modifica dei pesi o prova PixInsight. [Pilota con gli stessi operandi e l'istruzione precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/83dd95c1c44cfd571bba253b791f8c2756f15f10)

Il fascicolo conserva gli addenda esatti, il generatore delle richieste, le risposte e il confronto appaiato. Due ricalcoli della riconciliazione hanno prodotto gli stessi byte.

Rapporto comparativo SHA-256 `e93b168917aba2ac4a902c3ae222c7440a53d85a60e67c4fcdb5aa429f8bfac1`. Fascicolo `BKL046-IA-conoscenza-v93-v94-diretto-v1.zip` verificato su H fisico. SHA-256 `27d5f5ac9907d66221936d7827dd40359cf13c4b05e7a4dd3b6efc1b38abe740`.
