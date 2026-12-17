# BKL-046 — Provenienza del clipping dopo una scala RGB controllata

Le 15 pose Bayer M8/M20 sono gli stessi ingressi congelati del debayer bilineare. Per ogni canale e posizione si conserva un indicatore di contribuzione da un fotosito a 65.535. Il confronto successivo applica guadagni illustrativi R/G/B di 0,7/0,9/1,1 all’uscita bilineare e un limite superiore di 65.535, senza arrotondare i valori intermedi.

Dopo la scala, 98.479 campioni rossi e 103.052 verdi con almeno un contributore al limite restano tutti sotto il limite di uscita. Nel blu, 30.680 campioni raggiungono il limite. Di questi, 1.460 non hanno alcun contributore al limite nei dati grezzi. Rispetto all’uscita bilineare senza scala, 5.057 campioni blu raggiungono il limite per la prima volta, inclusi i 1.460 senza contributori grezzi al limite.

I conteggi riguardano campioni di uscita e pose con supporti condivisi. I guadagni sono controllati, non stimati dalle pose. La misura distingue provenienze per uno stesso modello sul codice memorizzato. Il comportamento di PixInsight, la risposta fisica, la calibrazione fotometrica e il recupero del flusso restano da verificare.

Riproduzione. Eseguire rgb-lineage.py con Python e NumPy, passando lo ZIP Brutes_180s, la ricevuta riscontro-con-celle.json e lo ZIP clipping-debayer-v1. Le impronte dei tre ingressi sono verificate dal codice.
