---
search:
  boost: 0.1
---

# EAGLE3 · Analisi delle cause del 22 dicembre 2026

**INC-20261222-EAGLE3 · Manciano · Riesame del 23 dicembre · Aperto**

## Sintesi per la decisione

Windows si è arrestato cinque volte durante il primo minuto e dieci secondi di funzionamento. Il principale sospetto è il driver che porta su EAGLE la connessione USB della stazione meteo. Tre arresti coincidono, entro pochi secondi, con la perdita di accesso remoto. Il quinto dump, scritto il giorno successivo, conferma il crash delle 18:33. Il recupero di RDP il giorno successivo dimostra che il PC è tornato accessibile, senza dimostrare la stabilità agli avvii successivi.

**Decisione consigliata.** Mantenere il monitoraggio meteo attuale e sospendere le sequenze non presidiate. Preparare una prova locale reversibile con AAG CloudWatcher collegato direttamente a EAGLE. Disabilitare ora il driver toglierebbe la porta usata per acquisire i dati meteo.

## Cronologia correlata

Orari CET. Il tempo di attività parte dall'avvio di Windows. Le finestre di rete iniziano più tardi, quando il router assegna l'indirizzo.

| Ora del 22 dicembre | Evidenza | Interpretazione |
|---|---|---|
| 17:25:01 | Dump dopo 66,996 s | Prima occorrenza documentata |
| 17:30:31 | Dump dopo 67,800 s | Lo spegnimento manuale della Tapo è successivo |
| 17:56:56,9 → 17:57:00,937 | Ultima risposta TCP e dump dopo 69,917 s di attività | Scarto di circa 4 s. Il ping cessa alle 17:56:57 |
| 18:27:16 → 18:27:21,127 | Ultima risposta TCP e dump dopo 69,105 s | Scarto di circa 5 s. Switch e peer VPN ancora raggiungibili |
| 18:32:56 → 18:33:45 | Nuovo DHCP senza comando dell'operatore, desktop visibile, poi perdita TCP | Nuovo avvio stimato alle 18:32:42. Crash alle 18:33:50,075 dopo 68,056 s, circa 5 s dopo l'ultima risposta TCP |
| 18:40:14 | Presa a 1 W, uscita attiva | Assorbimento ridotto circa 6 min 29 s dopo la perdita TCP. Meccanismo di spegnimento da chiarire |

## Perché il percorso USB è il primo sospetto

I cinque minidump analizzati con Microsoft KD mostrano lo stesso arresto Windows `0xA IRQL_NOT_LESS_OR_EQUAL`. Il kernel rileva una lettura non valida durante un'allocazione di memoria. In tutti gli stack compare `NUServer64+0x211e4` e Microsoft KD assegna la stessa firma `AV_NUServer64!unknown_function`. La dispersione dei tempi di attività è inferiore a tre secondi. È plausibile un'operazione ricorrente all'avvio, ma manca una traccia che la identifichi.

Il 23 dicembre la porta 4 del server USB e la COM1 di Windows riportavano lo stesso seriale Prolific. CloudWatcher acquisiva misure proprio su COM1. Questo identifica la funzione esposta al guasto. Restano da distinguere un difetto del driver, una precedente corruzione di memoria e un'interazione con il dispositivo o la rete. Le firme valide dei pacchetti non dimostrano che il software sia privo di difetti. Nessuna prova attribuisce la causa al sensore meteo.

## Ipotesi alternative e limiti

- **VPN, certificati o RDP.** Spiegano una possibile disconnessione, ma non i cinque arresti del kernel. Nessun nesso documentato con il rinnovo dei certificati.
- **Alimentazione e temperatura.** Dopo la prima perdita controllata il consumo resta apprezzabile per oltre sei minuti. Mancano tensione sul lato 12 V e temperatura durante gli eventi. Il bip riferito dall'operatore non basta a diagnosticare un guasto.
- **RAM e disco.** Lo stato sintetico del disco e l'inventario della RAM non escludono errori. Cercare eventi WHEA e storage, dati SMART e riscontri diagnostici se il problema persiste.
- **Fase finale.** Gli eventi 41, 6008, BugCheck 1001 e Windows Error Reporting 1001 sono coerenti con il quinto dump. Restano da chiarire il meccanismo della ripartenza spontanea e il successivo calo a 1 W.

## Criterio di verifica

Confrontare il funzionamento prima e dopo il solo cambio di percorso USB. Verificare che il Prolific dipenda dal controller locale, che i dati meteo si aggiornino e che le protezioni reagiscano alla perdita di dati. Un test positivo di 15 minuti è preliminare. Il driver virtuale può restare caricato anche senza periferiche. Per aumentare la confidenza servono avvii presidiati autorizzati e osservazione prolungata, senza provocare deliberatamente un altro crash. Se il difetto ricompare, preservare il nuovo dump e riesaminare lo stack prima di cambiare altri componenti.

[Registro dell'incident](INC-20261222-EAGLE3.md) · [Procedura per Manciano](../lte-manciano-2026-12-17/Visita-Manciano.md#eagle3)
