# BKL-046 · Inversione di fase Drizzle e incertezza della registrazione in Orione

Il controllo usa il ritaglio Orion F658N j8mf01euq già confezionato, con raggio 0,25″, pixfrac 0,7 e scala 0,05″. La ricostruzione offline rilegge le matrici originali XDRZ, i campioni XISF Float32 e la maschera DQ dei cinque fotositi. Il caso nominale riproduce le differenze di contrasto già archiviate per entrambe le fasi. Omettere la traslazione elimina l'inversione.

Ho sottratto la correzione leave-one-out dagli scarti Est–Nord misurati nelle 16 altre sorgenti della coppia breve. Ognuno dei 16 vettori è stato applicato con entrambi i segni alla traslazione e all'apertura. La perturbazione più grande è di 7,09 mas. L'inversione persiste in tutti i 32 casi con copertura valida. Il contrasto resta fra +0,29 e +1,54 punti percentuali a fase zero e fra −1,67 e −0,30 punti percentuali a fase mezzo pixel. Ciascun valore conserva il proprio segno anche rispetto al doppio dello scarto osservato passando da 48 a 96 suddivisioni per pixel.

Le due esecuzioni hanno restituito il rapporto identico. Il risultato riguarda 16 direzioni misurate nello stesso campo e un solo ritaglio di riferimento. Restano da verificare la semantica DQ e le convenzioni geometriche nel processo PixInsight ammesso, oltre alla sensibilità su altre sorgenti e visite.

- [Registrazione leave-one-out di Orione](../../bkl046-evidenze-native-20261201/BKL046-Orion-F658N-registrazione-LOO-20261204/README.md)
- [Pacchetto XDRZ e riferimento numerico](../bkl046-orion-f658n-xdrz-traslazione-20261204/README.md)

SHA-256 del rapporto **39c3e4739b4eeeb18ed6042b1ea9d057497030e744ec29dd9c40b4ff36c7ac4b**.
