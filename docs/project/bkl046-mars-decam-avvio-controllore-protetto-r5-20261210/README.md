# Avvio del controllore amministrativo DECam R5

Il ponte usa la richiesta standard di elevazione Windows e passa al processo elevato soltanto l'indirizzo del canale locale e l'identità del processo mittente. La configurazione firmata passa su una pipe Win32 separata. Il mittente verifica il PID del processo restituito da Windows e attende la ricevuta con l'impronta esatta della configurazione. Il processo amministrativo verifica il mittente e invia la ricevuta soltanto quando il canale per le operazioni è pronto.

Su DSG‑Shared, la replica ha trasferito un contenuto di 110.000 byte tra due processi, respinto un PID inatteso e rifiutato una seconda conferma. L'entry point amministrativo ha respinto l'avvio da replica. Il test non ha chiesto l'elevazione. Restano da integrare i file nella distribuzione protetta e qualificare l'avvio elevato, con l'ordinario consenso Windows.
