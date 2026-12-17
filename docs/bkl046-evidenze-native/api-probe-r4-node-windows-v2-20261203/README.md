# BKL-046 · Regressione ARB-APIOP-R4-001 sul trasporto Windows

Il collaudo aggiunge tre casi alla prova Node con il coordinatore installato e un registro R4 isolato su C:. I controlli positivi e il rifiuto del FILETIME alterato si ripetono. [Prima serie](../api-probe-r4-node-windows-20261203/README.md)

| Caso | Esito |
| --- | --- |
| Eseguibile del custode assente | Node rileva ENOENT e close. Il modulo conserva lo stesso ChildProcess e il primo errore. Nessun avvio del padre e registro di prova vuoto. |
| Eseguibile del padre assente | Dopo LEASE_READY Node rileva ENOENT e close. Il modulo conserva lo stesso ChildProcess e il primo errore. Il registro conserva active e acquired senza original o released. |
| Padre associato che esce con codice 37 | Il modulo rifiuta il rilascio, anche con una risposta applicativa di esito positivo simulata. I record active, acquired e original rimangono nella replica. |

Processi, errori di sistema e pipe sono reali su DSG-Shared. La risposta terminale applicativa del padre è una fixture. Due esecuzioni hanno prodotto byte identici e l'impronta di active.json del registro canonico coincide prima e dopo. Il collaudo non ha richiesto ammissione canonica e PixInsight è rimasto chiuso.

La procedura è la stessa della prima serie e usa verifica.cjs e win32.py di questo dossier.
