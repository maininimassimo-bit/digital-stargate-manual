# R4 · Rilettura con handle Windows esclusivo

L'osservatore apre `state/host.lock` in sola lettura con condivisione zero e verifica le identità NTFS della catena delle directory e del lock. Mantiene aperti gli handle durante due riletture dei 23 elementi del catalogo, compreso `RegistryIdentity` nella vista a 64 bit del registro di sistema. Rileva l'eventuale `active.json`, verifica che le riletture coincidano e rilascia il blocco all'uscita.

Il test su NTFS ha verificato la contesa con codice Windows 32, la riapertura dopo il rilascio, il riconoscimento del lock in sola lettura e di una prenotazione presente, e il rifiuto di un'identità diversa, di un percorso fuori ambito e di un valore di registro variato fra le letture. Sul coordinatore di DSG-Shared, le quattro impronte precedenti coincidono con la baseline. Gli altri 19 elementi sono assenti, inclusi i tre documenti firmati e `RegistryIdentity`. Al momento della lettura `active.json` era assente.

Il riscontro vale per l'intervallo in cui l'osservatore deteneva il blocco. Per la ripresa di produzione servirà mantenere la custodia fra osservazione e pubblicazione e verificare il mandato e l'identità dell'archivio. L'osservatore non modifica file o registro e non richiede ammissioni.
