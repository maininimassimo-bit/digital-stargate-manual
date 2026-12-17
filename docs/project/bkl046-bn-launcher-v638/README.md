# BKL-046 — Launcher candidato BackgroundNeutralization

Il launcher collega il padre nativo alla barriera FD3, alla custodia dei 24 XISF e alla rilettura canonica dopo l'uscita del custode. Il percorso di prova è stato predisposto sul disco fisico H e verificato come stessa directory da UNC e da U. La directory è vuota. Il preflight ha verificato otto impronte del launcher e del runtime, oltre ai sei file canonici R4 e all'eseguibile PixInsight verificati dal padre.

L'audit su DSG-Shared ha riscontrato la prenotazione MARS trattenuta e l'assenza dell'autorità specifica di questa versione per le revisioni e il peer grafico. La versione candidata espone solo l'audit da riga di comando. Anche l'invocazione dell'API candidata è stata respinta prima di creare una richiesta o avviare un processo. L'impronta di active.json è rimasta identica.

## Condizioni per la revisione del launcher

- Collegare l'autorità di deployment con un ancoraggio indipendente per le due revisioni della stessa versione e della matrice congelata.
- Verificare che il peer interattivo sia pronto prima di chiedere la prenotazione e resti associato alla stessa richiesta, operazione e identità originale.
- Verificare il ramo completo con registro isolato, inclusi errore di custodia, peer scomparso e risposta di rilascio persa.
- Applicare la procedura approvata sulla prenotazione MARS trattenuta prima dell'ammissione canonica. Il launcher non esegue recuperi automatici.

Nessuna prova nativa, ammissione canonica o chiusura scientifica in questo incremento.

[Riscontro](riscontro.json) · [Launcher](launcher.cjs) · [Worker](worker.py)
