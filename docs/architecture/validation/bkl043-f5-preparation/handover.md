# Handover BKL-043 F5 — 17 dicembre 2026

Stato: preparazione documentale completata come proposta locale, milestone Planned, F4 OPEN. Checkout dedicato `codex/bkl043-f5-preparation`; baseline main 041d76258229246e9335812bfd45d0dbebc90a30; candidato tecnico a301cb37b05c6c60861fae3c8b8b45c1cf01c5fa. Nessuna PR, merge o attivazione; i verbali ARB/RQ riguardano il candidato tecnico. Il presente handover non costituisce acceptance owner.

| WP | Stato | Evidenza / residuo |
|---|---|---|
| F5.1 | Preparazione completa | assessment.md, 10 requisiti e dipendenze |
| F5.2 | Proposta completa | contract.md, resta approvazione di campi/policy/trasporto/costo |
| F5.3 | Proposta completa | ux.md, wireframe desktop/mobile e accessibilità |
| F5.4 | Preparazione completa | test-plan.md, fixtures.json, 15 scenari e oracoli |
| F5.5 | Bloccato da F4 | implementare schema approvato, proiettore, consumer e harness |
| F5.6 | Bloccato da F4 e F5.5 | OAT autorizzato, confronto fonte-vista e prove residue |
| F5.7 | Parziale | arb-preparation.md e rq-preparation.md; review finali da eseguire |
| F5.8 | Non iniziato | PR, CI, Owner acceptance, merge, Pages, handover finale |

Avanzamento stimato 50% per conteggio dei WP con preparazione completata (4/8), senza attribuire peso alla review parziale. Non è percentuale di codice, collaudo o acceptance. La parte implementativa è ancora da avviare. 15 scenari F5 predisposti, zero eseguiti su un futuro runtime F5. Dieci test F3 eseguiti e PASS; verifica traccia fixture e JSON PASS; MkDocs strict locale sul candidato PASS. Dossier e review conservati nel checkout dedicato. Le modifiche newline ai due file telemetria PowerShell sono preesistenti e non incluse.

## Ripresa

1. Rileggere main, roadmap canonica e stato F4. Verificare evidenza causale lifecycle per oggetto/generation alle soglie minime 29/12/2026 22:38:18 e 30/12/2026 10:28:49 Europe/Rome, avvenuta soft deletion, successiva rimozione definitiva dopo sette giorni effettivi e latenza. Acquisire riesame e accettazione complessiva Owner. Nessuna promozione da metadati o 404 isolato.
2. Riconciliare la branch con main senza sovrascrivere altri filoni; approvare esatto contratto pubblico, UX, accesso, policy, budget e frequenze. Confrontare con sorgenti F4 qualificate; riesaminare schema e fixture alla luce degli esiti.
3. Implementare F5.5 con schema, proiezione, consumer e test isolati riutilizzabili. Nessun avvio o modifica PixInsight, Safety Authority, apparati o runtime non autorizzato.
4. F5.6: OAT autorizzato dalla fonte qualificata alla vista, minimizzazione, accessibilità, sicurezza e regressioni; attestare prove effettive e residui.
5. F5.7/F5.8: ARB poi RQ sul candidato effettivo, CI allineata al publication head, approvazione Owner richiesta dal piano, merge e verifica post-merge/Pages. Conservare rollback e ricevute private. Solo successivamente chiudere F5 e passare a BKL-050 secondo roadmap.

## Decisione necessaria

La chiusura F4 è una dipendenza documentata e non può essere anticipata. La preparazione è utilizzabile in attesa; il gate successivo richiede evidenze lifecycle reali e acceptance. Nessuna azione cloud o dispositivo è necessaria per preservare il dossier.
