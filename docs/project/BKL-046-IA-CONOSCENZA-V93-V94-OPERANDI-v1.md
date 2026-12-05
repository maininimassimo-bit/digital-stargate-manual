# BKL-046 — Inferenza con operandi estratti dagli addenda

Il confronto ripete le 48 inferenze di v93, v94 isolata e v94 con il predecessore verificato. Il modello, il seed, le regole del prompt e il decodificatore restano identici. La rappresentazione cambia. Invece delle sezioni JSON annidate, il prompt contiene soltanto i valori dei due operandi, quando disponibili, con i nomi semplici a e b. I percorsi originali, le versioni di provenienza e la risposta attesa restano nel rapporto.

| Contesto | Casi con entrambi gli operandi | Astensioni del modello con entrambi gli operandi | Risposte corrette del confronto deterministico |
| --- | ---: | ---: | ---: |
| v93 | 6 | 6 | 16/16 |
| v94 isolata | 11 | 11 | 16/16 |
| v94 con v93 verificata | 15 | 15 | 16/16 |

Tutte le 48 risposte restano UNKNOWN. Anche l'accesso esplicito agli operandi lascia senza risposta tutti i 32 casi decidibili. Il confronto deterministico riproduce le 48 risposte attese e distingue i 16 casi senza operandi completi. Il controllo registra tipo, percorso e versione dei contenuti usati, senza convalidare asserzioni fondate su un percorso assente.

La semplificazione provata riduce il lavoro di ricerca dei valori e non risolve il comportamento del modello in questa configurazione. Il test non isola eventuali effetti comuni di prompt, grammatica o seed. L'esito riguarda affermazioni note, con zero unità indipendenti confermative. Non sono stati usati provider a pagamento, modificati pesi o avviato PixInsight. VERSION_BACKEND/1 resta aperto. [Pilota con sezioni annidate](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/45f73317f78f4245f620907466855b0aa5eb9dcd)

Il fascicolo conserva gli addenda delle versioni esatte, il protocollo, il generatore delle richieste, le risposte e il confronto. Due ricalcoli della riconciliazione hanno prodotto byte identici.

Rapporto comparativo SHA-256 `c4119ef9b2d4f967a05fa0406dc8bf669e9c03da1410ee8cf313dc6c6a23da90`. Fascicolo `BKL046-IA-conoscenza-v93-v94-operandi-v1.zip` verificato su H fisico. SHA-256 `1f6b76925a4d7613468bb984278545042e7c87b2489dd05aa6691ba174767987`.
