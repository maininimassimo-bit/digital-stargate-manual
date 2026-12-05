# BKL-046 · Riscontri Stream34, DECam e MARS

## Stream34 v15

Su DSG-Shared, due revisori delegati distinti hanno approvato lo stesso pacchetto come ARB e RQ. Il servizio locale ha emesso l'iscrizione firmata. PixInsight 1.9.6 build 1719 è partito dopo l'ammissione R4 per la prenotazione `3a4525c1-52cd-4cc3-8f94-f3c771bdf81f`. Gli otto input, pari a 139.469.422 byte, hanno restituito gli hash attesi. Nei 52 campioni, i minimi sono stati 14,31 GiB di commit disponibile e 10,09 GiB di RAM disponibile. La finestra originale si è chiusa normalmente. Il processo originale e il padre sono usciti con codice zero. L'archivio finale è stato riletto e R4 ha emesso il rilascio ordinario.

Questa prova verifica l'hashing nativo, la custodia e il ciclo di chiusura. Gli assi scientifici mantengono lo stato precedente.

## Copertura DECam su pose da 90 secondi

Sono state fissate tre date per ciascuno dei campi NGC 1291 e NGC 253, nel programma 2012B-0001. Il filtro sui metadati ha scelto un rivelatore per visita prima di leggere i pixel. Con le WCS dei FITS, la griglia di 3.721 punti ha contato 906 punti nel perimetro di tutte e tre le visite per NGC 1291 e 540 per NGC 253. Rispettivamente 904 e 539 punti avevano SCI finito e DQ zero in tutte le pose. La replica è identica byte per byte. Restano da qualificare le sorgenti e da misurare il contrasto cromatico. [Archivio NSF NOIRLab](https://astroarchive.noirlab.edu/)

## MARS

Il pacchetto locale MARS DR2 è stato riletto e inventariato con SHA-256. I due piani congelati della qualifica console puntano a una versione del runtime Codex che non risulta più installata nella VM. Sia Python sia Node devono essere rifissati, insieme ai manifest dei rispettivi piani. La qualifica del selettore console richiede ancora l'ancora di fiducia e le due catture osservate sotto R4. Il launcher Gaia richiede poi una propria iscrizione e la qualifica dello slot 221. Nessuna prova nativa MARS è stata ammessa in questo incremento.

L'addendum di conoscenza v275 riferisce il [precedente v274](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/5351c7f328d1e8eee4d8378713916abe0629873e/docs/project/bkl046-residual-evidence-v274/conoscenza-v274.json) all'esatto commit. Restano aperti 25 assi in sette famiglie e 19 criteri Owner. Le chiusure scientifiche restano a zero.
