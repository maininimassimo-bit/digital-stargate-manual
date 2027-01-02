# F5.4 — piano di test preparatorio

Tutti i casi sono specifiche per il futuro collaudo; fixture e risultati attesi sono sintetici. Riferimenti R01–R10 nell'assessment. Usare orologio fissato, policy sintetica e isolamento da accessi esterni. La soglia sintetica 120 s serve al test di confine, non costituisce policy F5 approvata.

| Test | Requisiti | Stimolo | Oracolo atteso |
|---|---|---|---|
| T01 | R01,R03 | Esito success, tempi osservazione/ricezione/generazione distinti | SUCCESS, timestamp esatti e provenance alias |
| T02 | R02 | Heartbeat con età 120 s e 121 s | CURRENT al limite incluso, STALE oltre limite; nessuno stato guasto |
| T03 | R02 | Nessun heartbeat, task event-driven senza evento | UNKNOWN heartbeat; UNKNOWN ultimo esito, nessuna conclusione di guasto |
| T04 | R02 | UNSYNCHRONIZED, UNKNOWN, timestamp futuro | UNKNOWN nel dominio interessato |
| T05 | R03 | Derivazione corrente di dato vecchio e ricezione recente tardiva | STALE osservazione; timestamp invariati |
| T06 | R04 | Due campioni con intervallo controllato | Gap esplicito, causa ignota, nessuna deduzione di continuità |
| T07 | R01,R05 | Replay identico e quattro esiti success/failure/skipped/cancelled | Una identità; esiti distinti; conclusione altra => OTHER |
| T08 | R05 | Consegna fuori ordine, conflitto stessa identità, cambio boot epoch | Ultimo evento qualificato non regredisce; identità conflittuale UNKNOWN; separazione epoch |
| T09 | R03 | Timestamp null/invertiti e clock incerto | UNKNOWN, nessuna durata negativa |
| T10 | R04,R09 | Gap, copertura parziale, zero denominatore | Metriche indisponibili, limiti espliciti |
| T11 | R06 | Campi extra, credenziale fittizia, fonte sconosciuta, JSON malformato | Proiezione respinta, nessuna divulgazione |
| T12 | R06,R07 | Authority diversa da NONE | Respinta; nessuna azione o elevazione |
| T13 | R07,R10 | Relay down, fallback scaduto, navigazione ripetuta | UNKNOWN/storico; EAGLE Health invariata; nessun timer duplicato o comando |
| T14 | R08 | Viewport 320/768/1280, zoom, temi, tastiera e assistive technology | Etichette, contrasto, focus, reflow e aggiornamento accessibili |
| T15 | R09 | Dataset qualificato di controllo e dataset senza popolazione incidenti | Formula verificabile solo nel perimetro approvato; indicatori indisponibili altrimenti |

## Livelli di prova e ripetizione

Unit test: validazione, normalizzazione, ordine, freshness, deduplica, gap e metriche. Contratto: fixture positive/negative, strict allowlist, schema e timestamp. Integrazione isolata: sorgente finta → proiettore → snapshot → browser mock, fault injection e fallback. UI: test reali su viewport e browser, navigazione, accessibilità. CI dopo variazioni pertinenti. OAT reale solo dopo accettazione F4 e autorizzazione, con sorgente e identità qualificate: campioni reali, riscontro di origine e minimizzazione, freshness, stato, gap supportato, esito e consegna tardiva autorizzati; se non osservabili, mantenere test sintetici distinti e dichiarare residuo. Nessuna iniezione di guasti fisici non autorizzata.

| Modifica | Ripetizione minima |
|---|---|
| Collector o fonte | Contratto, unità, integrazione e prova fonte autorizzata |
| Trasporto/receiver | Idempotenza, errori, ordine, ACK e OAT trasporto |
| Proiezione/policy | Contratto, unità completa, minimizzazione, OAT read-back |
| Consumer/theme | UI, regressione Status/EAGLE, Pages reale |

Per ogni prova registrare ID, baseline, fixture hash, comando, orologio, atteso, osservato, risultato, tipo di prova e limite. Conservare output privato; pubblicare solo ricevuta minimizzata approvata. Fallimenti restano registrati; ripetizione con nuova identità di prova. F5.6 richiede confronto puntuale con fonte qualificata e vista pubblicata, non inferenza dal verde CI. Criterio di completamento: tutti i requisiti tracciati, test applicabili PASS, review e accettazione Owner nei propri gate.
