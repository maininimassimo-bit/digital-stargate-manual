# BKL-046, consenso sulle decisioni IA offline

Il confronto rilegge 216 etichette già archiviate per 12 domande, con due formulazioni e tre seed. L'oracolo viene ricalcolato dagli operandi dei quattro rapporti vincolati per SHA-256. Le politiche sono confrontate per domanda. Nella maggioranza stretta anche le astensioni restano nel denominatore. L'unanimità richiede che tutti i voti concordino.

| Regola | Risposte esplicite corrette | Errori espliciti | Astensioni sugli otto casi decidibili |
| --- | ---: | ---: | ---: |
| Maggioranza, un modello, senza controllo degli operandi | 3 | 6 | 3 |
| Maggioranza, un modello, con controllo | 3 | 2 | 3 |
| Unanimità, un modello, con controllo | 3 | 0 | 5 |
| Maggioranza, due modelli, con controllo | 2 | 1 | 5 |
| Unanimità, due modelli, con controllo | 0 | 0 | 8 |

Quattro dei sei errori espliciti della prima riga riguardano operandi mancanti. Il controllo elimina gli errori di quel tipo. L'aggiunta del secondo modello lascia un errore esplicito nella maggioranza e l'unanimità si astiene su tutti i casi decidibili. Il risultato riguarda casi già noti, con fonti condivise. Le etichette su più seed e formulazioni sono repliche delle stesse domande. Il consenso non autorizza azioni. Per questi predicati la decisione può essere calcolata sui valori verificati, con una regola esplicita per i dati mancanti.

Due ricalcoli producono lo stesso JSON. Il pacchetto contiene le fonti congelate nelle cartelle di progetto. Per riprodurre usare Python 3.10+ e passare la directory estratta ad analizza.py. Zero nuove chiamate ai modelli e nessuna esecuzione PixInsight.

[Forme della relazione](../bkl046-ia-evidence-relation-adapter-20261208/README.md) · [Controllo degli operandi](../bkl046-ia-missing-operand-preflight-20261208/README.md) · [Confronto dei modelli](../bkl046-ia-local-model-ab-20261208/README.md)
