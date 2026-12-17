# BKL-046 · Sessione PJSR di prova sotto una prenotazione R4

Il collaudo esegue il codice R4 immutato con registro isolato. Il coordinatore ha legato il processo Node del client al chiamante e all'istante di creazione. Il supervisore ha riaperto e verificato i tre record R4 e le identità dei due processi durante gli scambi della sessione. Il codice client PJSR usa finestre testimone. Le pipe Windows e gli handle FITS sono effettivi.

Il caso integro ha completato tutte le 14 visite e 121 scambi confermati, con 1.232 magnitudini concordi. R4 ha emesso il rilascio dopo l'uscita a zero del client. Con un blocco alterato il server ha rifiutato il risultato, ha rilasciato gli handle FITS e R4 ha mantenuto la prenotazione. Due prove hanno prodotto rapporti byte per byte identici. I registri della replica ripetuta sono inclusi nell'archivio.

Eseguire python -I -S -B collauda.py <radice-fonti> <node-assoluto> <nuovo-rapporto> <geometria> <timbri> <intestazioni> <impronte> <riferimento>. Gli ultimi cinque ingressi sono gli stessi della prova Sessione-PJSR. Per la prova canonica restano da qualificare il processo PixInsight effettivo e la lettura delle sue finestre, dopo ammissione.