# BKL-046 MARS DECam v4 · firmatario con verifica prima della custodia

Il firmatario associa l'emissione dei due mandati alla catena
revisionata, alla prenotazione R4 e ai riscontri del padre e
dell'osservatore. Nel ramo operativo richiede l'attestazione
del trust, un servizio verificato dal broker e il token
ristretto operatore. Il processo Python che verifica il token
eredita il token dal firmatario Node. La custodia DPAPI viene
aperta alla prima richiesta che ha superato i controlli del
firmatario. Per ogni firma, il servizio viene verificato prima e
dopo l'operazione.

Su DSG-Shared, il ramo operativo ha respinto l'attestazione
pendente e il token interattivo. Tre prove separate hanno
respinto servizio assente, materiale di avvio difforme e
perdita del servizio prima della firma, tutte con zero
letture della custodia.

Il ciclo con padre originale in replica e named pipe Win32
ha usato una custodia DPAPI effimera. Verifica sia la chiusura
e il rilascio del caso valido sia il trattenimento sul riuso
della prova grafica. Il banco conserva separatamente le
impronte dei rapporti e i contatori di accesso alla custodia.
La qualifica sotto il servizio installato e l'ammissione
canonica restano da eseguire. Nessun avvio PixInsight.

Il banco `collauda.cjs` accetta gli stessi ingressi del
collaudo `BKL046-MARS-DECam-Ciclo-Pipe-V4-20261210`.
`collauda-rifiuti.cjs` verifica i tre rifiuti prima
dell'apertura della custodia.
