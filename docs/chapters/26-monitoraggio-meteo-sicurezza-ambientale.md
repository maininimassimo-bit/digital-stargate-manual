# Capitolo 26 – Monitoraggio meteo e sicurezza ambientale

**Codice documento:** DSG-TM-001-26  
**Revisione:** 0.2 Draft

## 26.1 Scopo

Questo capitolo definisce i principi, i segnali e le procedure con cui Digital StarGate valuta la compatibilità delle condizioni ambientali con l'apertura e la prosecuzione di una sessione osservativa.

La funzione meteo deve essere considerata un sistema di sicurezza: in presenza di dati assenti, incoerenti o non affidabili, l'osservatorio deve assumere lo stato più prudente.

## 26.2 Parametri ambientali

I parametri da monitorare comprendono, dove disponibili:

- pioggia o precipitazioni;
- umidità relativa;
- temperatura ambiente;
- punto di rugiada e relativo margine;
- velocità e raffiche di vento;
- copertura nuvolosa;
- luminosità del cielo;
- presenza di condensa;
- qualità o disponibilità del dato meteo.

## 26.3 Classificazione dello stato

| Stato | Significato | Azione |
|---|---|---|
| SAFE | condizioni entro le soglie | apertura e osservazione consentite |
| WARNING | parametro vicino alla soglia | monitoraggio rafforzato |
| UNSAFE | soglia superata | chiusura controllata |
| UNKNOWN | dato assente o incoerente | trattare come UNSAFE, salvo procedura locale controllata |

## 26.4 Principi di sicurezza

1. La pioggia ha priorità massima.
2. Il vento deve essere valutato sia come media sia come raffica.
3. L'umidità deve essere correlata al punto di rugiada.
4. Un singolo sensore non affidabile non deve produrre un falso SAFE.
5. Lo stato meteo deve essere persistente per un intervallo configurato prima di autorizzare la riapertura.
6. La riapertura automatica, se prevista, deve richiedere una finestra stabile e priva di allarmi.

## 26.5 Logica decisionale

```text
DATI DISPONIBILI?
  |-- NO  --> UNKNOWN --> CHIUSURA / BLOCCO APERTURA
  |
  |-- SI
       |
       |-- PIOGGIA? -------- SI --> UNSAFE
       |-- VENTO OLTRE SOGLIA? SI --> UNSAFE
       |-- DEW MARGIN CRITICO?  SI --> WARNING/UNSAFE
       |-- SENSORI COERENTI?    NO --> UNKNOWN
       |-- TUTTO REGOLARE?      SI --> SAFE
```

## 26.6 Procedura DSG-PROC-026-01 – Valutazione pre-apertura

1. Acquisire gli ultimi dati disponibili.
2. Verificare timestamp e freschezza delle misure.
3. Controllare lo stato del sensore pioggia.
4. Verificare vento medio e raffiche.
5. Calcolare o leggere il margine rispetto al punto di rugiada.
6. Verificare la coerenza tra sensori e osservazione AllSky.
7. Classificare lo stato SAFE, WARNING, UNSAFE o UNKNOWN.
8. Consentire l'apertura solo con stato SAFE.
9. Registrare valori e decisione nel log della sessione.

## 26.7 Procedura DSG-PROC-026-02 – Transizione a UNSAFE

1. Sospendere l'avvio di nuove esposizioni.
2. Terminare o annullare l'esposizione in corso secondo la gravità.
3. Arrestare la guida.
4. Parcheggiare la montatura.
5. Chiudere la copertura.
6. Verificare CLOSED.
7. Salvare i dati meteo e i log.
8. Notificare l'operatore.

In caso di pioggia confermata, la procedura deve privilegiare la rapidità della messa in sicurezza.

## 26.8 Isteresi e riapertura

Per evitare cicli ripetuti di apertura e chiusura:

