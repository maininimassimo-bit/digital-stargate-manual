# BKL-046 MARS DECam v4 · fascicolo per la revisione SCM

Il fascicolo riunisce bootstrap FD3, sessione interattiva,
chiavi pubbliche, trasporto Win32, legame SCM, token
dell'operatore, broker e collegamento del firmatario alla
custodia. Il manifest mantiene gli SHA-256, gli identificativi
dei blob Git e i commit di origine. I 54 file pubblicati
sono stati riletti e confrontati con le copie locali e con
11 coppie di archivi su H: e K:. Il modulo della pipe
usato dal banco è identico alla copia pubblicata.

Il fascicolo contiene i riscontri dei due cicli di replica,
dei rifiuti prima dell'accesso alla custodia, del cambio di
PID, della deriva dei record R4 e dell'attesa della pipe.
Conserva anche il riscontro del servizio reale fermo in
configurazione di commissionamento. L'archivio può essere
ricostruito con gli stessi byte a partire dai commit e
dagli archivi fissati.

Il fascicolo è il materiale per la revisione. Restano da
comporre l'ingresso installabile con i controlli operativi,
attestare la fiducia del titolare, completare ARB e RQ,
ottenere il mandato di deployment e collaudare la
Sessione 0 operativa. L'ammissione R4 canonica resta
necessaria prima dell'avvio PixInsight. Nessuna di queste
operazioni è stata eseguita dal verificatore.

Per riprodurre usare `verifica.py` con `--gh` per il
client GitHub CLI, `--h` e `--k` per le radici degli
archivi e `--output` per una directory già esistente.
Se il manifest e l'archivio sono già presenti, il
programma verifica la parità byte per byte.
