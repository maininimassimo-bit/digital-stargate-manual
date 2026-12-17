# BKL-046 · Preparazione degli ingressi CFA Drizzle

Lo staging verifica le impronte e l'inventario dei pacchetti [base](../cfa-ingressi-copertura-20261203/) e [maschere](../cfa-maschere-copertura-20261203/). In una directory nuova materializza 128 FITS e 200 sidecar XDRZ, risolve i riferimenti in percorsi assoluti e rilegge gli ingressi collegati. Il manifest enumera le 20 serie da 16 esposizioni e fissa l'impronta del [comparatore](../cfa-comparatore-copertura-20261203/).

Il collaudo ha completato lo staging in una directory temporanea e ha respinto uno ZIP alterato, una destinazione già esistente e un padre assente. I digest delle immagini CFA possono coincidere tra più esposizioni dello stesso schema perché la scena è costante per costruzione. Le identità dei file e i sidecar restano distinti. Un eventuale vincolo del launcher sull'unicità dei contenuti richiede un controllo dedicato prima della prova.

Il comando accetta i percorsi dello ZIP base, dello ZIP maschere e di un rapporto nuovo. Senza ulteriori argomenti esegue il collaudo offline. Con --stage crea lo staging nella destinazione nuova indicata e riporta l'impronta del manifest risultante. Non contiene un launcher, nessuna ammissione è stata richiesta.
