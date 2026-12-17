# Prove pubbliche per i servizi BKL-046 MARS DECam

L'adattatore ricostruisce il trust dalle cinque prove di possesso originali e verifica che coincida con il trust pubblicato. Il servizio può usare un singolo file pubblico da installare nel runtime protetto e leggibile dai quattro ruoli. Ogni chiave privata resta nei depositi esistenti dei rispettivi ruoli.

Il collaudo ha confrontato il risultato con il verificatore originale. Su replica NTFS, AccessCheck con i quattro SID ristretti ha ammesso la lettura del verificatore e delle prove, respingendo scrittura, eliminazione e modifica della DACL. Ha anche respinto un file delle prove alterato. L'interrogazione GitHub dal token interattivo ha continuato a richiedere l'attestazione del titolare.

Il file delle prove è conservato su H e K con l'impronta SHA‑256 `a46564cb9dbd5747cf546b66841beaaf1bdc2e5fd588e231fe03a3aba57f9df7`. Il codice e il riscontro sono pubblicati senza i record contenenti SID locali. La replica qualifica i controlli sui byte e sulle ACL. La pubblicazione del runtime e il collaudo del servizio in Sessione 0 restano da eseguire.
