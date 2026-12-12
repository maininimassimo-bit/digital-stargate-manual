# BKL-046 · Preflight Variable15 con R4 su replica

Il collaudo su DSG-Shared esegue il codice del coordinatore installato su un registro locale isolato. Il launcher di prova riceve il LEASE_READY effettivo, legge i record attivo e acquisito e verifica che il PID del custode sia ancora vivo. Un secondo custode incontra il blocco esclusivo della replica.

La chiusura del canale prima di legare un processo originale lascia la prenotazione della replica trattenuta. Un successivo tentativo di ammissione sulla stessa replica viene rifiutato. Il record attivo canonico è stato riletto e ha mantenuto la stessa impronta. Le firme del deployment sono effimere. Nessuna ammissione canonica o esecuzione PixInsight è avvenuta.

Per riprodurre, usare verifica.py con il coordinatore installato, i moduli del preflight, lo staging del renderer, il suo subject.json, il Node assoluto e una nuova directory di lavoro, seguiti dal percorso del rapporto. Il test salva due record della replica insieme al rapporto. [Preflight Variable15](../variable15-preflight-launcher-20261203/README.md)
