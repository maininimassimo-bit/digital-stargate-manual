# BKL-051 F06 · Controllo regionale sugli XISF verificati

L’ingresso rilegge una sola volta i quattro frame di ogni abbinamento flat/dark verificato. Usa gli stessi pixel e gli stessi limiti del rapporto di illuminazione per calcolare il guadagno del frame intero e lo scarto delle nove regioni fissate. Il piano aggiunge maxRegionalGainGap, espresso come frazione dello scarto simmetrico ammesso. Il rapporto conserva l’esito di ciascuna regione, compresi fuori soglia e inconcludenti, e indica se ogni controllo regionale rientra nel limite.

L’interfaccia conserva gli argomenti dell’ingresso XISF precedente. La nuova soglia appartiene al piano verificato per SHA-256. L’ingresso regionale riusa le dipendenze fissate per hash e riporta gli stessi risultati di guadagno a fotogramma intero a parità di dati. La classificazione spaziale non modifica questi valori.

Il banco rilegge 24 XISF sintetici a dimensione piena. Le sei coppie producono 54 confronti regionali. Con la soglia del banco al 4% rientrano tutti. Con la soglia diagnostica allo 0,001% tutti gli scarti vengono conservati e il riepilogo indica che il controllo non è superato. I risultati numerici e gli intervalli restano identici nelle due configurazioni. Restano riprodotti i cinque rifiuti dell’ingresso precedente.

Per la qualifica reale servono gli originali controllati della camera, le attestazioni del monitor e criteri approvati che includano l’incertezza empirica e la ripetibilità. Nessuna prova PixInsight è stata eseguita.

- [Controllo regionale con rapporto comune](../bkl051-f06-guadagno-regioni-rapporto-comune-20261204/README.md)
- [Contratto dell’ingresso XISF e del monitor](../bkl051-f06-guadagno-ingresso-xisf-20261204/README.md)
