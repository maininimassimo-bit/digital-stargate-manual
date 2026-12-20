# Manciano · E01–E03 · Avvisi SMS

**Aggiornamento del 19 dicembre, ore 18:57.** [Esito G03 e verifiche H-A](HA.md). Rientro automatico dopo 31 minuti e 20 secondi. Il controllo ogni 15 minuti è terminato. Rimangono attivi i giornalieri e il controllo SMS fino alla chiusura delle 24 ore.

18 dicembre 2026, ore CET. Aggiornamento del [verbale ter-A](TerA.md). [Checklist di verifica](Visita-Manciano.md).

**Evidenza successiva** · [Avvio del Pi e del router a pochi secondi di distanza](FB.md).

## E01 · Ricostruzione

Il kernel colloca il riavvio alle **13.51.50 CET** (btime e uptime concordi). La prima stima RMS delle 13.51.56 differisce di sei secondi. La voce di causa sconosciuta del 17 dicembre precede gli eventi del mattino del 18 anche per ID di inserimento. Non è attribuibile a questo riavvio.

| Ordine nel registro persistente | Interpretazione |
| --- | --- |
| 41046 | Ultima voce precedente, DHCP alle 12.36.19 CET. RMS risponde ancora alle 13.49.27. |
| 41047–41055 | Orologio arretrato al 9 dicembre. Inizializzazione DHCP, SIM1 e porte, passaggio temporaneo su mobile, uscite disattivate. Usare l’ordine di inserimento. |
| 41056 | Ora riallineata, modifica di Events Reporting alle 13.53.48, 118 secondi dopo l’avvio. Il registro non identifica chi abbia riscritto il file. |
| 41057 | Rientro su WAN cablata alle 13.53.54. |

**Causa non determinata.** La sequenza indica una ripartenza del sistema, non un semplice cambio SIM. La modifica registrata delle notifiche è successiva. Non risulta un comando di riavvio nel registro dispositivi RMS consultato. Il riavvio periodico ha orario 13.00 senza evidenza di esecuzione e il controllo ping è disabilitato. Il watchdog web è attivo ogni cinque minuti e può riavviare il router dopo 15 tentativi falliti. La [verifica dello script](E05.md) esclude il ciclo delle 13.50 perché richiede almeno 70 minuti. Manca la richiesta esplicita che compare per altri episodi, l’ultima il 9 dicembre. Il registro volatile disponibile parte dalle 16.16.05. Le sole righe di inizializzazione watchdog nel kernel non provano un intervento.

Prima di cambiare soglie, confrontare UPS, alimentazione del router e uptime degli altri apparati fra 13.49 e 13.55. Una ripartenza simultanea indirizzerebbe verso la sorgente condivisa. Se solo il router si è riavviato, controllare alimentatore e connettori e valutare un registro remoto per distinguere blocco, watchdog e riavvio comandato. Verificare anche la sincronizzazione delle regole con RMS dopo il prossimo avvio presidiato.

Il registro conferma il passaggio a SIM2 alle 14.14.03 per errore dati e il rientro alle 14.45.24 per timeout. La commutazione ha funzionato anche in assenza delle regole. Nessuna prova del recapito degli avvisi in quel periodo.

## E02 · Ripristino selettivo

Alle 16.22 il file conteneva ancora un solo carattere di fine riga. Dalla copia delle 11.22 sono state selezionate le due azioni SMS. La prima verifica in area temporanea ha rilevato un prefisso internazionale aggiuntivo. Dopo aver riprodotto il formato nazionale originale, la verifica SHA-256 e la lettura di due sezioni UCI sono riuscite. Sostituzione atomica alle 16.25.19 subordinata al file ancora vuoto e all’assenza di modifiche UCI pendenti.

| Evento | Azione abilitata |
| --- | --- |
| SIM1 → SIM2 | Una regola SMS |
| SIM2 → SIM1 | Una regola SMS |

Zero azioni email e zero azioni di notifica RMS in questo file. Gestione RMS attiva. Invariati i limiti e il failover. Nessun SMS sintetico, riavvio o cambio SIM forzato.

