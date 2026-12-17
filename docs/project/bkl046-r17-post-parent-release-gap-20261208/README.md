# BKL-046 · Verifica dell'archivio fra uscita del padre e rilascio R4

Il banco collega i metodi del provider candidato BKL-046 all'adattatore Node e al custode R18 R2. Usa in replica l'owner Node con il percorso BKL-051 e la sua identità di milestone. Il figlio Python rappresenta il padre originale sul canale FD3/FD4/FD5, esercita il provider su NTFS e produce la risposta formale di prova. Il registro R4 è temporaneo su O:.

| Scenario | Comandi RELEASE | Attivo trattenuto | Ricevuta |
| --- | ---: | --- | --- |
| Archivio integro | 1 | No | Sì |
| Rendiconto alterato prima del controllo finale del padre | 0 | Sì, bytes originali | No |
| Stessa alterazione dopo l'uscita a zero del padre | 1 | No | Sì |

Nel terzo caso il controller altera il rendiconto dopo avere osservato la chiusura del padre, verifica i nuovi byte e solo allora chiama il normale rilascio. Il custode conferma la transizione del registro e l'owner rilegge la ricevuta. Questa ricevuta attesta il rilascio, mentre il contenuto permanente è già difforme. Un semplice nuovo controllo prima del rilascio lascerebbe ancora un intervallo scoperto. La correzione deve mantenere la custodia di identità e byte oltre l'uscita del padre fino all'esito di RELEASE, con il vincolo alla stessa prenotazione e gestione esplicita dell'esito incerto.

Il codice scientifico e il trasporto formale del piano sono sostituiti da una replica controllata. Nessun accesso al registro canonico, nessuna ammissione di produzione e nessun avvio PixInsight.

Riproduzione su DSG-Shared, da copia estratta, con Node del runtime Codex e il CPython il cui percorso e SHA-256 sono fissati nel banco:

    node banco.cjs replica.json O:\dsg-shared-runtime-v3