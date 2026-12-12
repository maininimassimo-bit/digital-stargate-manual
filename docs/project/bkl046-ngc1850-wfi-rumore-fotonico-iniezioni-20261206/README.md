# Effetto del rumore fotonico aggiunto sulle iniezioni WFI di NGC 1850

Il controllo rilegge le quattro esposizioni WFI, le lastre e le 49 posizioni già fissate. I pesi delle regressioni lineari replicano le ampiezze precedenti entro 10⁻⁶ ADU. Alle immagini già osservate si aggiunge idealmente un segnale che segue il template, con conteggi Poisson indipendenti. La varianza aggiuntiva della stima è la somma delle varianze dei pixel moltiplicate per il quadrato dei pesi di regressione. La disuguaglianza unilaterale di Cantelli dà un limite inferiore alla probabilità condizionale di superare il maggiore controllo non iniettato e zero.

Sono state provate 18 geometrie e tre ipotesi di conversione elettroni/ADU. Tre dei quattro header riportano 0,45 per il guadagno, uno riporta zero. Il caso centrale usa 2 e−/ADU per la posa con intestazione nulla, e 1/0,45 per le altre, come ipotesi. Gli altri casi usano 1,5 o 2,5 e−/ADU per tutte le pose. Il guadagno di ciascuna acquisizione resta da calibrare. [Manuale WFI ESO](https://www.eso.org/sci/facilities/lasilla/instruments/wfi/doc/2P2-MAN-ESO-90100-0001.pdf#page=29)

A 8.192 ADU, 22 casi su 54 superano il 95% come limite inferiore condizionale. A 16.384 ADU lo superano tutti, con minimo 99,78%, e tutti i 48 controlli traslati superano il 95% in ogni caso. Questi limiti descrivono esclusivamente l'incertezza degli elettroni aggiunti al template, con fondo, maschere, soglie e throughput relativo fissati. La misura di Hα, la probabilità complessiva di rilevamento e un limite di flusso fisico rimangono aperti.

Eseguire verifica.py indicando la radice dei dossier BKL046 e un nuovo output. Due esecuzioni hanno prodotto SHA-256 33da7697f2a7873fa008105d54902cc7294863498749fd8ce33787745ab83133.
