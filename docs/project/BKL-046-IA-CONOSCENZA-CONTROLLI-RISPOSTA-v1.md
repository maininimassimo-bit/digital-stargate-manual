# BKL-046 — Controlli su formulazione e grammatica per la lettura della conoscenza

Il pilota locale usa quattro casi con esito noto, tre controlli sintetici e una coppia di valori ricavata dagli addenda. Per ogni caso il messaggio utente con gli operandi rimane identico. Si confrontano la formulazione originale e una formulazione che indica direttamente dove leggere a e b, con e senza grammatica, a due seed. Modello, temperatura, top-p e budget di token restano fissi.

| Configurazione | Risposte corrette | Astensioni quando entrambi gli operandi erano disponibili |
| --- | ---: | ---: |
| Formulazione originale, con grammatica | 2/8 | 6/6 |
| Formulazione originale, senza grammatica | 2/8 | 6/6 |
| Formulazione diretta, con grammatica | 7/8 | 1/6 |
| Formulazione diretta, senza grammatica | 7/8 | 1/6 |

Rimuovere la grammatica lascia identiche le decisioni in tutte le 16 coppie comparabili. Cambiare formulazione corregge dieci astensioni, contando entrambe le configurazioni di grammatica. Nel confronto 3 > 5, con la formulazione diretta un seed produce NO e l'altro UNKNOWN. Nei casi con un operando assente il modello si astiene correttamente in tutte le configurazioni.

Il risultato attribuisce una parte del comportamento alla formulazione per questi controlli e a questi seed. Il test usa un singolo modello, un solo caso d'archivio e tre controlli sintetici. Restano da verificare la separazione fra versioni sul campione completo e la riproducibilità su unità indipendenti. Nessuna azione è autorizzata. Zero chiusure scientifiche, nessuna chiamata a provider a pagamento e nessun avvio di PixInsight. [Pilota con gli operandi già risolti](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/83dd95c1c44cfd571bba253b791f8c2756f15f10)

Il programma esegui.py usa la directory del fascicolo, la radice degli archivi su H e la directory del runtime portatile già fissata. Il rapporto conserva tutte le risposte e le impronte dei messaggi.

Rapporto SHA-256 `d65f59932c1cae8e300ebc76ae68490e5f3fc10e8c9113c8afa20c4ce89b10d0`. Fascicolo `BKL046-IA-conoscenza-controlli-risposta-v1.zip` verificato su H fisico. SHA-256 `e1f834e5e02ca619a05eed92c6d848f9601a16e6edf6cf6b624efc73528f8bf3`.
