# BKL-046 · Collaudo del budget su O: prima della prova MARS

Su DSG-Shared, una cartella temporanea in O: ha contenuto contemporaneamente 538.959.616 byte. Il carico rappresenta i due ingressi e i limiti degli output DECam già documentati, più due temporanei da 64 MiB. Il test ha scritto contenuto non comprimibile, eseguito il flush, rinominato i file e riletto ogni SHA-256. Nel punto di maggiore occupazione O: conservava circa 478 MiB liberi. La cartella di prova è stata rimossa e lo spazio occupato dalla prova è tornato disponibile. [Budget degli artefatti](../mars-decam-budget-artefatti-20261203/README.md)

Le letture durante il collaudo hanno osservato almeno 10,44 GiB di RAM e 14,70 GiB di commit disponibili, sopra le soglie di 8 e 12 GiB. La prova misura un carico di scrittura con una quantità esplicita di temporanei. Il consumo sotto elaborazione PixInsight e il picco reale dei suoi temporanei restano da misurare.

Il registro canonico R4 è rimasto fuori dalle scritture. Non sono state chieste ammissioni e PixInsight è rimasto chiuso.
