# BKL-046 · Rendiconto v290 e addendum di conoscenza

Il rendiconto aggiunge sette riscontri scientifici e di consegna al registro v289. Gli ingressi sono stati riletti ai commit fissati in fonti.json e verificati contro le copie locali. L'addendum è vincolato all'impronta di v289.

- Il confronto CFA mantiene il vantaggio blu dopo le esclusioni spaziali, ma può invertirlo quando cambia il gruppo di pose. Sullo stesso supporto entro ogni esclusione, le inversioni sono 3/7 per entrambe le calibrazioni M8–M20 e 6/19 e 5/19 su IC 1805.
- Sulle celle comuni ZTF, la rimozione di un fondo affine per notte attenua nettamente le componenti diffuse a larga scala anche per matrici a rango pieno. Le iniezioni pixel separano la perdita fotometrica dalla copertura DQ. La maschera ricavata dalle altre notti non protegge tutti i filamenti deboli e può peggiorare casi di bordo. Le intensità della notte misurata sono escluse dalla costruzione della maschera, mentre il supporto DQ è comune a tutte le notti.
- La rilettura Git LFS non ha restituito i contenuti residui v571 esaminati. I riscontri precedenti coprono 22/32 membri diretti e 64/69 occorrenze annidate. Restano aperti conferma della destinazione e dello scopo, diritti dei materiali e ricostruzione integrale da remoto.

L'aggiornamento collega cinque assi scientifici e cinque criteri Owner. Rimangono aperti 25 assi in sette famiglie e 19 criteri Owner, con zero chiusure scientifiche. Servono ancora validazione nativa, accettazione del file di conoscenza finale e prova di trasferimento integrale.

Per riprodurre, salvare i byte di ogni oggetto GitHub indicato in fonti.json sotto il relativo nome leaf nella cartella fonti e avviare Python 3.12 con `consolida-v290.py fonti.json fonti NUOVA_CARTELLA`. Due esecuzioni hanno prodotto gli stessi byte. Il pacchetto di archivio include le fonti congelate.
