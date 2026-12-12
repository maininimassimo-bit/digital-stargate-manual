# BKL-046 — Verifica XISF prima del rilascio R4 v607

Il verificatore legge ogni XISF, confronta i campioni RGB con il record di riapertura e inserisce nel dossier le impronte del file e dei campioni. Il collaudo usa gli XISF sintetici completi v606, il codice R4 installato, processi testimone reali e un registro di prova.

Due esecuzioni complete hanno verificato 24 XISF ciascuna e ottenuto una ricevuta di rilascio di prova. Il caso con un file alterato e impronta vecchia si è fermato al controllo dei byte. Il caso con un XISF valido, un pixel alterato di un ULP e impronta aggiornata è passato dal controllo strutturale e si è fermato al confronto dei campioni. In entrambi i casi il launcher non ha richiesto il rilascio e R4 ha mantenuto la prenotazione.

Gli XISF e i dossier sono su H: fisico. I dati sono sintetici e PixInsight è rimasto chiuso. L'impronta di active.json di produzione è rimasta invariata.
