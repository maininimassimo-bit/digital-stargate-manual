# BKL-046 MARS v12 · Controllo di identità e assenza dei processi

Due osservazioni identiche, sotto lock esclusivo e con i record canonici aperti in lettura, confermano l'identità di PixInsight originale, la sua finestra, la corrispondenza dei record e l'assenza degli antenati registrati. Il controllo di assenza rifiuta la riconciliazione finché l'istanza originale è presente. Nessun input è stato inviato alla finestra e nessun record è stato scritto.

L'inventario usa una fotografia dei processi Windows e viene confrontato con CIM per confermare la presenza di un processo di sistema nella sessione 0. La query diretta della sessione del processo System non è disponibile con il token ordinario. La validazione usa il manifest di identità canoniche già archiviato. [Fotografie dei processi Windows](https://learn.microsoft.com/en-us/windows/win32/toolhelp/snapshots-of-the-system)

Un processo figlio ausiliario è stato rilevato mentre era vivo. Dopo la sua uscita ordinaria il controllo ha verificato l'esito sullo stesso handle e l'assenza in due fotografie consecutive. Il controllo riguarda un istante e non sostituisce il lock, la custodia del testimone o il mandato. L'uso reale richiede ancora l'integrazione nel programma candidato da revisionare.
