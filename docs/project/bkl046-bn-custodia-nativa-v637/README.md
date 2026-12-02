# BKL-046 — Custodia dei reperti prima del rilascio R4

Il verificatore collega il rapporto della finestra, l'uscita dall'handle originale e tutti i 24 reperti alla stessa richiesta. Controlla la contesa del lock R4 e legge i record attivo, acquisizione e padre originale prima e dopo la verifica. Salva il rapporto con creazione esclusiva e ne rilegge l'impronta. L'ingresso a riga di comando accetta esclusivamente repliche isolate. Il ramo nativo, destinato al launcher da revisionare, impone il registro canonico, l'impronta PixInsight e il percorso UNC della prenotazione.

Il collaudo ha usato i reperti archiviati del testimone v635, compreso il riscontro della finestra reale e 24 XISF sintetici. Il blocco esclusivo è stato mantenuto da PowerShell sulla replica del registro. Il risultato positivo ha prodotto una ricevuta con 24 XISF verificati. Lock libero, record originale alterato e impronta del figlio sostituita sono stati respinti prima di scrivere la ricevuta.

Lo stato attivo canonico è stato riletto a fine collaudo con la stessa impronta iniziale. Il banco non ha richiesto il rilascio o l'ammissione in produzione e PixInsight è rimasto chiuso. L'integrazione nel launcher dovrà usare l'handle del custode e la rilettura canonica dopo l'uscita del custode.

[Riscontro](riscontro.json) · [Verificatore](custodia.py) · [Collaudo](collauda.ps1)
