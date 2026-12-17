# BKL-051 F06 · Preparazione dell'attestazione di fiducia

I servizi di firma MARS installati su DSG-Shared riguardano il flusso BKL-046. Per F06 occorrono le quattro chiavi pubbliche Ed25519 assegnate ai ruoli ARB, RQ, Owner e supervisore. La preparazione usa solo i file PEM pubblici e controlla che i revisori abbiano identità distinte e che ogni ruolo abbia una chiave diversa. Il controllo usa il verificatore congelato sulla candidata e sui materiali F06 effettivi.

Su DSG-Shared, eseguire `node prepara.cjs input.json nuova-cartella`. Il JSON di ingresso contiene `notBeforeUtc`, `expiresUtc` e l'oggetto `roles` con le proprietà `ARB`, `RQ`, `OWNER`, `SUPERVISOR`. Per ciascun ruolo impostare `principal` nel formato `autorità:identità` con caratteri ASCII minuscoli e `publicKeyFile` col percorso del PEM pubblico. I percorsi relativi partono dalla cartella del JSON. Usare orari UTC ISO 8601 terminanti in Z, con una finestra valida al momento della preparazione.

La nuova cartella conterrà `trust.json` e `attestation.json` canonici. La risposta restituisce gli SHA-256 e le quattro impronte. Serve poi un commit nel percorso `docs/project/bkl051-f06-trust/`. Il titolare, dopo aver verificato le assegnazioni di ruolo, pubblica sulla PR la riga `DSG BKL051 F06 TRUST V1 <commit-40-caratteri> <sha256-attestation.json>`. I due valori devono essere minuscoli. [PR #659](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659)

Il collaudo con chiavi temporanee ha prodotto byte identici in due preparazioni e ha verificato sei rifiuti. L'attestazione Owner, le revisioni ARB e RQ, il mandato e l'ammissione R4 restano passaggi distinti.
