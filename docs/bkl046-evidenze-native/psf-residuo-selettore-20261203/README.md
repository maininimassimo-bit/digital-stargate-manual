# BKL-046 · Selezione del modello PSF tramite residuo del fit

Il controllo usa 677 stelle di GO14949 per scegliere il modello fisso tra cinque candidati e 736 stelle di NGC 6341 nelle tessere di verifica. Per ciascuna stella la regola adattiva sceglie il modello che minimizza il maggiore dei due chi quadrato per pixel. La scelta adattiva non legge il rapporto di flusso. Il rapporto 90 s / 5 s dopo la normalizzazione alla durata serve alla valutazione.

| Campo e sagoma | P90 assoluto log-rapporto, MoffatPoint fisso | P90 assoluto log-rapporto, regola adattiva | Migliora / peggiora / pari |
| --- | ---: | ---: | ---: |
| GO14949, campo di selezione | 0,07103 | 0,07076 | 183 / 84 / 410 |
| NGC 6341, sagoma trasferita | 0,07630 | 0,07630 | 11 / 15 / 710 |
| NGC 6341, sagoma locale | 0,05158 | 0,04725 | 268 / 88 / 380 |

Il miglioramento con sagoma locale è presente su entrambi i chip. La regola non corregge lo scarto della sagoma trasferita. La verifica riusa fit storici con 247 rifiuti nelle tessere di NGC 6341 e misura la ripetibilità tra esposizioni, senza stima di accuratezza assoluta o prova della generalizzazione su ulteriori campi. Le due esecuzioni hanno prodotto byte identici. Nessuna prova nativa nuova, nessuna chiusura scientifica.

Per riprodurre, passare a verifica.py la directory del fascicolo BKL046 PSF fase heldout con selezione.json, verifica-campo.json e riscontro.json, quindi una nuova destinazione JSON. Le tre impronte sono fissate nello script.
