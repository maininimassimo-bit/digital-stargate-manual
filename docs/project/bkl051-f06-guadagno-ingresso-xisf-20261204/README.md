# BKL-051 F06 · Dagli XISF e dal monitor all’intervallo di guadagno

L’ingresso rilegge gli originali XISF e li collega al registro del monitor tramite gli header verificati. Il piano fissa la distanza massima tra flat e dark. Per ogni livello il manifesto dichiara matchedDarkPairByFlat, una lista di indici da zero che abbina ogni coppia flat a una coppia dark distinta e comprende tutte le coppie dark. La corrispondenza tra le due esposizioni all’interno di ogni coppia è esplicita e si verifica sul tempo di inizio dei quattro originali.

Il lettore verifica l’identità del file e gli SHA-256 integrali e degli header. L’ingresso respinge inoltre i pixel riutilizzati con header differenti. Le finestre del monitor usano gli stessi header e l’intervallo di sincronizzazione. I limiti razionali dell’illuminazione e del guadagno sono scritti nel rapporto senza arrotondamento. La soglia maxPairGainRelativeSpan è una frazione relativa, per esempio 0,0025 corrisponde a 0,25%. maxMatchedFlatDarkSeconds è in secondi. Il rapporto associa ogni misura alle impronte dei quattro originali.

Il banco rilegge 24 XISF sintetici a dimensione piena, distribuiti fra due sessioni, e calcola sei intervalli di guadagno. Respinge cinque casi separati, compresi lo scambio dei due dark che fa superare il limite a un abbinamento, una coppia dark fuori indice, il piano difforme, il registro assente e un byte dei pixel alterato. Le due repliche producono lo stesso rapporto.

Per il collaudo operativo offline, ingresso.py riceve --root, --plan, --plan-sha256, --sessions, --sessions-sha256, --monitor-dir, --numpy-dir e --out. I registri si chiamano SHA-256.json, usando l’impronta indicata per ciascuna sessione. Le dipendenze in directory adiacenti sono fissate per hash. Le impronte del piano e del manifesto vanno confermate via canale autenticato.

Il controllo certifica le relazioni e il calcolo condizionato ai dati in ingresso. Provenienza della camera e del monitor, adeguatezza delle soglie, incertezza empirica e ripetibilità restano verifiche del piano reale. Nessuna prova PixInsight è stata eseguita.

- [Limiti del monitor e sincronizzazione](../bkl051-f06-illuminazione-inviluppo-20261204/README.md)
- [Sensibilità del guadagno all’illuminazione](../bkl051-f06-guadagno-incertezza-monitor-20261204/README.md)
