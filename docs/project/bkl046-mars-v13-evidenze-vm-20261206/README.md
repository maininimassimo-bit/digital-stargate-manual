# BKL-046 · Evidenze MARS v13 su DSG-Shared

La candidata integra il preflight grafico, la verifica della finestra originale e la consegna al processo padre del permesso di chiusura. Sono disponibili due sequenze con manifest separati. Entrambe conservano lo stato di candidata e sono respinte dal controllo di produzione.

| Evidenza | Esito verificato |
|---|---|
| Preflight su finestre Qt nella sessione interattiva | Due casi. La richiesta coerente è stata accettata. La richiesta alterata è stata respinta prima della firma. |
| Chiusura ordinaria delle finestre Qt | Quattro uscite con codice 0. In tutti i casi è stata verificata la scomparsa della finestra originale. Un primo tentativo si è fermato con errore generico prima della pubblicazione della decisione. |
| Scadenza del permesso | Il `COMPLETE` firmato vincola la scadenza monotona del produttore. Il ricevente conserva il limite più breve. Con arretramento simulato dell'ora civile, il limite effettivo non si è esteso. |
| Ricezione del permesso | I processi Node e Python hanno scambiato il permesso sul canale reale. Python ha respinto l'uso tardivo con l'ora civile ancora valida. La guardia dell'attuatore PowerShell è stata provata in isolamento. |
| Collaudo del servizio ristretto in Sessione 0 | Predisposti il servizio temporaneo, la chiave DPAPI di test e il canale richiesta/risposta. Verificati 21 file della distribuzione e 2.288 componenti Qt. La preparazione non attesta un'esecuzione con privilegi. |

Le prove grafiche hanno usato chiavi e prenotazioni di test. Servono ancora il collaudo del servizio ristretto, il collegamento al servizio di produzione con autorità attestate, le revisioni ARB e RQ del pacchetto completo e l'ammissione R4 per la prova nativa. PixInsight è rimasto chiuso nelle prove citate.

Le misure offline sui FITS candidati di Orione e M20 sono documentate nella [PR #627](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/627). Le verifiche grafiche e il contrasto nei FITS candidati non attestano una chiusura scientifica.
