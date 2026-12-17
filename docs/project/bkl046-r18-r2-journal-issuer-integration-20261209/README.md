# BKL-046 | Firma RQ di replica con registro di consumo

Il banco v9 integra il registro di consumo nell'emittente RQ di prova. Il registro su C: conserva una riga di iscrizione e una riga di consumo firmate con una chiave Ed25519 effimera. Le firme vincolano il contesto, il lotto, la sequenza e l'impronta della riga precedente. Le righe di prova vengono preparate prima dell'esecuzione. Il firmatario usa un processo separato con token ristretto per leggere l'identità NTFS del registro e verificarne le firme. Un altro processo impersona il custode e dispone del solo accesso in aggiunta per scrivere il consumo.

Il firmatario ottiene l'attestazione del testimone, consuma il permesso monouso, sincronizza i due intenti e li verifica. Poi aggiunge il consumo con sincronizzazione, rilegge il registro e verifica nuovamente intenti e custodia. Soltanto dopo legge il materiale della chiave RQ effimera e invoca la firma. Riconoscere una ricevuta già esistente richiede anche il consumo autenticato. La rilettura di recupero non autorizza il rilascio del lotto.

Oltre ai 25 casi v8, la replica esercita questi quattro casi:

- Arresto con codice 74 dopo l'aggiunta del consumo e prima della firma. Il contatore resta a zero.
- Prima firma e pubblicazione verificate, rimozione dell'intento, della copia e della ricevuta, ripristino dello stesso permesso NTFS allo stato disponibile. Il registro firmato impone il blocco e il contatore resta a uno.
- Stesso ripristino con registro troncato. L'evidenza viene respinta e il contatore resta a uno.
- Ripristino del registro alla sola iscrizione lasciando una ricevuta esistente. La ricevuta viene trattenuta e il contatore resta a uno.

Le alterazioni sono esercitate dal proprietario della replica. I due ruoli usano token impersonati dello stesso utente e chiavi effimere. La perdita o il rollback coerente di registro, contesto e fascicoli insieme, la sostituzione concorrente dei percorsi, la perdita di alimentazione e la qualifica con identità SCM separate restano aperti. Il registro canonico, l'ammissione R4 e PixInsight restano fuori dal banco.

Per riprodurre usare il Python del firmatario con -I -S -B e collauda.py su DSG-Shared. Il banco richiede i sorgenti locali già pubblicati del lettore a token ristretto e dell'emittente comune, verificati per impronta.
