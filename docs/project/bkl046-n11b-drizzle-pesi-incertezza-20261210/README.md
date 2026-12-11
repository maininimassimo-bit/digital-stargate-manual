# BKL-046. N11B, pesi Drizzle e incertezza del contrasto

Il controllo ha riprodotto il risultato ERR delle 96 configurazioni. Ha poi propagato gli ERR delle pose FLC nelle otto configurazioni già selezionate perché il segno del contrasto cambiava al variare dei pesi inversi alla varianza. Le 64 perturbazioni per configurazione riusano lo stesso rumore nei due scenari di peso. Due esecuzioni dalle copie fisiche H: e K: hanno prodotto byte identici.

La dispersione del contrasto nelle immagini con rumore proiettato è da 1,14 a 1,58 volte quella del controllo a pixel di uscita indipendenti. Tutti i 16 intervalli dal 5° al 95° percentile del contrasto assoluto includono zero. Il cambio di segno fra i due pesi compare in 17–33 delle 64 repliche appaiate per configurazione. Il cambiamento del contrasto fra i due scenari di peso resta verso il basso in tutti gli otto intervalli appaiati.

Il risultato riguarda otto configurazioni di una sola sorgente ACS, selezionate a partire dal cambio di segno. Il modello include la covarianza generata dal ricampionamento e assume indipendenza del rumore nei pixel FLC. Non stima la significatività fisica del contrasto o la trasferibilità a sorgenti indipendenti.

La conoscenza v506 collega questo risultato e il dossier di revisione Drizzle v9 alle evidenze già archiviate. Conserva aperti tutti i 25 assi. Nessun avvio PixInsight e nessuna chiusura scientifica.
