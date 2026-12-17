# BKL‑046 | Rendiconto v376

Questo incremento verifica 64 file pubblicati in 11 commit e li riconcilia con gli 11 pacchetti presenti su H: e K:. Il file di conoscenza e il rendiconto v375 sono riletti e verificati come fonti della nuova versione.

- **Cigno**. Il FITS centrale originale del 15 luglio consente di completare il confronto sulle quattro visite congelate. Tutti i 252 fit delle 21 coppie sono riusciti. A larghezza 0,90, la correzione trasferita migliora 20 coppie in tutte e quattro le visite rispetto allo zero comune della stessa larghezza. Il controllo della ricostruzione DAOPHOT aveva già mostrato un peggioramento del fit dei pixel e del contrasto. Il confronto congelato usa tutti e quattro i FITS originali. [Quattro visite del Cigno](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/45ddb42cbd7c3d5b838afc3f85ca8c71685100a9)
- **Orione**. L'estensione ai bordi e agli angoli porta a 15 le coppie complete. Nella fascia 2–3″ rimane una sola coppia, contro le tre richieste. A larghezza 0,90, la correzione trasferita migliora 4 visite su 4 nel Cigno e 1 su 4 in Orione rispetto alla larghezza nominale. Il campione di Orione resta insufficiente per qualificare il trasferimento tra campi. [Confronto fra campi](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/4b439d6e74ed96eb0dc07a5c159536dd80ed51e6)
- **Launcher su DSG-Shared**. Le revisioni ARB e RQ coprono i figli ordinari, la custodia del runtime e il preflight della stazione separata con sessione disconnessa. Il broker elevato e il launcher in produzione restano da collaudare. [Preflight v2](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/2752efdc76eab26b3826b895807c3f590b4b2d73)

Il rendiconto traccia 4.920 requisiti e 14.521 criteri. Restano aperti 25 assi nelle sette famiglie e 19 criteri finali del responsabile. L'incremento non registra nuove chiusure scientifiche o esecuzioni native. La conoscenza finale e il trasferimento GitHub completo restano da verificare.

Per riprodurre, usare `fonti-github.py` con una nuova radice e i percorsi dei due archivi, poi `consolida.py` con tale radice e una nuova directory di uscita.
