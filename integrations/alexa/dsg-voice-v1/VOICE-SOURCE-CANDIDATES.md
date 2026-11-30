# Proiezioni candidate per la consultazione vocale

La review ha verificato i seguenti artefatti su `main`. Per collegarli a DSG Voice serve una proiezione con campi ammessi, contratto di aggiornamento e approvazione per il consumer Alexa. AP-008 e BKL-042 F7 delimitano le autorizzazioni dei consumer esistenti. AP-005 governa l’accesso. ADR-013 riserva readiness e sicurezza ai relativi componenti.

| Intent | Artefatto verificato e limite | Contratto vocale candidato |
|---|---|---|
| Riepilogo | `docs/data/realtime/observatory-status.json`, schema 1.1. Lo snapshot è scaduto e riporta `UNKNOWN`. | Etichette descrittive approvate, ora di osservazione e scadenza assegnata dal producer. Alla scadenza dire «dato non aggiornato». Per fonte assente o non valida dire «fonte non disponibile». Escludere segnali di sicurezza, motivazioni operative, rete e dispositivi. |
| Ultima sessione | `docs/data/realtime/latest-observation.json`, schema 1.2. Lo snapshot del portale comprende informazioni fuori dal perimetro vocale. Il catalogo storico `docs/data/bkl042-session-catalog.json` contiene una data osservativa esplicita ma manca di un orario di pubblicazione. | Data osservativa esplicita, eventuale nome dell’oggetto già pubblicato, etichetta della fonte e ora di generazione. Il producer deve definire la scadenza della proiezione. L’età della sessione è distinta dall’età della proiezione. Escludere coordinate, apparati e metriche. |
| Avvisi recenti | `docs/data/realtime/allsky-maintenance.json`, schema 1. La notice dispone di una finestra di visibilità e testo libero. Il suo perimetro è la manutenzione AllSky. | Feed dedicato con finestra coperta, ora di generazione, scadenza e lista di codici approvati con orario dell’evento. Una lista vuota può essere annunciata solo se fresca e completa nell’intervallo richiesto. Una notice assente, disabilitata o scaduta da sola non prova l’assenza di avvisi. |

Per la review occorre identificare il producer responsabile di ciascun feed, approvare i campi e la freschezza, e validare almeno un esempio corrente e uno scaduto o incompleto. Il backend Development risponde con indisponibilità per questi tre intent.
