# BKL-046 · Effetto della correzione flat sui colori stellari di M51

I tre flat Canon EOS 6D a ISO 800 sono normalizzati per canale dopo la sottrazione del livello mediano delle pose brevi. La risposta su larga scala deriva dalle mediane di regioni di 64 × 64 campioni della stessa parità. Si interpola la mappa di risposta e si correggono i campioni prima della fotometria diretta. Si riproduce byte per byte il rapporto RAW precedente. Con risposta unitaria si recupera anche il colore originale di ciascuna stella.

Lo scarto globale tra pose è stimato sulle 29 stelle di calibrazione. La tabella usa le altre 29.

| Coppia | P90 senza flat (mag) | P90 con flat combinato (mag) | Intervallo appaiato P05–P95 della differenza (mag) |
| --- | ---: | ---: | ---: |
| 1–2 | 0,1563 | 0,1539 | −0,0037 a +0,0053 |
| 1–3 | 0,1065 | 0,1033 | −0,0063 a +0,0039 |
| 2–3 | 0,1673 | 0,1640 | −0,0082 a +0,0061 |

Il P90 diminuisce di circa 0,002–0,003 mag, con intervalli che comprendono zero. Il rapporto conserva anche le tre correzioni ottenute dai singoli flat. Il risultato riguarda la risposta a grande scala della serie M51. Restano aperti la risposta per pixel, la linearità e il contributo degli altri meccanismi al bilancio di errore. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output` e verifica i rapporti e i RAW mediante SHA-256.
