# BKL-046 — Provenienza dei FITS del protocollo Debayer

La seconda versione del verificatore fissa l’impronta di inputs.json e ricostruisce indipendentemente tutti i codici dei FITS unsigned, confrontandoli con i piani della fixture CFA. Restano applicabili il protocollo, gli ingressi FITS e il banco XISF della prima versione.

Il collaudo ha confrontato 24.576 codici di ingresso e 64.800 campioni interni di uscita. Ha respinto lo scambio dei canali dei prodotti XISF, un codice FITS alterato e la sostituzione congiunta di FITS e manifest. I prodotti XISF del banco sono generati dall’oracolo. La prova in PixInsight resta aperta.
