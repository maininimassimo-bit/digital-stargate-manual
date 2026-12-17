# BKL-046 — Rilettura pulita della consegna pubblica

Una directory nuova è stata popolata con 26 oggetti GitHub dal commit v151. La verifica confronta percorso, dimensione, ID del blob e SHA-256. Verifica anche tre legami di discendenza dei commit che GitHub indica firmati e sei legami SHA-256 tra i file di conoscenza e i rendiconti, da v148 a v151. [Commit di partenza](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/7f6b425d895ffb81c8cc92bceaa62f0368aab05e)

- **v151** si riproduce byte per byte con i soli file di progetto riscaricati da GitHub e il runtime Python.
- **v150** si riproduce byte per byte aggiungendo i dati pubblici fissati nei manifest. Sono stati riscaricati quattro FLC, quattro trailer MAST e otto risposte di catalogo STScI. Tutti e 16 gli oggetti coincidono per dimensione e SHA-256. Il replay usa Astropy 7.2.0 e NumPy 2.3.5 già presenti nella VM. [Manifest v150](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/d68332b1ac46d7827fb518d63c9d651ca81c3ce5/docs/project/bkl046-residual-evidence-v150)

I comandi `ripristina.py <cartella-protocollo> <nuova-directory>` e `sorgenti.py <nuova-directory> <directory-librerie>` ripetono il recupero. Il primo usa GitHub CLI. Il secondo accetta i dati pubblici solo se coincidono con le impronte fissate e conserva il riscontro anche in caso di errore. Questo addendum copre il sottoinsieme pubblico elencato nel protocollo. La rilettura completa del corpus misto resta subordinata alla decisione sulla destinazione riservata e sul perimetro dei dati.
