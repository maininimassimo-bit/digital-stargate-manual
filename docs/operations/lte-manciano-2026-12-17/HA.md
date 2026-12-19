# Manciano · Verifiche H-A e progetto H-B

19 dicembre 2026 · Orari CET. Riferimenti [F-B](FB.md), [registro SMS e SIM](TerB.md), [checklist](Visita-Manciano.md).

## Continuità dei servizi

L’ultimo controllo congiunto delle 18:34 ha rilevato RMS online, WAN cablata, tre risposte Starlink su tre e crescita RX/TX di entrambi i tunnel OpenVPN rispetto alle 17:12. Allsky ha restituito un fotogramma valido. Alla riapertura di RMS alle 18:57 il portale ha richiesto il login. Serve una nuova lettura autenticata per confermare lo stato corrente dei tunnel e della WAN. La scadenza della sessione amministrativa da sola non indica una caduta del router.

Nessuna variazione al router, alle notifiche, alle soglie o al percorso di rete. Nessuna prova di interruzione forzata.

## H-A · Evidenze e decisioni

### H01 · Raccolta locale

La raccolta operativa è su J. Ultimo avvio Windows alle 18:10:30, prima del trasferimento. Tra le 18:47:28 e le 18:57:26 risultano 11 campioni Allsky validi su 11, 9 immagini distinte e intervallo massimo di 63 secondi. Il controllo temporaneo G03 è terminato dopo il rientro. Restano il controllo SMS e i due giornalieri.

Al prossimo avvio ordinario verificare accesso utente, unità dati e chiave separate, Python, Codex e sessione RMS. Richiedere due nuovi campioni automatici, dashboard aggiornata, controllo SQLite superato e prima esecuzione dei giornalieri delle 08:15 e 08:37. Una verifica manuale non sostituisce le scadenze. Conservare le copie precedenti fino alla convalida.

### H02 · Persistenza SMS

Finestra dal 19 alle 16:12 al 20 alle 16:12. I quattro backup dalle 16:12:50 alle 18:34:43 coincidono con il riferimento delle due azioni SMS, senza azioni email di switch. Conferma diretta alle 17:12 e alle 18:34. Rilevazione delle 18:18 mancante. Il controllo finale dovrà riportare le lacune e distinguere configurazione da consegna effettiva. Nessun SMS di prova.

### H03 e H04 · Commutazione e contabilità

Il 19 dicembre l’evento 41132 registra la transizione alle 17:42:29. Alle 17:53:50 SIM2 riportava 1,55648 MB attivi. Alle 17:54 RMS indicava WAN cablata, RSRP −115 dBm e SINR −1,3 dB. Il 41138 registra il rientro alle 18:13:49 dopo 31 minuti e 20 secondi, coerente con il timeout. SIM1 confermata alle 18:34:11. Le variazioni di rete e selezione SIM nel backup intermedio scompaiono al rientro. Non risulta un passaggio della WAN a LTE nei campioni.

Entrambi gli eventi hanno indicatore limite zero. La lettura aggregata non distingue con certezza perdita di rete da verifiche fallite. Il segnale debole da solo non dimostra la causa. Alla prossima occorrenza confrontare causale testuale, registrazione modem, esiti delle sonde e WAN nello stesso minuto.

Il 41110 delle 00:56:54 è precedente e resta non confermato. La SIM2 registra 1.579.524 byte su 3 giorni dei 16 attesi dal 4. Il totale dei giorni disponibili concorda con il backup, ma 13 giorni assenti non equivalgono a consumo nullo. Confrontare con rinnovo, quota e residuo del gestore allo stesso istante prima di proporre correzioni. Nessun azzeramento.

### H05 e H06 · Configurazione e recuperabilità

Nel backup delle 18:34:43 l’unico file di configurazione differente dal riferimento F-B è rut_fota. Cambiano connection_state e last_update. La telemetria presenta una sola versione firmware. Conservare il confronto integrale e distinguere queste due variazioni informative dalle modifiche alle politiche di aggiornamento. Nessuna esclusione globale del file.

Tutti i 38 oggetti cifrati sono stati decifrati in memoria con autenticazione e confronto SHA-256. I sette backup F-B permettono l’estrazione dei contatori e i tre CSV la lettura LTE. I dieci oggetti F-B coincidono byte per byte con la copia precedente sul disco di sistema. La chiave risiede su un’altra unità. Non è confermata una replica fuori macchina. Il ripristino completo richiede hardware isolato, senza connessione alla produzione né identità RMS o VPN duplicate.

