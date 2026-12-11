# BKL-046, attestazioni collegate alla ripresa del testimone R18

Il banco collega la creazione sospesa e il recupero del custode alle attestazioni del journal. Due processi Node distinti generano le chiavi Ed25519 effimere. Il primo firma la preparazione dopo la scrittura del record di consumo. Il secondo riceve il sigillo della ricevuta solo dopo che il custode ha chiamato ResumeThread, ha verificato il ritorno pari a 1 e ha scritto la ricevuta su NTFS. Un processo separato verifica le firme e avvia il lettore in sola lettura.

| Caso | Attestazione di ritorno | Riscontro autenticato | Testimone osservato |
| --- | --- | --- | --- |
| Nominale | Presente | Ritorno registrato | Eseguito |
| Arresto dopo il consumo, prima della chiamata | Assente | Esito indeterminato | Rimasto sospeso |
| Arresto dopo la chiamata, prima della ricevuta | Assente | Esito indeterminato | Eseguito |
| Arresto dopo la ricevuta firmata, prima della risposta | Presente | Ritorno registrato | Eseguito |

Il controller trasporta i messaggi dai processi originali e verifica che il testimone corrisponda a PID, ora di creazione e identità del lock. I tre record di prenotazione mantengono le impronte e ogni esito lascia la prenotazione trattenuta. Il processo di recupero non modifica il journal.

I due firmatari hanno PID distinti e condividono il token del banco. Il contesto di boot è sintetico e il controller rimane la fonte fidata della replica. Restano da qualificare la custodia delle chiavi con identità SCM separate, il canale operativo, il salvataggio delle attestazioni oltre la vita del controller e il recupero dopo la perdita dell'alimentazione. Per riprodurre usare Python del firmatario su DSG-Shared con -I -S -B e collauda.py. Due esecuzioni hanno prodotto lo stesso riscontro aggregato.

[Recupero alla ripartenza](../bkl046-r18-resume-recovery-20261208/README.md) · [Attestazioni del journal](../bkl046-r18-signed-journal-evidence-20261208/README.md)

ARB e RQ hanno riprodotto i quattro casi da copie indipendenti in DSG-Shared. I verbali fissano le impronte del banco, del ponte e del rapporto. RQ fissa inoltre quella del verbale ARB.