## E03 · Evidenze e limiti

Rilettura diretta positiva. Backup delle 16.21.28 e 16.25.45 cifrati separatamente e verificati con decifratura, SHA-256 e lettura degli archivi. Differenze limitate alle regole e al database statistico. Il file esportato è identico alle due regole originali selezionate. Per annullare la modifica recuperare solo il file dal backup preventivo dopo aver controllato che non ci siano ulteriori modifiche. Si perderebbero gli avvisi SMS.

WAN Starlink cablata, due risposte su due prima e dopo, RMS online e operativo. Due processi OpenVPN invariati, traffico osservato su entrambi nel periodo di lavoro. Allsky con TLS valido, pagina e JPEG HTTP 200, fotogrammi diversi delle 16.22.55 e 16.26.00. Queste verifiche puntuali non certificano la disponibilità continua.

Alle 16.30.43 e 16.40.29 le due regole hanno ancora la stessa impronta, senza modifiche UCI pendenti o ritentativi messaged in cron. Nessun nuovo cambio SIM osservato. Allsky ha pubblicato un nuovo JPEG alle 16.40.58.

Al prossimo cambio reale confrontare evento, singolo SMS ricevuto, assenza di email e contatori. Dopo il prossimo avvio presidiato rileggere subito le regole e ripetere dopo 5 e 15 minuti. Se scompaiono, salvare registro eventi, stato RMS e backup prima di ulteriori interventi. Non ripristinare il vecchio insieme di quattro azioni.

## Verifica SMS del 19 dicembre 2026

Orari CET. Il 18 dicembre alle 23.28 le due regole erano presenti. Il registro persistente consente di ricostruire la sequenza successiva.

| Ora | Riscontro |
| --- | --- |
| 18 dicembre 23.46.10 | Evento 41090, passaggio da SIM1 a SIM2 per errore di connessione dati. |
| 19 dicembre 00.54.38–00.55.30 | Eventi 41096 e 41097, WAN mobile per 52 secondi e rientro sulla cablata. La categoria Backup indica qui il cambio WAN. |
| 00.55.38–00.55.39 | Eventi 41098–41100, modifiche a Events Reporting, Network e SIM switch. |
| 00.55.54 | Ultima scrittura del file delle notifiche, ridotto a un solo ritorno a capo nei backup delle 08.13 e 16.06. |
| 00.56.54 | Evento 41110, ritorno a SIM1 attribuito dal router al superamento del limite dati. Verificare il consumo effettivo prima di affidarsi alla SIM2. |
| 00.57.04 | Scrittura di rut_fota. Tra sera e mattina cambia lo stato di connessione del client. |

L’uptime cresce attraverso la finestra. Nessun riavvio rilevato. RMS non mostra automazioni nella sezione Alerts & Automations. Il cron esportato non contiene una riscrittura esplicita delle regole. Il log volatile disponibile inizia alle 15.44. Il registro persistente documenta la sequenza ma non identifica il processo. La correlazione con il rientro WAN è da verificare. Nessuna prova che FOTA abbia installato un aggiornamento o cancellato le regole.

### Ripristino selettivo e osservazione

Alle 16.12 il router conferma due regole abilitate, una per direzione, esclusivamente SMS. Sostituzione atomica subordinata alla verifica del file vuoto e dell’impronta SHA-256 della configurazione E02. Backup cifrati delle 16.06.06 e 16.12.50 verificati in decifratura. Cambiano solo events_reporting e il database statistico. Rispetto alla sera precedente resta una differenza in rut_fota per stato e orario di aggiornamento.

Starlink via Ethernet risponde 3/3 prima e 3/3 dopo. RMS online, due processi OpenVPN invariati e contatori in aumento sui due tunnel. Allsky registra sette campioni validi con sette immagini distinte tra i backup. Nessun cambio forzato o messaggio di prova. Il recapito resta da verificare al prossimo evento reale.