### H07 · Riavvio del 18 dicembre

Un solo calo di uptime fra i campioni RMS ordinati. Alle 13:55:55 l’uptime di 239 secondi colloca l’avvio alle 13:51:56, sei secondi dopo il dato kernel delle 13:51:50. L’avvio stimato del Pi intorno alle 13:52 rende prioritario verificare alimentazione e comandi condivisi. La correlazione non prova un blackout. Prima di scollegare apparati preservare i registri 13:49–13:55 di Pi, UPS e prese, verificare gli orologi e associare fisicamente i dispositivi TecnoManager.

### H08 e H09 · Serie storiche

Tre esportazioni RMS, 1.458 righe, 795 istanti distinti dal 17 dicembre alle 00:03:20 al 19 alle 18:35:03. Per timestamp duplicato si conserva l’esportazione più recente. Tutti i campioni riportano Wired. Le lacune tra campioni impediscono una stima di disponibilità continua. I contatori OpenVPN crescenti dimostrano traffico tra letture, senza escludere brevi riconnessioni.

| SIM | Campioni | RSRP mediano | SINR mediano |
|---|---:|---:|---:|
| Iliad | 737 | −119 dBm | −10,9 dB |
| ho. | 58 | −114 dBm | −5,4 dB |

ho. ha mediane migliori in finestre diverse e molto meno numerose. Mantenere la priorità attuale. Ripetere le misure con orientamento, durata e orari confrontabili.

Dal 18 alle 23:26:11 al 19 alle 18:57:26 Allsky conta 1.139 campioni validi su 1.146 e un intervallo massimo fra letture di 1.742 secondi. La sonda considera pagina, presenza, età e variazione dell’immagine. Un buco nella raccolta non prova un’interruzione dell’osservatorio.

### H10 · Chiusura

Registrare separatamente il primo riavvio successivo, l’esito SMS a 24 ore, la nuova verifica RMS e le evidenze fisiche nella [checklist](Visita-Manciano.md). Pubblicare solo aggregati e orari.

## H-B · Progetto da approvare prima dell’attivazione

| Voce | Funzionamento proposto | Prova di accettazione |
|---|---|---|
| H11 Replica | Dopo ogni backup verificato copiare solo cifrato e impronta su destinazione separata dal PC con versioni protette. Conservare la chiave separatamente. | Simulare indisponibilità della destinazione, mantenere la copia locale e verificare il recupero su ambiente isolato. |
| H13 Dashboard | Mostrare separatamente ultimo tentativo, ultimo successo, età del JPEG e aggiornamento RMS. Calcolare l’età anche all’apertura della pagina. | Su dati di prova dopo 3 minuti senza sonda mostrare dato scaduto, mantenendo distinta l’immagine ferma. |
| H14 Storico | Ogni 5 minuti misurare da un punto autorizzato latenza, perdita e via di uscita. Separare HTTPS esterno da ping Starlink e variazioni RX/TX dei tunnel. | Confrontare 24 ore con i registri, mostrare mediana, 95° percentile e campioni mancanti. Nessuna commutazione automatica aggiuntiva. |
| H17 Controllo esecuzioni | Osservatore indipendente del PC, ricevute senza identificativi. Segnalare sonda oltre 3 minuti e giornalieri oltre 30 minuti dalla scadenza. Escludere attività concluse. | Omettere una ricevuta sintetica e ottenere un solo avviso locale e un solo rientro. Distinguere sessione scaduta, PC assente e servizio guasto. |
| H18 Rapporto | Lunedì alle 09:00 generare localmente un riepilogo dei sette giorni precedenti con copertura, switch, VPN, LTE, Allsky e backup. | Riconciliare i totali con i registri e indicare dati assenti. Nessuna email o pubblicazione automatica. |
| H19 Integrità | Ogni settimana controllare autenticazione, impronta, leggibilità degli archivi e SQLite in memoria. Trimestralmente provare recupero isolato. | Su copie di test rilevare alterazione e chiave indisponibile, preservando originali e ultima versione sana. |

Prima dell’implementazione scegliere destinazione, custodia della chiave, limiti di conservazione e punto di osservazione indipendente. Proposta iniziale di 30 giorni per i campioni e 12 settimane per gli aggregati, senza cancellazioni fino ad approvazione. Avviare in parallelo su dati di test, misurare carico e spazio, poi abilitare una funzione alla volta. In caso di regressione fermare solo la nuova funzione e mantenere raccolta e backup correnti.

