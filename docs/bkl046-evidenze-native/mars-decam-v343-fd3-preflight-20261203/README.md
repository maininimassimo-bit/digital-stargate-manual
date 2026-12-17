# BKL-046 · Identità FD3 del parent MARS v343

Il passaggio usa Node e Python reali nella stessa sessione interattiva di DSG-Shared. Il parent candidato emette PID e tempo di creazione su FD3 dopo aver verificato l’identità dell’operatore. L’adattatore Node invia il passaggio di custodia con i moduli effettivi. Il parent verifica deployment, descrittore, materiali, profilo e corrispondenza tra le identità prima di consegnare il controllo al testimone.

Le variazioni di PID, tempo di creazione, prenotazione e impronta di deployment vengono respinte dal parent. Il canale Node rifiuta il rilascio senza esito. Il testimone intercetta il lifecycle prima della sua esecuzione. Custode, ricevute e prenotazione sono di prova. Il registro canonico e PixInsight restano fuori dal collaudo.

Per riprodurre usare collauda.cjs con la candidata archiviata, una nuova directory vuota su O, il percorso assoluto del Python e testimone.py. [Generazione dell’avvio](../mars-decam-v343-generazione-avvio-20261203/README.md)
