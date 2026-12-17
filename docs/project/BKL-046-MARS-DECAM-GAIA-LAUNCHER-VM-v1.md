# BKL-046 · Integrazione Gaia per MARS DECam su DSG-Shared

Questo aggiornamento accompagna il [rendiconto MARS DECam](BKL-046-RICONCILIAZIONE-MARS-DECAM-v1.md) e riguarda la preparazione della prova diagnostica `BKL046_MARS_DECAM_REFERENCE_DIAGNOSTIC_001`.

## Evidenze verificate

- Il manifesto dei materiali lega MARS DR2, quattro file Gaia DR3/SP e l'immagine installata di PixInsight. Il preflight ha trattenuto in sola lettura i cataloghi e le preferenze dedicate durante le verifiche di custodia.
- Due acquisizioni storiche dello stesso eseguibile installato confermano il titolo `PixInsight` e l'identificativo di accessibilità `pi::PixInsightApplication.MWContainer`. Le rispettive ricevute associano acquisizione e chiusura ordinaria allo stesso HWND, PID e tempo di creazione. Entrambi i processi originali sono usciti con codice zero. La classe Win32 e il comportamento nello slot 221 restano da qualificare.
- La catena integrata Node, Python e R4 ha usato processi Windows reali, un registro isolato, autorizzazioni di prova e un esito Gaia sintetico. Il caso valido ha rilasciato la prenotazione di prova dopo l'uscita del padre. Con la schermata alterata il padre è uscito con codice 37 e la prenotazione è rimasta trattenuta.
- Il launcher candidato lega al soggetto di revisione il deployment e gli otto moduli Node, il padre Python e l'osservatore Windows. I controlli di ingresso hanno respinto il file di deployment alterato, la classe mancante e le firme assenti prima di avviare il custode.

| Archivio sullo storage H | SHA-256 |
| --- | --- |
| `BKL046-MARS-DECam-Gaia-catena-R4-v1.zip` | `a3cc04036b7b4b8958309cecd0ed70b56861ecda9df57d5de6cab5680918b29f` |
| `BKL046-MARS-DECam-Gaia-profilo-storico-v1.zip` | `22f270e7215bbcf960dd0def9af00deaca034b70ce7542fda486c6f1a3cd196a` |
| `BKL046-MARS-DECam-Gaia-launcher-v1.zip` | `0ce5646f44f233b9fdab8a1a173c7853ac0649c167daa7683ccc1f1b977c950d` |

## Criteri aperti

La candidata richiede il profilo grafico verificato, le revisioni ARB e RQ riferite al pacchetto completo e l'ammissione del coordinatore prima di avviare PixInsight. La prova ammessa dovrà registrare la rilettura di Gaia nello slot dedicato, la custodia dei file, la cattura della finestra, l'uscita del processo originale e il rilascio R4. Per la validazione scientifica restano il riferimento diffuso indipendente con bilancio d'incertezza, la risposta nativa a bordi e lacune e la qualificazione della PSF spaziale e cromatica. Le chiusure scientifiche restano a zero.

Il publisher storico v571 ha una ricevuta terminale locale con codice zero e il file di conoscenza v1.146 è stato riletto integralmente dalla capsula locale. La consegna integrale su GitHub resta da verificare mediante il recupero dei byte da un riferimento remoto. Questa nota documenta le evidenze e le relative impronte.
