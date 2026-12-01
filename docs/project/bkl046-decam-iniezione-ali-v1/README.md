# BKL‑046 · Recupero di un contrasto noto nelle ali DECam

Ho iniettato due profili sintetici nelle immagini reali di NGC 1365 e M83, su posizioni distinte dello stesso CCD e della stessa visita. Entro 6 arcsec i due profili hanno lo stesso flusso. Il rapporto fra flusso a 4–6 arcsec e flusso entro 6 arcsec è rispettivamente 2,0% e 2,4%, con contrasto atteso di +0,40 punti percentuali. L'iniezione è limitata a 6,5 arcsec e lascia invariato il fit del fondo nell'anello 7,5–9 arcsec. Il confronto verifica la differenza di flusso con un calcolo diretto del segnale aggiunto.

| Campo | Flusso iniettato entro 6 arcsec | Casi validi con entrambi i modelli | Errore assoluto mediano, affine | Errore assoluto mediano, radiale |
| --- | ---: | ---: | ---: | ---: |
| NGC 1365 | 100.000 | 11/24 | 0,432 pp | 1,534 pp |
| M83 | 100.000 | 11/24 | 0,710 pp | 2,483 pp |
| NGC 1365 | 400.000 | 24/24 | 0,173 pp | 0,863 pp |
| M83 | 400.000 | 24/24 | 0,207 pp | 0,890 pp |

Al livello più alto, il modello affine recupera il segno positivo in 44 dei 48 scenari e il radiale in 30. Al livello più basso, anche con fondo affine l'errore mediano supera il contrasto iniettato in entrambi i campi. I denominatori dei due modelli restano disponibili separatamente nel rapporto.

La prova fissa il centro del profilo, aggiunge il segnale digitalmente senza nuovo rumore fotonico e inverte i profili sulle stesse posizioni. Le due assegnazioni di ogni coppia non sono indipendenti. L'esito riguarda il recupero del contrasto iniettato su questi fondi, con la fotometria reale sotto ali stellari e la validazione dell'intero campo ancora aperte. Le repliche sono byte-identiche. PixInsight è rimasto chiuso.

| Riscontro | SHA-256 |
| --- | --- |
| Codice di iniezione | 13fa4ef0380824d489f88ed5e5aa3f26f87ae2db71fb442e8a9f5b667f6ad31b |
| Rapporto e replica | eaa780789a5786f45009ec847a2b59375fbd3d22ed1c12173602fb23368ac6c6 |
| Archivio della prova su H | 6de3094b9ed3334aa75b8df8c174101899364f4f2d0b3453fed882c4735712ac |
