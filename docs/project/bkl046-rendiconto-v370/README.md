# BKL-046 | File di conoscenza e rendiconto v370

La v370 riconcilia 30 file aggiunti dai sette commit successivi alla v369 e conserva le impronte dei due documenti precedenti. Tutte le nuove fonti sono state rilette dai commit e confrontate con gli archivi su H: e K:.

- **Orione.** Nelle quattro visite già fissate, il P90 della variazione dovuta alle sostituzioni di bias e flat supera il 10% del P90 originale in 87/96 confronti dipendenti. Il risultato vale per il supporto fissato e non costituisce una stima del rumore strumentale.
- **M20 sul rivelatore.** I ritagli estesi a 1800 arcsec aumentano le celle interamente coperte da 168 a 624, ma la soglia DQ comune dell’80% non ammette alcuna cella. Nessuna delle 210 combinazioni di quattro visite del 2019 raggiunge il supporto richiesto. Il massimo è 34 celle.
- **M20 sul cielo.** Le maschere DQ proiettate sulle stesse porzioni di cielo ammettono 154 celle. Su questo supporto il piano migliora il P90 predittivo in 6/8 confronti rispetto alla costante. Conserva però circa il 72% del segnale diffuso sintetico al centro. La maschera ricavata dalla forma nota supera entrambi i criteri in 25/54 configurazioni. Le maschere indipendenti SHASSA messe alla prova non raggiungono il 90% di conservazione dell’iniezione centrale. Questo test del fondo celeste resta distinto dalla misura del guadagno del rivelatore.

Il rendiconto conserva 4.920 requisiti, 14.521 criteri, 25 assi aperti in sette famiglie e 19 criteri finali aperti. Le nuove misure aggiornano l’evidenza di tre assi e non cambiano la loro accettazione. Nessuna nuova esecuzione nativa o chiusura scientifica.

Per riprodurre, estrarre l’archivio e passare a `consolida.py` la radice del pacchetto e una directory di uscita assente. Due esecuzioni hanno prodotto gli stessi byte per conoscenza e rendiconto. Per ricostruire le fonti pubblicate, `fonti-github.py` riceve una nuova cartella di destinazione e le radici di custodia H e K.
