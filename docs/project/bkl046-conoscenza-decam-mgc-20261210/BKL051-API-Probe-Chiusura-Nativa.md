# BKL‑051 · Chiusura della prova nativa API‑probe

Su DSG‑Shared, la prova API con PixInsight 1.9.6 build 1719 ha restituito `PROBE_PASSED`. Il programma ha verificato la risposta nota SHA‑256, i callback di hashing e il rifiuto di una vista contraffatta prima dell’hash.

Le ricevute ARB e RQ sono state verificate contro l’impronta del descrittore operativo. La rilettura ha collegato la chiusura ordinaria della finestra, l’uscita del processo PixInsight originale con codice 0 e l’uscita del processo padre con codice 0. La ricevuta del coordinatore R4 registra il rilascio l’11 dicembre 2026 alle 16:21:44 UTC, con zero processi attivi nel job.

La contabilità dell’operazione è stata prodotta prima del rilascio comune. Il dossier di riconciliazione conserva quel documento e il successivo record canonico. L’archivio finale è stato riletto su H: e K: con SHA‑256 `62bc6cf0cac83d742f1c840c51f7435e1b5dd505a800b56d72a86ee1322f6a07`.

La prova riguarda la compatibilità API su dati sintetici. Restano da verificare F06 su dati astronomici reali, il primo FITS autenticato di Eagle, le due sessioni con dark abbinati e l’accettazione scientifica di guadagno, rumore di lettura e ripetibilità. Nessuna chiusura scientifica è attribuita a questo esito.

[Riscontro sintetico e impronte delle evidenze](BKL051-API-Probe-Chiusura-Nativa-riscontro.json).
