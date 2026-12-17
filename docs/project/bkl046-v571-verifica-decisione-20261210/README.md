# BKL-046 · verifica della decisione di consegna v571 / v1.146

Il controllo lega la bozza storica di consegna alla destinazione
privata attuale. Rilegge le due copie fisiche della capsula e del JSON
interno in streaming. Verifica prima e dopo l'impronta della platea
osservabile tramite GitHub e inventaria gli asset con il nome esatto.
La rilettura ha trovato le due copie conformi, la platea attesa e
zero asset corrispondenti.

Se viene usato un commento su un issue della destinazione privata,
il controllo verifica l'autore con il suo ID GitHub e l'associazione
OWNER, il repository e l'issue. Rilegge il commento alla fine e ne
confronta identità, data di modifica e impronta. La decisione deve
legare i byte esatti, l'identità della destinazione, la platea, la
finalità, i vincoli d'uso e i riferimenti per la verifica dei contenuti
misti e degli identificativi locali. Conservare tali riferimenti
nel canale privato.

Il formato automatico accetta un solo blocco JSON con schema
`BKL046_V571_DISTRIBUTION_DECISION_V1`. Riutilizzare `subject` della
bozza e i campi `repository`, `id`, `visibility` e `audienceSha256`
di `destination`. Aggiungere `approved` booleano, `purpose`,
`useRestrictions`, `mixedContentEvidence` e `localIdentifiersEvidence`
come elenchi di coppie `reference` e `coverage`, e `ifScopeChanges`
con valore `HOLD`. Lo strumento può assistere la verifica di questa
modalità. Una decisione ricevuta per altro canale autenticato richiede
la verifica delle stesse informazioni.

Eseguire `verifica.py` con lo ZIP della bozza, il verificatore storico
di consegna GitHub e i due ZIP della capsula. Se esiste già il commento
privato, passare anche `--issue` e `--comment` con gli ID corrispondenti.
La prova `collauda.py` usa dati e API simulati. Controlla l'esito in
attesa, quello con riferimenti attribuibili e undici rifiuti, tra cui
autore difforme, commento modificato e platea cambiata durante la lettura.

La ricevuta tecnica non attesta la copertura dei diritti, che va
verificata sulle evidenze richiamate. Nessun caricamento, nessuna
pubblicazione della capsula e nessuna invocazione del publisher storico.
