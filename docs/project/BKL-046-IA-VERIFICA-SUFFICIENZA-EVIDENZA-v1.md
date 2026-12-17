# BKL-046 — Verifica separata della sufficienza delle evidenze IA

Il collaudo rilegge le 36 risposte del modello locale con grammatica. Il verificatore ricostruisce i conteggi dai rapporti UVIS e SHASSA fissati per SHA-256. I due casi senza misura sono fixture dichiarate. Confronta i rapporti fra interi usando le soglie del pilota, senza arrotondare le percentuali. La proposta del modello e la sua confidenza restano nel rapporto.

Una misura disponibile sotto soglia produce REJECT. Se nessuna misura disponibile fallisce e ne manca una necessaria, l'esito è ABSTAIN. ACCEPT richiede tutte le misure e tutte le soglie soddisfatte. In caso di soglia esattamente raggiunta, il controllo considera la verifica superata per quella misura.

| Esito consultivo dalle misure | Conteggio |
| --- | ---: |
| ACCEPT | 6 |
| REJECT | 18 |
| ABSTAIN | 12 |
| Proposte del modello discordanti | 22 |
| Azioni autorizzate | 0 |

Il controllo conserva le 12 astensioni dovute a evidenza mancante, a fronte di 12 proposte REJECT del modello. Respinge impronta difforme, richiesta estranea, risposta di un altro seed o prompt, conteggi impossibili e requisiti duplicati. Una proposta malformata rimane priva di interpretazione. Due ricalcoli producono rapporti identici.

Il calcolo è consultivo e vale per questa regola quantitativa fissata nel pilota. Il chiamante deve ottenere le impronte delle evidenze da una fonte fidata. Il collaudo rilegge archivi fissati per impronta. L'integrazione con la transazione del workflow, l'autorità dei riferimenti operativi e la valutazione su unità indipendenti restano da verificare. Zero nuove chiamate al modello, zero azioni PixInsight e zero chiusure scientifiche. [Pilota con grammatica](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/70d6e1dd72483a3adcc19bfcf2971ad64f2adfce)

Per replicare, chiamare collauda.py con Python -I -S -B passando la cartella del fascicolo, la radice degli archivi su H e un percorso nuovo per il rapporto.

Rapporto SHA-256 `57c6a5829066bca356a56ad6222aa6446a9f150e7264aa009a5691043fb3d41c`. Fascicolo `BKL046-IA-verifica-sufficienza-evidenza-v1.zip` verificato su H fisico. SHA-256 `bbe6a5c89b1d8a76d6703c367d59f8574bb5a1aa838a5e06b2af02ed4f82626e`.