- usare soglie differenziate per passaggio SAFE→UNSAFE e UNSAFE→SAFE;
- richiedere una durata minima di stabilità;
- impedire riaperture dopo pioggia per un intervallo prudenziale;
- richiedere conferma manuale dopo eventi severi o dati incoerenti.

## 26.9 Guasti e anomalie

| Evento | Classificazione | Azione |
|---|---|---|
| dato non aggiornato | UNKNOWN | blocco apertura / chiusura |
| sensore pioggia non disponibile | CRITICAL | trattare come UNSAFE |
| valori impossibili | UNKNOWN | verificare sensore e cablaggio |
| AllSky non raggiungibile | WARNING | usare altri sensori, senza ridurre le protezioni |
| vento oscillante vicino alla soglia | WARNING | applicare isteresi e monitoraggio continuo |

## 26.10 Manutenzione

### Mensile

- verificare timestamp e continuità dei dati;
- controllare log e allarmi;
- pulire sensori esposti secondo le istruzioni del produttore;
- confrontare i dati con una sorgente indipendente.

### Trimestrale

- simulare una transizione a UNSAFE;
- verificare la corretta propagazione dell'allarme;
- collaudare la chiusura automatica.

### Annuale

- verificare taratura e stato fisico dei sensori;
- riesaminare le soglie sulla base degli incidenti e delle condizioni locali.

## 26.11 Checklist meteo

- [ ] dati aggiornati;
- [ ] sensore pioggia operativo;
- [ ] vento entro soglia;
- [ ] margine di rugiada accettabile;
- [ ] stato AllSky disponibile;
- [ ] nessuna incoerenza;
- [ ] stato finale classificato;
- [ ] decisione registrata.

## 26.12 Dati da validare

> **Riscontro 08/12/2026:** verificati software CloudWatcher, sorgente JSON attiva e profilo SafetyMonitor Hub. Il modello pioggia indicato dall’Owner corrisponde al tipo C; anemometro Black confermato. Il collaudo fisico del sensore e della propagazione dei guasti resta aperto. Vedere il [dossier operativo](../operations/cloudwatcher-configuration-2026-12-08.md).

> **DA VALIDARE:** soglie operative di vento, umidità e margine di rugiada.

> **Riscontro 08/12/2026:** CloudWatcher configurato con ritardo di ritorno a SAFE di 300 s. È un’impostazione osservata, non attestazione del collaudo di riapertura o dell’intera catena di sicurezza.


## 26.13 Configurazione CloudWatcher verificata l’8 dicembre 2026

Il [dossier operativo e di continuità](../operations/cloudwatcher-configuration-2026-12-08.md) registra le modifiche locali separatamente autorizzate dall’Owner, i backup privati e i limiti delle verifiche. La pubblicazione di questo capitolo non esegue ulteriori modifiche sul dispositivo.

- **UNKNOWN generates UNSAFE** attivo; soglie pioggia tipo C **3200 / 2800 / 10 cicli**. Il valore 10 è il minimo Rain/limite UNKNOWN, non la soglia d’inizio pioggia.
- Quota CloudWatcher allineata al riferimento N.I.N.A. confermato dall’Owner come SLM; valore esatto conservato privatamente. Anemometro Black e riscaldamento invariati.
- JSON aggiornato e N.I.N.A. osservato UNSAFE coerentemente con VeryLight diurno; nessuna prova con acqua, fault injection o chiusura fisica effettuata.
- **Wet non è configurato UNSAFE**: un’eventuale modifica richiede proposta e autorizzazione separate.
- **Relè da verificare:** indicazione Opened → Closed dopo Stop/Start con controllo disabilitato. Non rappresenta lo stato cupola e non certifica assenza di effetti indiretti. Non abilitarlo o comandarlo per inferenza.

Restano collaudo pioggia in manutenzione isolata, comportamento completo su dati mancanti/UNKNOWN, persistenza dopo riavvio e confronto stagionale con AllSky. Le procedure delle sezioni precedenti descrivono obiettivi operativi: questa verifica non attesta la loro esecuzione o acceptance complessiva.
