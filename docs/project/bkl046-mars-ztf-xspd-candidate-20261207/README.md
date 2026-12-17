# BKL-046 MARS/ZTF — profilo XSPD candidato per SPFC

Il profilo candidato esporta il catalogo dall'istanza isolata, verifica la corrispondenza con i 262 filtri di fabbrica, combina il solo frammento ZTF r e riesporta. Il verificatore indipendente richiede tutte le voci precedenti, i 3.203 campioni ZTF r e la QE unitaria che copre tutta la banda. La ricevuta collega entrambi i file esportati e il frammento.

Prima di SPFC si può confrontare una nuova esportazione con la ricevuta della configurazione. Il confronto semantico tollera una diversa data di esportazione e rifiuta una QE modificata o una ricevuta estranea. Il banco verifica anche la perdita di ammissione, il profilo non isolato, la collisione e il rifiuto del merge. Due esecuzioni hanno prodotto lo stesso riscontro.

Le curve e il catalogo installato sono stati letti realmente. L'API FilterManager e le esportazioni erano simulate. Restano da integrare la rilettura nel launcher e provarne l'applicazione effettiva nella sessione nativa ammessa da R4. Nessuna modifica al profilo PixInsight, ammissione canonica o chiusura scientifica.
