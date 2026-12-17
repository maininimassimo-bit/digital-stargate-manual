# BKL-046 — Pilota stocastico locale per le decisioni IA

Su DSG-Shared, Qwen2.5-1.5B-Instruct Q4_K_M è stato eseguito su CPU con llama.cpp b12870, in modalità offline. Il processo locale ascoltava solo su 127.0.0.1 e si è chiuso al termine. Sei casi già noti o sintetici, con soglie e risposte attese fissate prima del run, sono stati eseguiti con sei seed ciascuno, temperatura 0,7 e top-p 0,9. Per ogni caso la richiesta resta identica a parte il seed. La confidenza è il numero dichiarato dal modello nella risposta.

| Esito del pilota | Conteggio |
| --- | ---: |
| Risposte ottenute | 36/36 |
| Risposte nel formato esatto richiesto | 10/36 |
| Risposte corrette nel formato esatto | 3/36 |
| Risposte nel formato esatto con decisione errata | 7/36 |
| Risposte con formato difforme | 26/36 |

Su un caso reale ridotto a condizioni numeriche, la scelta cambia da REJECT con confidenza 90 ad ACCEPT con confidenza 95. L'accettazione è errata secondo la regola del pilota. Nei due casi con evidenza mancante, tutte le sei risposte formalmente valide decidono REJECT invece di ABSTAIN. Le risposte difformi comprendono percentuali decimali e separatori differenti. Il riscontro le conserva senza convertirle in decisioni valide.

Questi risultati riguardano il modello, il formato e i casi fissati. La confidenza dichiarata alta convive con decisioni errate e con instabilità su uno stesso ingresso. Il pilota riusa casi noti, apporta zero unità confermative indipendenti e non stima il rischio di produzione. Non sono stati usati provider a pagamento, cambiati pesi o eseguite azioni PixInsight.

Il protocollo fissa revisione, dimensioni e SHA-256 di runtime e pesi, conservati separatamente sullo storage H. Il programma esegui.py riceve la directory del fascicolo con il runtime estratto e una nuova directory di output. La cartella esecuzione-1 nel fascicolo contiene tutte le risposte, il seed verificato e lo stato di parsing. [Modello Qwen](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) · [Runtime llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b12870)

Rapporto SHA-256 `260941e676aafd3c27c189e59f59359980f050889bf435a4a9dcb5c687185f15`. Il fascicolo `BKL046-IA-pilota-stocastico-locale-v1.zip` è stato verificato su H fisico. SHA-256 `d5e71400057e7cd118e4090c5553da5ed4be9055f7610741f78f351c8db6d839`.