Controlli orari programmati fino al 20 dicembre alle 16.12 CET, subordinati a PC disponibile e sessione RMS valida. Registrare eventuali intervalli scoperti. In caso di recidiva acquisire prima registri, impronta e backup, confrontando in particolare i passaggi WAN e i limiti dati.

### Riscontro sui consumi della SIM2

Dal 4 al 19 dicembre UTC, fino alla lettura pomeridiana del 19, RMS riporta 332,17 KB per SIM2. Il router ha la soglia mensile impostata a 150000 MB con decorrenza il giorno 4. Il volume osservato non spiega il motivo registrato alle 00.56.54. La finestra UTC e la contabilizzazione RMS possono differire dai dati locali e da quelli del gestore. Confrontare i tre contatori prima di qualsiasi azzeramento. Soglie invariate.

### Diagnosi SIM2 del 19 dicembre, ore 16.20 CET

**Il superamento della soglia non è confermato dai volumi registrati.** Tra i 12 eventi di cambio SIM conservati dal 17 dicembre alle 18.08, solo il 41110 riporta questa causale. Il ritorno a SIM1 è avvenuto 84 secondi dopo il rientro sulla WAN cablata. I tre rientri precedenti riportano timeout.

| Riscontro | Valore e copertura |
| --- | --- |
| Configurazione SIM2 | Avviso a 100 GB, limite a 150 GB, ciclo mensile dal giorno 4. La WebUI divide i MB per 1000. |
| Archivio locale, tabella days | 398.166 byte ricevuti e 1.131.079 trasmessi. Totale 1.529.245 byte, con righe SIM2 solo per il 17, 18 e 19 dicembre. |
| Confronto tra backup | Da 242.180 byte alle 23.28 del 18 a 1.529.245 alle 08.13 del 19. Incremento di 1.287.065 byte. Stesso totale alle 16.12 e in entrambi i database locali interrogati sul dispositivo. |
| Integrità | Controllo SQLite quick_check positivo sul backup delle 16.12. La tabella guard è vuota alla verifica. Manca il valore istantaneo usato per decidere il cambio. |

Il firmware associa il codice interno 0 alla secondaria e 1 alla primaria. A SIM1 attiva la WebUI indica N/A per SIM2. Il valore temporaneo della SIM attiva non misura il residuo della secondaria. Per replicare il calcolo sommare RX e TX della sola serie 0 in days, evitando di aggiungere i dati orari già aggregati o la seconda copia del database.

I campioni RMS delle 00.49.39 e 00.55.55 CET mostrano SIM2 e WAN cablata. I 52 secondi su mobile cadono tra i due campioni. Questo spiega perché il cambio WAN sfugge allo storico dinamico, ma non dimostra come RMS calcoli i consumi. Alle 01.00.56 risulta SIM1. Il totale RMS e quello locale hanno coperture diverse. Mancano il saldo del gestore e la prova della copertura dell’intero ciclo.

Restano da distinguere un errore temporaneo del controllo soglia e una causale errata nel registro. Nessun azzeramento, modifica delle soglie, riavvio o cambio SIM forzato. Alle 16.20 RMS online su Ethernet, tre risposte su tre via Starlink, traffico crescente su entrambi i tunnel e regole SMS conformi. Ultimo campione Allsky valido.

**Proposte iniziali.** Integrare nel controllo giornaliero il confronto tra variazioni locali e causali di cambio, segnalando le lacune. Verificare ciclo e residuo con ho. Al prossimo evento acquisire i valori del controllo soglia mentre SIM2 è attiva. In caso di recidiva sottoporre a Teltonika la cronologia anonimizzata previa autorizzazione. Riservare ogni prova forzata a una visita con accesso locale e collegamento alternativo.

### G01–G04 · Monitoraggio del 19 dicembre

G01 e G02 sono integrati nel controllo locale. Ogni backup cifrato importato alimenta la dashboard con i byte RX e TX del ciclo di ciascuna SIM, la soglia letta dalla configurazione e i giorni con dati. Il riscontro giornaliero è programmato alle 08.37 dopo il backup F-B. Il controllo associa ogni causale limite alla prima lettura successiva disponibile nello stesso ciclo. Un totale inferiore segnala un limite non confermato. Una lettura successiva sopra soglia non dimostra l’ora del superamento. In assenza di dati utili il confronto resta aperto.

