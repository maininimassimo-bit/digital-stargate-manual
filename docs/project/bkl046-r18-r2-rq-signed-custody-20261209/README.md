# BKL-046 | Attestazione di avvio firmata dal custode R18 R2 in replica

Il custode firma una busta Ed25519 che contiene l'impronta del contesto, PID, FILETIME di creazione, volume e FileId NTFS del lock. La busta passa sulla pipe del firmatario. La chiave pubblica del custode proviene dal contesto verificato per SHA-256 ed è distinta dalle chiavi ARB, RQ e del testimone. La chiave privata effimera resta su un file del banco, fuori dalla pipe.

Il testimone legge PID e FILETIME dal padre effettivo e volume e FileId dall'handle NTFS duplicato. Verifica contesa e corrispondenza al percorso atteso. Verifica firma e corrispondenza esatta della busta con quei valori e il contesto prima di aprire la propria chiave di attestazione. Dopo il ritorno del testimone il proxy rilegge l'identità di processo e lock prima di consegnare l'attestazione al firmatario. [GetProcessTimes](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getprocesstimes)

Il banco estende gli undici scenari della v4. Una firma con un bit alterato, una firma con una chiave estranea e una firma valida su un contesto difforme sono state respinte con la ricevuta ARB intatta. Per tutti e tre il banco verifica zero firme RQ e l'assenza di intento e ricevuta.

Il collaudo usa chiavi effimere e processi cooperanti nello stesso contesto Windows. La busta di custodia viene verificata in memoria. Per aggiungerla all'evidenza recuperabile dopo un'interruzione bisogna collegarla alla busta di intento e qualificarne la rilettura. Il contesto è fissato dal banco. Restano da qualificare la custodia delle chiavi fra identità SCM separate e la fiducia operativa. Nessuna modifica al registro canonico, nessuna ammissione R4 e nessun avvio PixInsight.

Riproduzione su DSG-Shared con collauda.py, usando il Python del firmatario e le opzioni -I -S -B.
