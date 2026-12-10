# Composizione DECam R5 con avvio protetto

Il manifest misura 35 componenti e include il codice che chiede l'elevazione a Windows, il canale Win32 di configurazione e l'entry point amministrativo. Il launcher usa il percorso protetto previsto e verifica l'impronta del controllore e del ponte prima di avviare il processo. La configurazione e la conferma di disponibilità transitano sulla pipe locale associata ai PID dei due processi.

Su DSG‑Shared, la replica ha verificato l'archivio di 48 file, i diritti NTFS e il caricamento delle dipendenze amministrative e di avvio dal percorso alternativo. È stato ripetuto il collaudo con 110.000 byte sul canale Win32. La sessione rifiuta l'avvio con segnale già annullato e con i file protetti assenti.

- Manifest `eb5fadca7e008a71c517f1984c08bf5c3f4fa345a571af6d7175869e5dc51e81`
- Archivio `72bfb0e0cb0ece68c9e4ff34ecbece62679acb9bc0ba51d3eaa951e761578b0c`

Il collaudo ha usato processi testimone ordinari e operazioni SCM simulate. Restano la prova del percorso elevato e le revisioni di produzione. Non sono stati chiesti né l'elevazione né il via libera R4.
