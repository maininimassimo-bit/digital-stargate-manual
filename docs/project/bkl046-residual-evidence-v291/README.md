# BKL-046 · Rendiconto v291 e addendum di conoscenza

Il rendiconto aggiunge sei riscontri al registro v290. Le fonti sono state rilette dai commit fissati in fonti.json e verificate contro le copie locali. L'addendum è vincolato all'impronta di v290.

- Il campo ZTF indipendente del Cigno conferma che la maschera ricavata da altre notti può degradare il recupero dei filamenti deboli al bordo. La prova in cui l'iniezione è presente soltanto nelle notti usate per la maschera misura un residuo spurio nella notte i cui pixel restano invariati. Il piano Huber sulla singola notte elimina questa specifica dipendenza, mentre il filamento centrale largo e debole in M20 resta fortemente attenuato.
- I confronti sui grezzi rilevano una varianza orizzontale sotto la previsione per pixel indipendenti e sensibilità all'overscan. La correzione empirica riduce il P90 dell'errore in 11 casi su 12 per aperture orizzontali e 6 su 12 per aperture verticali dopo esclusione di notte e settore. Questi confronti condividono tre coppie, lo stesso rivelatore, campo e banda. Restano aperti la separazione fra covarianza elettronica e celeste, il trasferimento ad altri rivelatori e la prova nativa.

L'aggiornamento collega quattro assi scientifici e tre criteri Owner. Rimangono aperti 25 assi in sette famiglie e 19 criteri Owner, con zero chiusure scientifiche. Servono ancora validazione nativa, accettazione del file di conoscenza finale e prova di trasferimento integrale.

Per riprodurre, salvare i byte di ogni oggetto GitHub indicato in fonti.json sotto il relativo nome leaf nella cartella fonti e avviare Python 3.12 con `consolida-v291.py fonti.json fonti NUOVA_CARTELLA`. Due esecuzioni hanno prodotto gli stessi byte. Il pacchetto di archivio include le fonti congelate.
