# BKL-046 MARS v12 · Chiusura Qt, custodia e inventario processi

I due collaudi ripetuti su DSG-Shared collegano il testimone grafico, la chiusura ordinaria ricevuta una sola volta, l'uscita a zero osservata sullo stesso handle, il mandato di riconciliazione e il controllo dell'inventario dei processi sotto il lock della replica. Il controllo interroga Windows durante la riconciliazione. Un processo ausiliario reale aggiunto alla lista dei processi da escludere ha bloccato la transizione prima della ricevuta. Alla sua uscita ordinaria la stessa replica ha ripreso usando le prove già custodite. Una rilettura ha restituito la medesima impronta.

Un'esecuzione di preparazione è stata fermata in modo conservativo da una presenza nell'inventario osservato. Il PID che ha prodotto il rifiuto non è stato attribuito. La diagnostica è stata estesa per registrare eventuali PID presenti in una nuova lettura. Le due serie successive hanno superato tutti i controlli previsti, senza allentare la regola di assenza.

I processi grafici chiusi sono testimoni di laboratorio. Le firme usano chiavi effimere. La procedura non modifica i record canonici, non richiede ammissione R4 e non avvia PixInsight. Sul registro reale permane la prenotazione originale. Per autorizzare il recupero servono la revisione del programma esatto e il mandato operativo sull'istanza e sulla prenotazione canoniche.
