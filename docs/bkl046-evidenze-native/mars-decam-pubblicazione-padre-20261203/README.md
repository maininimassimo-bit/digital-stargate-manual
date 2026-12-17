# BKL-046 · Pubblicazione della risposta DECam dal processo padre

Il produttore trasmette sulla pipe i byte della risposta e la loro SHA-256. Il padre verifica il PID e i legami della richiesta, riceve fino a 65.536 byte in frame limitati e pubblica su NTFS un file immutabile per quel tentativo, con creazione esclusiva e senza sovrascrittura. Conferma la pubblicazione sulla stessa connessione. Prima di aprire gli artefatti confronta la risposta riletta dal disco con la stessa impronta.

Due repliche con un testimone Qt hanno trasferito una risposta sintetica in più frame. Con un digest alterato il file finale non è stato creato. Una collisione ha preservato i byte preesistenti. Un’impronta finale dello XISF diversa da quella verificata prima di MGC ha impedito tutte le letture degli artefatti. La custodia era simulata e il tentativo era limitato a Orion.

Restano da collegare l’invio e la conferma nel produttore PJSR, e da collaudare il percorso nativo dopo ammissione R4. Nessuna esecuzione PixInsight o chiusura scientifica.
