# F5.2 — proposta di contratto della proiezione

Stato: proposta per review e approvazione. I nomi e i valori seguenti descrivono un modello candidato, senza selezionare un endpoint, provider o configurazione operativa.

## Modello pubblico minimo

| Campo | Tipo | Semantica |
|---|---|---|
| schema_version | const 1.0 | Versione separata dall'envelope F3 |
| generated_at_utc | UTC ISO 8601/null | Momento di derivazione; null se non disponibile |
| policy_version | string/null | Riferimento alla policy F5 approvata; null durante preparazione |
| source | alias allowlisted | Sorgente logica, mai host identity o seriale |
| clock_quality | SYNCHRONIZED / UNSYNCHRONIZED / UNKNOWN | Qualità del clock della rispettiva osservazione |
| observed_at_utc | UTC/null | Tempo originale della fonte |
| received_at_utc | UTC/null | Tempo assegnato dal ricevitore |
| freshness | CURRENT / STALE / UNKNOWN | Dipende da policy e clock del rispettivo dato |
| fresh_until_utc | UTC/null | Scadenza derivata dalla policy approvata; null senza policy o clock qualificato |
| collection_state | CURRENT / STALE / UNKNOWN | Disponibilità dell'evidenza, distinta dall'esito task |
| task_outcome | SUCCESS / FAILURE / CANCELLED / SKIPPED / OTHER / UNKNOWN | Ultima conclusione osservata con binding alla fonte |
| observation_window_start_utc, observation_window_end_utc | UTC/null | Finestra esplicita, estremi null se non qualificabili |
| coverage | COVERED / UNKNOWN_GAP / EXCLUDED | Copertura qualificata nel dominio e intervallo dichiarati |
| gap_from_utc, gap_to_utc | UTC/null | Limiti dell'intervallo osservabile; null indica limite sconosciuto |
| gap_basis | CONTROLLED_GAP_WITH_SAMPLED_SUPPORT / UNKNOWN / QUALIFIED_INTERVAL | Metodo di qualificazione; QUALIFIED_INTERVAL richiede evidenza futura |
| reason | enum allowlisted | NO_EVIDENCE, STALE, CLOCK_UNCERTAIN, CONFLICT, LATE_DELIVERY, PARTIAL_COVERAGE, VALID |
| command_authority, execution_authority, safety_authority | const NONE | Boundary invarianti |

Separare le collezioni `tasks`, `heartbeats`, `gaps`; ciascuna riga espone solo i campi pertinenti. Nessuna riga di heartbeat ha task_outcome. Un task non emette stato host. Lo stato EAGLE osservato rimane disponibile dal consumer BKL-036 F5 e mantiene policy e freshness proprie. La produzione del documento deve rifiutare i campi estranei alla allowlist; nessuna stringa libera raccolta da log, identificatori cloud, path, digest, credenziali, boot/process/event ID, ricevuta completa o dati scientifici sono pubblicabili per questa proposta. La correlazione privata resta nella fonte qualificata.

## Regole deterministiche candidate

1. Validare struttura, fonte ammessa, identità privata, clock e associazione all'evidenza prima di qualunque aggregazione. Eventi non riconosciuti vengono esclusi o marcati ignoti; conservare la diagnosi privata.
2. Identità privata stabile per fonte/epoch e record; identità e contenuto identici sono idempotenti. Stessa identità con contenuto differente produce conflitto, non sovrascrittura. Cambio boot/epoch separato; nessun confronto monotono di sequence tra epoch.
3. Ordinare esiti task con identità e tempo evento qualificato. Un evento tardivo non sostituisce un esito successivo; può concorrere allo storico nel suo intervallo. Con ordine non determinabile mostrare UNKNOWN per l'aspetto coinvolto.
4. Ricezione tardiva recente non rinnova osservazione vecchia. La generazione di una proiezione non rinnova nessuno dei due timestamp. Clock assente, futuro, non sincronizzato o conflitto cronologico produce UNKNOWN nel relativo dominio. Non correggere timestamp senza evidenza.
5. Policy di freshness per fonte: modalità PERIODIC o EVENT_DRIVEN, soglia e tolleranza clock esplicite e versionate. La modalità event-driven rappresenta l'ultimo esito con età; assenza eventi non è guasto. Il draft F4 del 26/09 proponeva heartbeat di 60 s e gap candidato circa 120 s: verificarne i valori effettivamente qualificati dopo F4 prima di adottarli. Nessun default operativo implicito; policy assente => UNKNOWN.
6. Gap: intervallo tra osservazioni qualificate, con estremi espliciti e qualità; non inferire continuità tra due soli campioni, causa, power-off o durata del guasto. Riconciliare eventi tardivi senza cancellare la precedente osservazione storica; registrare revisione e provenienza privata.
7. Fallback: l'artifact archiviato, se autorizzato, conserva tempi originali; a ogni visualizzazione ricalcolare freshness sulla policy approvata. Se sorgente/proiezione irraggiungibile mostrare UNKNOWN e ultimo snapshot come storico. La policy pubblicabile deve consentire al consumer di calcolare la scadenza tramite fresh_until_utc UTC/null per fonte e una versione verificabile. Valore null, scadenza incoerente o policy non riconosciuta => UNKNOWN. La freshness dichiarata dal proiettore non può prevalere su una scadenza raggiunta, né su un clock non qualificato. Il limite inclusivo della fixture T02 riguarda esclusivamente la policy di test. Dati non validi non generano valori correnti.

## KPI condizionali

Availability = durata qualificata disponibile / durata qualificata eleggibile, esplicitando finestra, esclusioni, unknown gap e quota di copertura; la metrica non è disponibilità globale se il denominatore esclude intervalli ignoti. MTBF richiede tempo qualificato di funzionamento e numero di guasti confermati; MTTR richiede popolazione di incidenti chiusi, durate e classificazione confermate. SLI/SLO richiedono indicatori, finestre, obiettivi e failure budget approvati. Nessun indicatore con denominatore zero o popolazione incompleta viene rappresentato come zero. La proposta iniziale espone indisponibilità e ragione prima della qualificazione di tali condizioni.

## Accesso, volume e costi

Proposta logica: identity di lettura separata per ricevute qualificate, proiettore minimizzante, accesso pubblico al solo snapshot approvato, browser senza credential. Valutare snapshot statico governato rispetto a endpoint read-only specifico dopo F4; il relay corrente è latest-value, non archivio delle ricevute. Non selezionare implicitamente provider, IAM, frequenza, retention o budget. Stimare letture e scritture come numero sorgenti × aggiornamenti/giorno × giorni, più byte, bandwidth, retention, versioning, soft-delete, job e cache. Verificare costi sul preventivo della configurazione approvata, con limiti e rollback. Frequenza e soglie restano decisioni da qualificare con evidenza F4 e Owner prima dell'attivazione.
