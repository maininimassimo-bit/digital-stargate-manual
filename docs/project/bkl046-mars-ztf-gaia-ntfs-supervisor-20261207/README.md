# BKL-046 MARS/ZTF — ricevuta Gaia v5 su pipe e NTFS reali

Il banco avvia il candidato PJSR v5 in Node con Gaia simulata. L'adattatore padre invia l'osservazione al supervisore Python tramite la pipe del processo. Python verifica l'identità della richiesta, il profilo e i conteggi dei 17 coni, crea la ricevuta in modo esclusivo e usa la custodia preesistente con un ruolo dedicato. Rilegge dallo stesso handle in uso per la verifica e passa al candidato il pin delle evidenze.

Nel caso nominale una seconda apertura in scrittura è respinta mentre la custodia è in corso. Il rilascio anticipato viene respinto e la riapertura riesce dopo l'uscita del Node originale. I casi con richiesta estranea, collisione di creazione e byte alterati si fermano prima di SPFC. La collisione lascia intatto il file preesistente. Due esecuzioni riproducono gli stessi byte.

Il banco esercita pipe, file e uscita reali su DSG-Shared, con Gaia, SPFC e ammissione simulati. Il ruolo e l'adattatore padre restano candidati per la composizione e la revisione del launcher nativo. Nessuna ammissione R4 o chiusura scientifica.
