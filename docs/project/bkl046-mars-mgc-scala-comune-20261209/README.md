# BKL-046 MARS / MGC · Controllo della scala SPFC prima del confronto

Il controllo usa il formato del riscontro già emesso dal candidato SPFC. Lega ciascun braccio al FITS fissato, allo SHA-256 dello XISF calibrato, al confronto degli 8.376.324 pixel e al controllo WCS. Verifica la sequenza di calibrazione e rilettura e controlla che filtri e curve QE dichiarati siano quelli del caso DECam. Verifica tutti e sette i valori registrati da SPFC e confronta tra i tre bracci il fattore di scala, il fattore di normalizzazione e la versione. Conteggi stellari diversi restano visibili nel rapporto.

Il collaudo sintetico accetta due casi coerenti e respinge 15 alterazioni. Respinge anche un fattore cambiato coerentemente sia nella dichiarazione sia nella rilettura di un solo braccio. Le due repliche producono lo stesso JSON.

Il verificatore controlla la scala dichiarata prima di MGC. Per il confronto nativo restano da attestare le ricevute e la provenienza delle immagini, verificare che le uscite MGC usino unità compatibili e conservare la relazione con la prenotazione R4. Nessuna prova scientifica o PixInsight è stata avviata. [Valutatore differenziale MGC](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/77596d8e1e7875e7e67fa97521a89c9fa2db5853)