| Backup delle 16.53.49 CET | Totale osservato | Giorni con righe | Limite configurato |
| --- | ---: | ---: | ---: |
| SIM1 dal 19 dicembre | 2,420 MB | 1 su 1 | 300 GB |
| SIM2 dal 4 dicembre | 1,529 MB | 3 su 16 | 150 GB |

G03 interroga tramite RMS le ultime 24 commutazioni e legge lo slot prima e dopo la misura. Scarta una lettura con slot discordanti. Alle 16.51.24 la SIM1 era attiva. Fra i 12 eventi recuperati il controllo ha riconosciuto il 41110 come limite non confermato. Le rilevazioni ogni 15 minuti sono previste fino al prossimo passaggio naturale a SIM2 e relativo rientro. Il PC e la sessione RMS devono essere disponibili. Una transizione breve può lasciare soltanto la causale. Il primo ciclo naturale e le esecuzioni automatiche restano da verificare.

G04 richiede l’accesso all’area personale ho. Il giorno 4 e i 150 GB sono parametri locali. Rinnovo, quota e residuo del gestore sono da confermare. Nessun dato di accesso deve essere riportato nel manuale.

Tra le 16.50 e le 16.53 Starlink ha risposto a sei ping su sei, RMS era online su Ethernet, i contatori di entrambi i tunnel OpenVPN sono cresciuti e Allsky ha aggiornato il fotogramma. Il backup finale conferma le due sole azioni SMS. Rimane la differenza già rilevata in rut_fota rispetto al riferimento F-B. Nessuna commutazione forzata, modifica di soglia o azzeramento.

## Esito delle 24 ore di monitoraggio SMS del 19–20 dicembre 2026

**Verifica di persistenza fallita.** Alla chiusura mancano entrambe le regole SMS per il cambio SIM. Nessuna azione email configurata. Non fare affidamento sugli avvisi SMS fino a nuova verifica.

| Ora locale CET | Riscontro |
| --- | --- |
| 19 dicembre, 16:12–21:22:40 | Due regole attive e impronta E02 conforme nei campioni disponibili. Controllo delle 18:18 mancante, verifica manuale alle 18:34. |
| 19 dicembre, circa 21:23 | Riavvio dedotto dal tempo di attività e dai nuovi processi VPN. Alle 21:24:58 il registro segnala una modifica a Events Reporting. La sequenza non identifica il responsabile né la causa del riavvio. |
| 19 dicembre, 22:20:15 | Prima lettura senza regole. Impronta SHA-256 con prefisso 01ba4719, corrispondente al solo carattere di fine riga. Stesso esito in tutte le letture successive. |
| 20 dicembre, 01:35–02:07 e 11:26–12:29 | Due passaggi a SIM2 per errore della connessione dati e due rientri a SIM1 per timeout. Nessun altro cambio nel registro fino alla chiusura. |
| 20 dicembre, 16:51 | Primo controllo dopo la scadenza delle 16:12. RMS online su Ethernet, Starlink 3 risposte su 3 con media 34,23 ms. Allsky valido con fotogramma di 70 secondi. |

Rispetto alle 15:53 il primo tunnel OpenVPN mostra traffico in entrambe le direzioni. Sul secondo si osservano solo 48 byte ricevuti e nessun byte trasmesso. I contatori di questo tunnel erano già ripartiti da zero alle 20:21 del 19 dicembre, prima del riavvio. Verificare il collegamento ausiliario con traffico applicativo autorizzato.

Le letture sono puntuali e la query restituisce solo gli ultimi sette eventi pertinenti. Mancano una misura esatta alle 16:12 del 20 dicembre e una prova di consegna degli SMS. La continuità tra i campioni non è certificata. Nessuna modifica o notifica di prova durante il monitoraggio. Prima di un nuovo ripristino esaminare le operazioni di avvio che riscrivono Events Reporting. Prosegue il controllo giornaliero F-B.
