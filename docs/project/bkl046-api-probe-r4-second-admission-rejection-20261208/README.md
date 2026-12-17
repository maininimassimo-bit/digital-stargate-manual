# R18 R2 · Verifica della seconda ammissione dopo la perdita del custode

Il banco avvia processi Windows distinti su DSG-Shared e usa la funzione serve del coordinatore comune R18 R2 con il registro NTFS isolato, lo scanner effettivo e il normale protocollo identity-v2. Tre prove positive ottengono LEASE_READY su registri vuoti, una per ciascuna milestone. Nel caso di guasto, un'operazione BKL-051 attraversa il normale BIND_ORIGINAL e passa al padre il duplicato del lock. Il padre supera il controllo di vita, il custode viene terminato e il padre crea un figlio Python innocuo. La verifica dopo la cattura rileva la perdita del custode e il padre conserva l'handle del figlio. [Collaudo del processo originale](../bkl046-api-probe-r4-custodian-loss-after-check-20261208/README.md)

A ogni fase, tre nuove chiamate indipendenti a serve tentano la seconda acquisizione.

| Fase della replica | BKL-046, BKL-049 e BKL-051 |
| --- | --- |
| Custode uscito, figlio ancora da creare | Rifiuto all'apertura esclusiva del lock, errore Windows 32 |
| Figlio originale vivo | Rifiuto all'apertura esclusiva del lock, errore Windows 32 |
| Figlio originale uscito, padre ancora vivo | Rifiuto all'apertura esclusiva del lock, errore Windows 32 |
| Padre uscito, lock riapribile, prenotazione ancora presente | Rifiuto per prenotazione irrisolta |

Tutti i 12 rifiuti precedono l'invocazione dello scanner. I tre record già presenti restano identici e la ricevuta di rilascio è assente. Dopo la chiusura del padre il rifiuto è determinato da active.json. Questa evidenza distingue l'esclusione di una seconda ammissione dalla possibilità che il figlio della prenotazione originaria inizi dopo la perdita del custode. Il registro canonico e PixInsight restano fuori dal collaudo.

L'archivio include le tre fonti verificate per SHA-256 prima dell'uso. Ripetere su DSG-Shared con Python, un file di destinazione assente e una directory di prova locale O:.

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3
