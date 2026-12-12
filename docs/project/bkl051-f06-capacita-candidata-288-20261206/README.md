# BKL-051 F06 — capacità della proposta a 288 acquisizioni

Il roster per revisione contiene due sessioni da 144 slot. Venti XISF storici a dimensione piena riletti in precedenza occupano 11.895.808 byte ciascuno. Con questa dimensione una campagna richiede circa 3,43 GB per i soli XISF e due copie richiedono 6,85 GB. Registri, temporanei e diversa dimensione degli header futuri restano fuori da queste cifre.

O: espone circa 5,95 GB liberi. La quota per una campagna lascia 2,52 GB prima dei costi aggiuntivi; due copie superano la disponibilità di circa 904 MB. La radice K: visibile al guest è un volume separato da 256 MiB. La sottocartella di lavoro BKL-051 su K: risolve invece sullo stesso volume di 6 TB fisici delle condivisioni di lavoro e archivio dedicato. Quel volume riportava circa 5,58 TB liberi in entrambe le letture. Le due condivisioni condividono la stessa capacità fisica.

Il controllo ha interrogato capacità e identità del volume in sola lettura. Le due misure riproducono il dimensionamento, mentre lo spazio libero del volume condiviso è variato di 4 KiB fra le letture. Restano da verificare la scrittura dalla catena che acquisirà i dati, la camera nella VM e il monitor fisico. Nessuna configurazione di produzione e nessun gate sono stati modificati.
