# BKL-046 | File di conoscenza e rendiconto v374

La v374 verifica 33 file da sette commit e confronta ciascun file con le copie su H e K. Riporta anche i due documenti v373, verificati su GitHub e contro entrambe le copie dell'archivio precedente. Il CSV PS1 da 6.509 righe è conservato negli archivi della prova, con la stessa impronta sulle due copie.

- **Contrasti reali M20.** Su regioni selezionate con VPHAS+, il piano riduce il MAD tra visite in 16/27 coppie selezionate sul residuo NB659 e in 12/22 coppie selezionate in banda r. Il recupero del flusso assoluto resta aperto.
- **Coppie M20 e zero fotometrico.** Si verificano 287 timbri di 29 coppie. Con zero comune lo scarto totale aumenta in 23/29 coppie per entrambe le selezioni dei donatori. Con lo zero differenziale sulle stelle isolate, le coppie con minore scarto totale salgono da 6 a 12 su 29. Il contrasto fra i membri non dipende dallo zero comune.
- **Campo indipendente.** Su 79 stelle isolate di Orione, dopo la ricalibrazione, il fattore 1,10 migliora lo scarto rispetto alla PSF nominale in 14/16 valutazioni PS1 e 7/8 valutazioni tra visite. Il catalogo ampliato dà dieci coppie affollate complete, compresa una sola fra 2 e 3 secondi d'arco. Il campione rimane sotto i minimi congelati.
- **Accettazione.** Restano aperti 25 assi scientifici in sette famiglie e 19 criteri finali del titolare. Il rendiconto conserva 4.920 requisiti e 14.521 criteri, senza nuove prove native o chiusure scientifiche.

Per riprodurre, estrarre l'archivio e passare a consolida.py la radice del pacchetto e una directory di uscita assente. Due esecuzioni hanno prodotto gli stessi byte. Per ricostruire le fonti pubblicate, fonti-github.py riceve una nuova cartella di destinazione e le radici di custodia H e K.
