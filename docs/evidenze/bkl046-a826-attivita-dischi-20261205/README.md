# BKL-046 · A826 · Attività del guest e dischi di lavoro

Nel campione del 5 dicembre alle 15:50–15:51 UTC, il processo con
identità legata alla ricevuta di avvio ha consumato 60,797 secondi CPU
in 30,177 secondi di parete. I contatori di processo sono aumentati
di 12.591.104 byte in lettura e 28.004.352 byte in scrittura.
L'ultima scrittura è cambiata sia per il disco di lavoro QCOW2
sia per il disco usato come swap dal guest. Il log seriale è rimasto
della stessa lunghezza e privo di un marcatore di fine ricetta.

Il campione dimostra attività del guest e del suo storage. I byte dei
contatori sono aggregati per processo e il riscontro non localizza
lo stadio interno della ricetta o il tempo residuo. Il processo
originale è rimasto in esecuzione. SHA-256 del riscontro
9e7d94d254db152805e40a0e79711778d6611f4b7b147a375dfb9a975ad9dd51.
