# BKL-046 — Inferenza locale con la conoscenza v93 e v94

Ho riletto i due addenda dagli esatti commit GitHub, verificando SHA-256, impronta del predecessore e versione di base. Ho riprodotto il rapporto deterministico dei 16 confronti storici. Successivamente ho eseguito 48 richieste reali a Qwen2.5-1.5B-Instruct Q4_K_M su DSG-Shared, con llama.cpp in modalità offline. Per ciascuna affermazione la domanda, il seed e il decodificatore restano fissi. Cambiano soltanto le sezioni pertinenti delle fonti, mostrate con la struttura JSON originale ed estratte per chiave di primo livello. Il risultato atteso rimane fuori dal prompt.

| Contesto | Affermazioni con esito determinabile dalle fonti | Astensioni corrette | Affermazioni determinabili lasciate senza risposta |
| --- | ---: | ---: | ---: |
| v93 | 6 | 10 | 6 |
| v94 isolata | 11 | 5 | 11 |
| v94 con v93 verificata | 15 | 1 | 15 |

Tutte le 48 risposte sono state UNKNOWN. L'aggiunta del predecessore ripristina quattro riferimenti nella verifica deterministica. Nove affermazioni prive di evidenza in v93 diventano decidibili con la catena. Il modello non risolve nessuno dei due gruppi. Le differenze di accuratezza aggregata dipendono dalla percentuale di casi che richiedono davvero astensione. Non indicano una differenza nella correttezza delle decisioni positive o negative.

Il risultato riguarda questa configurazione, questa rappresentazione e un campione per affermazione e contesto. La prova non separa il recupero del percorso dalla successiva valutazione da parte del modello. Una verifica comparativa può isolare i due passaggi fornendo operandi già risolti con provenienza verificata. I casi erano già noti e apportano zero unità indipendenti confermative. VERSION_BACKEND/1 resta aperto. Nessun provider a pagamento, cambiamento dei pesi o avvio di PixInsight.

Il fascicolo conserva gli addenda esatti, il confronto e i programmi. esegui.py usa la directory del fascicolo, la radice degli archivi su H e la directory del runtime portatile già fissata. riconcilia.py riceve il fascicolo con le risposte e un nuovo percorso di uscita. Due ricalcoli della riconciliazione producono gli stessi byte. [v93](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/439cdba7d5e5b1949b22e2fc3c277a471254696a) · [v94](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/d74c19bef9ddc01569fa4a996cc0b0f0067344fc)

Rapporto SHA-256 `8fd09c4fbd1e3c3ee6fb54240033ca76a25c35d927898bacface74a3c7c84570`. Fascicolo `BKL046-IA-conoscenza-v93-v94-modello-v1.zip` verificato su H fisico. SHA-256 `9c8dc2e1b924a278dee4e05129846e0aa65feb225b6b7b202a9d71ef110aa82b`.
