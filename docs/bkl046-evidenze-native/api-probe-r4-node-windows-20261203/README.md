# BKL-046 · Custodia API-probe con Node e identità Windows reali

Il collaudo carica il prefisso v540 per SHA-256. Usa il modulo comune corretto fissato dai descrittori storici BKL-051 e il coordinatore R4 installato. Il registro è una replica temporanea su C:. Il padre è un processo testimone Node reale. Invoca GetProcessTimes sulla propria identità tramite un helper e trasmette PID e FILETIME sulla pipe FD3. Il custode verifica quel processo Windows e il genitore Node effettivo.

- Caso positivo. L'associazione conferma il medesimo processo e FILETIME. Dopo l'uscita a zero del testimone, il custode produce la ricevuta e il client la rilegge.
- Caso negativo. Il FILETIME viene alterato di una unità. R4 rifiuta l'associazione e mantiene la prenotazione di prova senza produrre i record original o released.

La risposta terminale del protocollo applicativo del padre è rappresentata da una fixture, mentre processi, FD3, identificazione Windows e ricevuta R4 sono reali su registro isolato. Due esecuzioni hanno prodotto byte identici. L'impronta di active.json del registro canonico coincide prima e dopo. Nessuna ammissione canonica o esecuzione PixInsight.

Per riprodurre, usare Node con verifica.cjs, una copia locale di verifica.cjs v540, il percorso Python, win32.py e una nuova directory vuota nella TEMP nominata con il prefisso BKL046-API-R4-combined-. Lo script v540 legge e verifica le impronte del runtime storico installato e dei file di fiducia del coordinatore.
