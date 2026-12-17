# Confini NTFS effettivi del coordinatore su DSG‑Shared

Due letture coincidenti con il token ordinario di DSGSetup. La prova chiede singoli diritti con `OPEN_EXISTING` e chiude gli handle. L’impronta di `CURRENT.json` coincide con quella storica prima e dopo. Il codice 0 indica che l’apertura è riuscita. Il codice 5 indica che Windows ha negato quel diritto. La prova non effettua scritture, rinomine o modifiche ai descrittori.

| Oggetto | DACL protetta | DSGSetup proprietario | Modify ereditato da Authenticated Users | WRITE_DAC | WRITE_OWNER |
|---|---|---|---|---:|---:|
| Cartella progetto su K: | No | No | Sì | 5 | 5 |
| Radice R4 | No | Sì | Sì | 0 | 5 |
| Registro storico `state` | No | Sì | Sì | 0 | 5 |
| Lock storico | No | Sì | Sì | 0 | 5 |
| `CURRENT.json` storico | No | Sì | Sì | 0 | 5 |
| Archivio R4 su O: | No | No | Sì | 0 | 5 |

Per il lock storico il token ottiene anche `FILE_WRITE_ATTRIBUTES`. La sola lettura del lock deve essere verificata insieme alle protezioni della proprietà e della DACL. Il confine da qualificare include l’archivio su O:, per il quale l’accesso `WRITE_DAC` riesce anche con un altro proprietario. La cartella progetto ammette la creazione di file e cartelle e l’apertura con `DELETE` sull’oggetto stesso. Il collaudo canonico dei ruoli deve verificare sia la protezione dei percorsi vincolati sia la continuità dei diritti di creazione sul progetto e sulle cartelle sorelle autorizzate.

Questo riscontro riguarda il token ordinario attivo. I diritti dei ruoli di servizio di produzione richiedono un’osservazione sotto i rispettivi token Windows.
