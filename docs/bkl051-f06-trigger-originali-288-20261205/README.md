# BKL-051 F06 · Verifica congiunta Trigger Out e originali XISF

Il controllo combina la rilettura degli export Trigger Out con quella degli header e dei flussi XISF completi. Richiede gli stessi byte di roster e telemetria ai due verificatori, una corrispondenza esatta fra sessione, slot, nome e SHA-256 dell'immagine, e ingressi distinti per i registri del dispositivo e per i documenti sorgente. Le impronte del piano, dei registri e delle associazioni sono incluse nel rapporto.

Due esecuzioni hanno confrontato 288 eventi e 288 XISF sintetici con rapporto identico. Il banco ha respinto una modifica all'ultimo byte di un XISF e la sostituzione di un nome nella mappa degli slot già verificata. Anche le classi di trattamento della riconnessione provengono dal controllo temporale calibrato.

Il controllo riguarda integrità e associazione degli originali forniti e opera fuori dal launcher installato. Restano da qualificare la provenienza strumentale, la calibrazione reale e i limiti fisici del piano per questa catena. Nessuna ammissione R4 né esecuzione PixInsight.
