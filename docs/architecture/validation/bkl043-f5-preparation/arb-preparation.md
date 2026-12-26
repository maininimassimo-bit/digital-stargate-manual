# ARB — BKL-043 F5 preparazione documentale

Data 2026-12-17. Review AI-assistita dell'assistente, perimetro documentale; non attesta review indipendente umana. Candidato tecnico `a301cb37b05c6c60861fae3c8b8b45c1cf01c5fa`; baseline `041d76258229246e9335812bfd45d0dbebc90a30`.

## Esame

Confrontati i cinque file del candidato con F2 System Detection Architecture, F3 envelope e pilot readiness, F4 status e reporter activation, chiusure BKL-030, BKL-036 F5 e RC2, piano funzionale F5, mandato AEM. La differenza Git introduce soltanto documenti e fixture. Il design mantiene sorgente locale, witness indipendente, proiezione minimizzata e consumer read-only. La selezione di accesso, trasporto, pubblicazione, policy, budget e frequenza resta al gate successivo. Il pannello EAGLE Health conserva la propria policy. Gli indicatori condizionali preservano copertura e denominatore; assenza di ricevuta e gap non generano diagnosi di guasto.

| Finding | Severità documentale | Disposizione |
|---|---|---|
| ARB-P1: modello iniziale ambiguo su scadenza derivata nel browser | Major | Risolto nel candidato: fresh_until_utc, policy versionata, fallback storico e UNKNOWN con policy non qualificata |
| ARB-P2: finestra di copertura non rappresentata esplicitamente | Minor | Risolto nel candidato con observation_window_start_utc e observation_window_end_utc |
| ARB-P3: scelta accesso/proiettore e soglie | Residuo di progettazione | Prevista decisione esplicita a valle di F4; nessuna scelta infrastrutturale anticipata |
| ARB-P4: fixture non corrispondenti a payload runtime definitivo | Residuo di implementazione | Dataset descrittivi con oracoli, da tradurre nello schema approvato e nell'harness F5.5 |

Esito documentale: idoneo come base di preparazione da riesaminare e approvare prima dell'implementazione. Nessuna approvazione della pubblicazione, del contratto definitivo, del deployment o della milestone. Le review sulla futura implementazione sono separate. Non utilizzata W-DSG-AEM-RULESET-001.
