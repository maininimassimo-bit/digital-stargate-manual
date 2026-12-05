# BKL-046 · Chiave candidata per la disposizione MARS v334

La chiave Ed25519 è vincolata al candidato per la stessa disposizione v334 già revisionata. La custodia DPAPI è locale a DSG-Shared, nell’account DSGSetup. Un secondo processo con lo stesso account ha riaperto il blob e firmato una sfida con dominio dedicato. Il verificatore ha accettato la sfida originale e respinto l’uso della firma con un nonce diverso.

Il nuovo trust candidato conserva le chiavi pubbliche ARB e RQ del pacchetto storico. Solo la chiave pubblica dell’emittente cambia. Il riscontro riporta le impronte del trust candidato e della richiesta da attestare. La chiave privata rimane nel profilo locale. Per la produzione serve la conferma del trust tramite il canale autenticato previsto e la successiva installazione protetta. La chiave candidata non è registrata nel trust di produzione e il registro canonico è invariato. [Ingressi per l’emissione](../mars-v334-passaggio-emittente-20261203/README.md)
