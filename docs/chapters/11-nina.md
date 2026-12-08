# Capitolo 11 — N.I.N.A.

**Codice capitolo:** DSG-CH-011  
**Revisione:** 0.6  
**Stato:** Bozza consolidata

## 11.1 Scopo

N.I.N.A. costituisce il software di orchestrazione delle sessioni osservative di Digital StarGate. Coordina montatura, camera principale, ruota portafiltri, fuocheggiatore, plate solving, guida e sequenze automatiche.

## 11.2 Campo di applicazione

Il presente capitolo descrive:

- profili di configurazione;
- connessione dei dispositivi;
- sequenze avanzate;
- plate solving;
- autofocus;
- dithering;
- meridian flip;
- gestione degli errori;
- logging e backup.

## 11.3 Architettura funzionale

```mermaid
flowchart TD
    A[N.I.N.A.] --> B[ASCOM Platform]
    A --> C[ASTAP]
    A --> D[PHD2]
    B --> E[CPWI / CGX-L]
    B --> F[Camera principale]
    B --> G[Fuocheggiatore]
    B --> H[Ruota portafiltri]
```

## 11.4 Profili operativi

I profili effettivamente verificati l’8 dicembre 2026 sono distinti dai precedenti identificativi di progetto:

| Profilo salvato | Setup confermato | Stato della verifica |
|---|---|---|
| Celestron C8 + Riduttore | C8 0,63×, QHY695A mono, Pegasus sul primario, OAG | Configurazione salvata e analisi storica |
| Skywatcher 4-200P + Evoguide Copy | Quattro 0,95×/760 mm, ATR294C, ESATTO, Evoguide | Configurazione salvata; curve storiche del TEST, non del Copy |
| CGX-L TEST ALPHA12 | Profilo separato del Quattro | Attivo durante la verifica; solo precedente aggiornamento plate solver |

[Dossier operativo con parametri, metodo matematico, prove e rollback](../operations/nina-autofocus-platesolver-2026-12-08.md). Le procedure di connessione/esposizione sotto sono istruzioni per un futuro avvio autorizzato, non attività eseguite nel collaudo offline.

## 11.5 Sequenza di inizializzazione

### Procedura DSG-PROC-011-01 — Avvio di N.I.N.A.

1. Avviare CPWI e verificare la connessione alla CGX-L.
2. Avviare PHD2.
3. Avviare N.I.N.A.
4. Selezionare il profilo corretto.
5. Connettere tutti i dispositivi.
6. Verificare camera, temperatura, montatura, fuocheggiatore e ruota filtri.
7. Eseguire un plate solve di prova.
8. Eseguire un autofocus di prova.
9. Salvare eventuali modifiche al profilo.

## 11.6 Plate solving

ASTAP è il solver di riferimento. Il flusso standard prevede:

1. slew verso il target;
2. acquisizione immagine;
3. solve;
4. correzione del puntamento;
5. nuova acquisizione fino al rispetto della tolleranza.

### Criteri di accettazione

| Parametro | Requisito |
|---|---|
| Coordinate iniziali | Coerenti con il target |
| Scala immagine | Configurata correttamente |
| Tolleranza centratura | 1 arcmin salvato; collaudo reale aperto |
| Numero massimo tentativi | 2 totali, intervallo 1 minuto |

ASTAP 2026.11.29 x64/D80 affiancato al vecchio programma: downsample 1 sul C8, 2 su Copy e TEST. Prove standalone su copie M27/NGC281 riuscite; non equivalgono a centratura hardware. [Dettagli e limiti](../operations/nina-autofocus-platesolver-2026-12-08.md#plate-solver-configurazione-precedente-conservata).

## 11.7 Autofocus

L'autofocus viene eseguito:

- all'inizio della sessione;
- dopo il meridian flip;
- al cambio filtro, quando previsto;
- dopo variazioni termiche significative;
- quando l'FWHM supera la soglia prevista.

### Configurazione salvata l’8 dicembre 2026

Iperbole pesata asimmetrica C8, simmetrica Copy; passo 200/5000, offset iniziale 4/3, un frame per punto, assestamento 2 s C8/1 s Copy, due tentativi, timeout 600 s e R² 0,85. Pausa guida C8 sì/Copy no. Offset differenziali dei filtri non calibrati, disabilitati.

Tempi AF C8: L-Pro/L 6 s, RGB 10 s, Hα/SII/OIII 15 s, bin 2×2, gain/offset 15/132. Copy: LPRO/UHC 5 s, Extreme 10 s iniziali prudenziali, bin 1×1, gain/offset 910/99. Gli override gain/offset fissano i valori camera esistenti senza modificare le LIGHT. Nessuna nuova calibrazione fisica, misura di backlash o attivazione Fast Focus.

L’analisi usa 103 report C8 e 60 TEST Quattro, con limiti di trasferibilità al Copy. [Metodo, verifica e residui](../operations/nina-autofocus-platesolver-2026-12-08.md#metodo-matematico-offline).

### Parametri da registrare

- step size;
- backlash compensation;
- numero di punti;
- intervallo HFR/FWHM;
- filtro di riferimento;
- posizione finale.

## 11.8 Dithering

Il dithering è comandato da N.I.N.A. e realizzato da PHD2. Devono essere definiti:

- frequenza;
- ampiezza;
- tempo massimo di stabilizzazione;
- soglia RMS per la ripresa.

## 11.9 Meridian flip

### Procedura DSG-PROC-011-02 — Meridian flip automatico

1. Sospensione delle esposizioni.
2. Arresto della guida.
3. Comando di flip a CPWI.
4. Attesa del completamento.
5. Plate solving.
6. Autofocus.
7. Riavvio della guida.
8. Ripresa della sequenza.

## 11.10 Gestione degli errori

| Evento | Azione primaria | Escalation |
|---|---|---|
| Camera non connessa | Riconnessione | Arresto sequenza |
| Plate solving fallito | Nuovo tentativo | Notifica operatore |
| Autofocus fallito | Ripetizione | Pausa sequenza |
| Guida persa | Riaggancio PHD2 | Arresto controllato |
| Flip fallito | Stop immediato | SAFE MODE |

## 11.11 Logging e backup

Devono essere salvati:

- log applicativi N.I.N.A.;
- profili;
- sequenze;
- plugin installati;
- impostazioni autofocus;
- report di sessione.

## 11.12 Checklist di validazione

- [ ] Profilo corretto selezionato
- [ ] Tutti i dispositivi connessi
- [ ] Plate solving valido
- [ ] Autofocus valido
- [ ] PHD2 connesso
- [ ] Percorso di salvataggio verificato
- [ ] Sequenza testata

## 11.13 Troubleshooting

### Plate solving non riuscito

Verificare scala immagine, coordinate iniziali, fuoco, nuvole e configurazione ASTAP.

### Autofocus instabile

Verificare seeing, backlash, fissaggio del motore, step size e filtro selezionato.

### Sequenza bloccata dopo il flip

Verificare CPWI, PHD2, timeout e stato della montatura.

## 11.14 KPI

| KPI | Descrizione |
|---|---|
| Success rate plate solving | % solve completati |
| Success rate autofocus | % autofocus validi |
| Sessioni completate | % sequenze terminate |
| Recovery automatici | Numero e percentuale di successo |

## 11.15 Dati da validare

- versione N.I.N.A.;
- plugin installati;
- nomi reali dei profili;
- parametri autofocus;
- parametri dithering;
- timeout e tentativi di recovery.
