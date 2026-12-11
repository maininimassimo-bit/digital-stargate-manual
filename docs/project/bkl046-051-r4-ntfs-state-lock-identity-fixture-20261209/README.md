# BKL-046/BKL-051 — verifica dell'identità NTFS del registro e del blocco

Il componente conserva gli handle degli antenati della directory di stato. Verifica gli identificativi della catena rispetto ai valori attesi e confronta l'identità dell'handle del blocco già acquisito. L'handle deve riferirsi a un file ordinario, con un solo link e senza cancellazione pendente.

Su una replica NTFS, il caso esatto passa. Sono respinti una directory sostituita, un file di blocco diverso e un hard link aggiuntivo al file corretto. Le due repliche coincidono e non creano prenotazioni. Il collaudo usa gli handle effettivi della Windows API e il lettore d'identità R11 fissato per SHA-256.

Il chiamante deve esercitare la verifica sul proprio handle esclusivo prima di leggere o scrivere i record R4. La prova non attesta le ACL canoniche o i pin operativi e non installa il componente. Nessun accesso allo stato canonico e nessun avvio PixInsight.

Riproduzione con collauda.py, il coordinator.py della candidata comune R11/F06 fissato nel codice e un nuovo percorso JSON.