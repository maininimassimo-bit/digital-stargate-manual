# BKL-046 · Risposta originale, custodia e rilascio R4 in replica

Il banco esegue il canale padre Python originale dopo il binding della sua identità. Il provider candidato pubblica lo ZIP e il rendiconto su NTFS e produce la prova nella risposta formale di uscita. Node passa al custode il documento restituito dal padre. Il custode confronta identità e impronte, trattiene gli handle e applica il rilascio soltanto dopo l'uscita del padre a zero.

| Caso | RELEASE emessi | Attivo trattenuto | Ricevuta |
| --- | ---: | --- | --- |
| Integro | 1 | No | Sì |
| Rendiconto alterato prima dell'uscita del padre | 0 | Sì | No |
| Rendiconto alterato dopo l'uscita del padre | 1 | Sì | No |
| File sostituito dopo l'uscita con stessi byte | 1 | Sì | No |
| Prova legata a prenotazione diversa | 0 | Sì | No |
| Tentativi di mutazione e rinomina durante il rilascio | 1 | No | Sì |
| Conferma persa dopo il rilascio | 1 | No | Sì |

Nel caso di conferma persa il chiamante resta senza esito confermato. Il banco osserva la ricevuta direttamente nel registro di replica e verifica il rifiuto di un nuovo invio. Nei casi trattenuti verifica i byte originali del record attivo.

La factory del banco parte da uno stato sintetico successivo all'uscita del testimone. I comandi status, prepare, release ed exit attraversano il loop Python candidato. Prepare usa la finalizzazione del provider con uno snapshot sintetico. Il trasporto Node di prova conserva e passa le risposte originali e usa l'owner e l'adattatore candidati con l'identità di milestone BKL-051 codificata in quei sorgenti. Il custode e il registro sono isolati su O:. Restano da integrare launcher di produzione, trust, pin e regole del piano, con revisione indipendente prima di una richiesta reale.

Riproduzione su DSG-Shared, da copia estratta, con Node del runtime Codex:

    node banco.cjs replica.json O:\dsg-shared-runtime-v3