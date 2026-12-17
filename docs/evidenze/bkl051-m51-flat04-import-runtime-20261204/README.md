# BKL-051 FLAT04 — Import dichiarati dagli eseguibili storici

La verifica ha riletto integralmente dai rispettivi archivi gli eseguibili PixInsight build 1706 e Python 3.12.14, confrontandoli con le impronte del piano. Le tabelle PE dichiarano 42 import all'avvio per PixInsight e 8 per Python. In entrambi i casi la tabella degli import ritardati è vuota. Due esecuzioni del lettore hanno prodotto lo stesso riscontro e quattro immagini PE alterate sono state respinte.

Fra gli import di PixInsight ci sono 14 nomi presenti nella cartella della build oggi installata nella VM e assenti nella cartella System32 verificata. Questo riscontro identifica i nomi da cercare nelle copie storiche, fra cui Qt, SpiderMonkey, ALGLIB e runtime Visual C++. Per Python, il binario richiede anche python312.dll. L'indice della capsula ABI non conserva le librerie del runtime.

Il controllo riguarda gli import diretti dichiarati. Le DLL con lo stesso nome nell'installazione attuale non forniscono una conferma delle impronte storiche. Restano da verificare le dipendenze transitive, i caricamenti dinamici e la configurazione delle librerie/versioni nel nuovo ambiente. Nessun binario storico è stato caricato o avviato.
