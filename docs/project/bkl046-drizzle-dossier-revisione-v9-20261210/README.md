# BKL-046 Drizzle. Dossier per revisione e distribuzione v9

Il pacchetto da esaminare è quello pubblicato nel commit `92b3af2596b340cef0db27a0a3510108eb4c6147`. Il suo descrittore riguarda la prova tecnica del layout, il controllo dei 12 byte attesi e la chiusura del processo originale sotto R4. Nessuna chiamata a DrizzleIntegration è prevista da questo descrittore.

| Oggetto | SHA-256 |
|---|---|
| Archivio v9 | `63076d57086cf5eccaf832bf180917bd4afe4d9aaff9721f06be6f92130ee8be` |
| Soggetto | `c611e97fe608e00da6918f66950ba2c3106fb6c70cdaa029a49198dde5acd279` |
| Descrittore | `f1818ed07f7cd2049c0352af944f474e9298c95305167d881757a2787aef8703` |

Il dossier di consegna comprende `trust.json` con tre chiavi pubbliche distinte, `ARB.json` e `RQ.json` in formato `BKL046_DRIZZLE_EXACT_REVIEW_V2`, `DEPLOY.json` in formato `BKL046_DRIZZLE_EXACT_DEPLOYMENT_V2` e `provider-enrollment.json` in formato `BKL046_DRIZZLE_PROVIDER_ENROLLMENT_V4`. RQ deve vincolare l'impronta di ARB. Il mandato deve vincolare entrambe le approvazioni, il provider, R4 e l'iscrizione. La custodia deve attestare l'impronta di `trust.json` tramite un canale autenticato per questo soggetto.

Su DSG-Shared, eseguire `node verifica.cjs <candidate-dir> <candidate-zip> <review-dir> <attested-trust-sha256>` usando percorsi assoluti. Il verificatore rilegge l'archivio e tutti i membri, controlla il perimetro e le firme e ripete la rilettura di autorità e iscrizione. Non accede a chiavi private e non installa il profilo.

Due prove con chiavi effimere hanno verificato l'intera sequenza e il rifiuto di sei varianti difformi. La qualifica sul fascicolo di produzione richiede le firme autentiche. Il profilo operativo e l'ammissione R4 restano passaggi distinti.
