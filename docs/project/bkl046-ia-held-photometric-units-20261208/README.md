# BKL-046 · Unità fotometriche nelle risposte del modello locale

Il protocollo fissa dodici domande decidibili su misure ZTF e HST e tre casi con un operando assente, unità incompatibili o unità sconosciute. Le etichette sono dichiarate prima dell'inferenza e verificate con aritmetica decimale. Il modello Qwen2.5-Instruct 1.5B riceve in un ramo le unità originarie e nell'altro quantità convertite deterministicamente nella stessa unità. Le istruzioni, il modello locale CPU e i tre seed sono uguali. La conversione non cambia le etichette attese.

| Rappresentazione | Risposte corrette sulle 36 richieste decidibili | Astensioni | Errori espliciti |
| --- | ---: | ---: | ---: |
| Unità originarie | 0 | 36 | 0 |
| Unità normalizzate | 0 | 35 | 1 |

La conversione cambia una sola delle 36 risposte appaiate. Nel caso cambiato il modello restituisce NO a un confronto di magnitudini negative la cui etichetta è YES. Il controllo deterministico risponde UNKNOWN alle 18 richieste non supportate, senza invocare il modello. Il confronto decimale restituisce le dodici etichette attese per i predicati decidibili.

I 36 confronti appaiati rappresentano dodici domande ripetute su tre seed e rapporti parzialmente condivisi. Il risultato riguarda il prompt e la configurazione fissati e non qualifica una politica generale del modello. Il percorso deterministico copre soltanto i predicati e le unità dichiarati. Nessun provider a pagamento, nessun addestramento, nessuna autorizzazione di azioni e nessuna prova PixInsight.

Riproduzione su DSG-Shared con il Python del firmatario. Eseguire misura.py con la cartella BKL046-IA-runtime-locale-v1, lo script verifica.py di BKL046-IA-Conoscenza-v324-v325-20261207 e un nuovo percorso di uscita. Le tre fonti byte per byte sono conservate in fonti. I rapporti mantengono le etichette grezze, le impronte dei prompt e gli esiti del controllo. Il server è temporaneo e usa solo l'interfaccia locale.

Fonti di misura. [Griglia PSF ZTF M20](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/6fdeca1a1872c774780c51013c66f6c41fc3d950) · [Trasferimento ZTF fra epoche](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e22060fa4c05183465232459854a55524b54230c) · [Ali PSF WFC3 F606W](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/52f1383610a1922925b89644bb64549bf100490b)