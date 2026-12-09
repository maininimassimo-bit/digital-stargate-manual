# BKL-046 — Riferimento eseguibile per i confronti con le soglie

Il comparatore verifica i tre dati strutturati previsti dal protocollo congelato. Un valore sotto soglia determina REJECT anche in presenza di un dato mancante. In assenza di valori sotto soglia, un dato mancante determina ABSTAIN. La soglia è inclusiva.

Il riscontro copre i 18 casi congelati e tutte le loro permutazioni, le 64 combinazioni di stato dei tre dati in tutti e sei gli ordini e dieci ingressi non validi. Sono verificati anche i motivi restituiti. Le due letture del risultato coincidono. I risultati dell'inferenza rimangono nel rispettivo dossier e mantengono aperta la verifica di affidabilità IA. Il comparatore opera su dati strutturati interi e non convalida la provenienza delle misure, i prodotti scientifici o PixInsight.

Per riprodurre la verifica, passare al comparatore la directory con i file piano.json e oracolo.json del [protocollo congelato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e4327bdfdcf755c87b5b97b8a20038f288cc9996).