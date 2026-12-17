# BKL-046 · Conoscenza e rendiconto v338

Il registro conserva i 4.920 requisiti e i 14.521 criteri di tracciabilità. Restano aperti i 25 assi scientifici in sette famiglie e i 19 criteri finali dell'Owner. Due consolidamenti indipendenti producono gli stessi file. [Conoscenza v338](finali/conoscenza-v338.json) · [Rendiconto v338](finali/rendiconto-v338.json)

## Evidenza scientifica su M20

Sul supporto comune di 14 coppie lunari e cinque controlli, la differenza di incremento fra le due scale, calcolata sui secondi momenti, è +8,10 DN² nelle coppie lunari e +8,24 DN² dopo la correzione per la struttura condivisa. La mediana dei controlli dopo correzione è −3,84 DN². La sensibilità a ±0,1 mag lascia il residuo lunare mediano tra +7,14 e +10,66 DN². La precedente mediana di +31,51 DN² usa il quadrato della MAD riscalata. Le differenze di PSF e di campionamento sub-pixel restano aperte. [Secondi momenti e covarianza](../bkl046-ztf-m20-cross-visit-covariance-20261208/README.md) · [Misura robusta](../bkl046-ztf-m20-extended-shared-noise-support-20261208/README.md)

## Catena MARS e coordinatore R18 R2

L'orientamento con testimone grafico e l'associazione del piano sono stati collaudati in replica. Il pacchetto da 165 file ha riallineato 57 impronte della sonda e ha respinto un CURRENT alterato ai due ingressi. I processi separati dei firmatari hanno recuperato le ricevute di prova dal registro NTFS senza rifirmare. Le ricevute restano circoscritte alla replica. [Orientamento](../bkl046-mars-v9-r18-r2-orientation-replica-20261208/README.md) · [Riallineamento](../bkl046-mars-v9-r18-r2-pin-rebind-replica-20261208/README.md) · [Custodia delle ricevute](../bkl046-r18-r2-integrated-receipt-custody-20261208/README.md)

L'osservazione su DSG-Shared registra zero ricevute SCM, PixInsight chiuso e nessuna richiesta di ammissione. Restano da qualificare il servizio e la custodia con i token reali, verificare l'attestazione autenticata per la policy comune, ottenere le ricevute operative e revisionare il launcher vincolato a quelle ricevute. Le prove native richiedono l'ammissione R4. [Osservazione](osservazione.json) · [Attestazione proposta](../bkl046-r18-r2-public-trust-candidate-20261208/attestazione-da-pubblicare.txt)

## Consegna

La distribuzione integrale del v571 resta aperta. Il suo contenuto e la sua impronta restano vincolati al rendiconto precedente. Il manifest delle fonti v338 registra commit, percorso, SHA-256 e identificatore Git. Per riprodurre il consolidamento con l'archivio estratto, eseguire il generatore con la directory estratta e una directory di uscita nuova. [Fonti](fonti.json) · [Generatore](consolida.py) · [Rendiconto precedente](../bkl046-rendiconto-v337/README.md)