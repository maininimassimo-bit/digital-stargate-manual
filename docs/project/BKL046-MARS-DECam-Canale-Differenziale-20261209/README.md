# BKL-046 MARS DECam · mandato sul canale del padre

Il controller Node verifica i pacchetti Ed25519 e lega il consumo monouso al processo Python originale. Il client Python invia l'oggetto prodotto dal renderer, controlla il digest della risposta rispetto alla richiesta e passa il mandato al launcher custodito. Il controller verifica di nuovo l'identità del padre dopo la risposta del firmatario.

Su DSG-Shared il collaudo ha usato pipe reali, il verificatore Ed25519 candidato e un registro monouso temporaneo su O:. Il testimone ha ricevuto lo script protetto e ha restituito il codice 37. Il controller ha consumato il mandato una sola volta e ha rifiutato il riuso. I quattro casi negativi coprono una firma valida su un payload diverso, la perdita del padre logico durante la firma, una risposta alterata e un firmatario oltre la scadenza.

Le quattro chiavi del collaudo erano effimere. Le approvazioni, il profilo e l'osservazione della prenotazione R4 erano di prova. Restano da integrare l'osservatore protetto R4, il profilo Gaia verificato e la chiusura del processo PixInsight effettivo. Il collaudo non ha avviato PixInsight né richiesto un'ammissione reale.
