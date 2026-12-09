# Consegna del pacchetto F06 rigenerato alle revisioni R4

`consegna.cjs` usa il congelamento con impronta verificata, che scopre e acquisisce l’attestazione sulla PR #659 e verifica anche un pacchetto già presente. In assenza dell’attestazione restituisce lo stato di attesa. Quando il pacchetto è disponibile, rilegge i due documenti per la revisione dalle posizioni previste su O:, li verifica contro le impronte del congelamento e prepara il testo esatto destinato ad ARB. Il testo è una proposta per la revisione.

`componi.cjs` richiede entrambe le ricevute firmate sul nuovo documento comune e verifica il riferimento della ricevuta RQ alla ricevuta ARB. Confronta il pacchetto F06 con il riferimento congelato. I due manifest Python cambiano con l’attestazione e la posizione del pacchetto. Il runtime, il loader, il bootstrap e le 23 impronte del launcher devono coincidere. I 17 componenti comuni mantengono le impronte congelate. Il documento comune cambia il riferimento all’impronta F06.

Il catalogo prepara in memoria CURRENT, selettore, identità del registro e intento di pubblicazione, a partire dal riscontro dei due blocchi e dalle due revisioni. L’installazione richiede ancora il mandato di produzione e la verifica dei blocchi sul registro reale.

Il collaudo ha rigenerato un pacchetto con materiale di prova, verificato 17 componenti e attraversato 24 fasi del mandato di prova. Ha respinto 18 casi, fra cui il precedente pacchetto, una revisione ARB sul documento storico, il cambio di sequenza e il collegamento RQ mancante o alterato. La verifica su DSG-Shared ha restituito `WAITING_FOR_OWNER_F06_MARKER`. PixInsight è rimasto chiuso e il gate è rimasto invariato.
