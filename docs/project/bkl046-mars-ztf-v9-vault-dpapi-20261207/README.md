# BKL-046 MARS/ZTF v9 — vault DPAPI per i permessi

Il punto di ingresso del servizio verifica il SID di DSGMarsV13Operator, la Sessione 0 e il token ristretto. Accetta solo i corpi canonici START_NATIVE e CLOSE_NATURAL per Orion/M20. Una fonte protetta deve attestare i byte esatti prima che il vault legga il blob e di nuovo prima che restituisca la firma. Il codice verifica l'impronta del blob e la chiave pubblica risultante e mantiene aperto l'eseguibile Node verificato durante la firma. Ogni azione è firmabile una sola volta per istanza, nell'ordine previsto.

Il collaudo ha usato DPAPI CurrentUser e una chiave Ed25519 effimera. Ha verificato due firme e i rifiuti per ripetizione, ambito diverso, impronta del blob diversa, chiave pubblica diversa e osservazione modificata durante la firma. Il percorso destinato al servizio ha respinto esplicitamente il token ordinario prima della lettura del blob. Nessuna chiave di produzione è stata letta.

Restano il collegamento al servizio SCM e alla fonte protetta, la prova con il token ristretto effettivo e la revisione del pacchetto completo. PixInsight e il registro canonico restano fuori dal collaudo.
