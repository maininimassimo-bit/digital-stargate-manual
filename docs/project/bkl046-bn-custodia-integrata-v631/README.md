# BKL-046 — Custodia XISF nel collaudo del padre originale

Il collaudo combina il padre v630, il verificatore XISF v607 e il codice installato del coordinatore R4 con un registro isolato. Dopo aver osservato l'uscita del processo testimone dallo stesso handle Win32, il launcher verifica le impronte dello staging e richiede al verificatore la rilettura dei reperti. Il rapporto di custodia viene associato alla stessa richiesta, operazione, prenotazione e identità del figlio. Il rilascio richiede 24 reperti verificati e un rapporto riletto con lo SHA-256 atteso.

| Scenario | XISF con verifica completata | Chiamate di rilascio | Registro isolato |
| --- | ---: | ---: | --- |
| Completo | 24 | 1 | Rilascio confermato |
| Parziale | 1 | 0 | Prenotazione trattenuta |
| Richiesta alterata | 0 | 0 | Prenotazione trattenuta |
| Uscita del testimone con codice 37 | 0 | 0 | Prenotazione trattenuta |
| XISF alterato, hash precedente | 0 | 0 | Prenotazione trattenuta |
| Pixel cambiato di un ULP, hash aggiornato | 0 | 0 | Prenotazione trattenuta |
| Risposta del rilascio persa | 24 | 1 | Rilascio confermato dal registro |

Gli XISF sono sintetici. Il banco ha letto l'impronta di active.json di produzione prima e dopo l'esecuzione, con esito identico. Nessuna ammissione di produzione e nessun avvio di PixInsight. Restano da integrare l'osservazione della finestra e il percorso di normalizzazione dei reperti nativi.

[Rapporto](riscontro.json) · [Banco di prova](collauda.cjs)
