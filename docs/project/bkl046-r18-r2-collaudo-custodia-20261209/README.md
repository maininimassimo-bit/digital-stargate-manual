# BKL-046 R18 R2 · Collaudo della ricevuta con processi testimone

In una directory locale isolata, la replica dell'osservatore conserva la logica di avvio, uscita e verifica sullo stesso file aperto in lettura. Usa un eseguibile Python fissato che produce un rapporto sintetico, un preflight artificiale, un registro isolato e un marker di prova. Usa il verificatore reale del contenuto.

Sono stati riprodotti quattro esiti: rapporto valido e uscita 0, rapporto valido e uscita 32, uscita 0 senza rapporto e rapporto con prova negativa alterata. Solo il primo soddisfa i controlli della ricevuta. La replica respinge un secondo tentativo prima della creazione del processo. La verifica ha generato lo stesso riepilogo in due esecuzioni. Il ramo del consenso e il broker reali restano da collaudare. Nessuna ricevuta sintetica di esecuzione è pubblicata. [Osservatore R18](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/06746f1ac9d87c7eca4559915b10709be66b3e13)
