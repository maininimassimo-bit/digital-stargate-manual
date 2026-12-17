# Pegasus Pocket Powerbox nell’amministrazione Allsky

Aggiornamento tecnico del **11 dicembre 2026** (installazione e integrazione ambientale del 7 dicembre). Integrazione privata del controller **Pegasus Astro Pocket Powerbox originale (PPB), firmware 1.5**, riconosciuto con risposta `PPB_OK`. Non è il modello Micro o Advance. Il collegamento USB e la versione sono stati verificati via protocollo seriale; numero di serie, revisione della scheda e caratteristiche della fascia non sono stati rilevati.

## Accesso e componenti

Dopo il login alla WebUI locale/VPN, aprire **System → Pegasus · Anticondensa**. La pagina amministrativa è `/pegasus.php`; non appartiene al sito pubblico Allsky. La porta pubblica rifiuta pagina e API, come gli accessi senza sessione autenticata.

| Componente | Funzione |
| --- | --- |
| `html/pegasus.php` | Pagina privata, API e verifica sessione/CSRF |
| `config/myFiles/pegasus/control.py` | Accesso esclusivo alla seriale e comandi limitati |
| `config/myFiles/pegasus/history.py` | Raccolta e lettura della telemetria locale |
| `config/myFiles/pegasus/reboot.py` | Riavvio esplicito, senza ritentativi automatici |
| `dsg-pegasus.service` | Servizio separato da acquisizione e rilevatori |
| `/run/dsg-pegasus/control.sock` | Socket Unix privato, senza nuova porta TCP |
| `/var/lib/dsg-pegasus/` | Database e registro dei cambi, privati |

Il sistema usa il driver kernel FTDI già presente e `pyserial` nell’ambiente Python esistente; **INDI non è stato installato**, né sono stati aggiornati sistema operativo o firmware. La porta è individuata dal collegamento persistente USB, a **9600 baud, 8N1**, senza enumerare pubblicamente seriali o percorso fisico USB. L’accesso concorrente alla seriale è esclusivo. La unit limita dispositivi, rete e scritture; il socket accetta solo i peer autorizzati root/server web. La telemetria non viene inoltrata al portale o alla PWA.

## Dati e significato

| Dato | Interpretazione |
| --- | --- |
| Tensione | Lettura dell’alimentazione PPB |
| Corrente | Sensore del gruppo delle quattro uscite 12 V; non misura le fasce o l’uscita DSLR |
| Temperatura, umidità, rugiada | Sensore ambiente Pegasus, distinto da CloudWatcher e dal sensore fotografico |
| Margine dalla rugiada | Temperatura ambiente meno punto di rugiada, in °C; non misura la temperatura della finestra ottica |
| A/B e Auto-Dew | Potenza PWM comandata e modalità automatica; non temperatura effettiva delle fasce |
| Gruppo 12 V e DSLR | Stato letto, senza pulsanti per commutarli |
| Modello, firmware e ultima lettura | Identificazione e freschezza dei dati disponibili |

L’Owner ha inizialmente indicato la fascia Allsky sul canale **A**. L’associazione fisica resta da ricontrollare prima di cambiare il cablaggio: i controlli permettono di regolare entrambi i canali e le potenze possono essere modificate manualmente. Non considerare una percentuale descritta in un vecchio resoconto come stato corrente; rileggere sempre la pagina.

Non vengono esposti come disponibili uptime, consumi cumulativi o ulteriori allarmi non documentati/verificati per questa PPB. Non si applica al modello originale il protocollo dei modelli Micro/Advance.

## Grafici e raccolta

La pagina aggiorna la lettura corrente ogni **10 secondi** mentre è aperta. Il servizio raccoglie un campione ogni **circa 60 secondi**, anche a pagina chiusa; il tempo di comunicazione può allungare leggermente la cadenza. La vista copre le ultime **24 ore**, con conservazione locale di **7 giorni**.

Sono disponibili grafici di temperatura/rugiada/margine, umidità, tensione e PWM A/B. Sono mostrati solo campioni realmente raccolti dall’attivazione del servizio, senza ricostruire periodi antecedenti; vuoti superiori a tre minuti non vengono collegati. La perdita di contatto non genera valori fittizi. Letture non aggiornate sono segnalate e i comandi vengono disabilitati quando lo stato non è fresco. I grafici non costituiscono una misura del riscaldamento della finestra né una certificazione dell’assenza di condensa.

Il database `telemetry.sqlite3` e il registro `changes.jsonl` restano nella directory privata del servizio. Lo storico mostra le ultime applicazioni, gli eventuali fallimenti e le richieste di riavvio del servizio; non certifica cambi eseguiti da altri software o pulsanti hardware.

## Regolazione manuale e Auto-Dew

1. Leggere i valori effettivi e verificare a quale uscita sia collegata la fascia.
2. Per il controllo manuale, disattivare Auto-Dew e inserire percentuali intere da 0 a 100 per A/B.
3. Selezionare la conferma e premere **Applica impostazioni**.
4. Controllare i valori riletti dalla Powerbox. **Annulla modifiche e rileggi** scarta soltanto l’editing non applicato.

Auto-Dew governa entrambi i canali: quando attivo le percentuali manuali non vengono applicate. Una percentuale invariata conserva il PWM effettivo, evitando cambi per arrotondamento; la risoluzione è 0–255, quindi una richiesta percentuale può produrre una lettura leggermente diversa. Prima della scrittura è registrato privatamente lo stato precedente. Valori fuori intervallo o stato cambiato nel frattempo sono respinti. Una verifica fallita tenta il ripristino delle sole impostazioni interessate e comunica se non è confermato.

Non sono introdotte nuove soglie scientifiche o regolazioni automatiche basate sui grafici. La sola apertura/chiusura della pagina o l’avvio del servizio non applicano percentuali predefinite.

## Riavvio protetto della Powerbox

La funzione usa il comando **`PF`**, documentato per PPB. Non riavvia intenzionalmente il sistema operativo Raspberry, ma **può interrompere o modificare le uscite e le fasce**: se il Raspberry, la camera o altri apparati sono alimentati dalla Powerbox, collegamento e acquisizione possono interrompersi. Le uscite possono tornare alle impostazioni memorizzate.

Per richiederlo, verificare i dispositivi alimentati, annullare/applicare gli editing pendenti, spuntare l’avviso, scrivere **RIAVVIA** e premere **Riavvia Pegasus**. Sono richiesti login, CSRF, conferma dedicata e stato delle uscite non cambiato.

Il comando viene inviato **una sola volta**, senza retry automatico. Il protocollo non restituisce una risposta di conferma: «comando inviato» non prova il riavvio completato. Attendere la riconnessione, rileggere le uscite e verificare gli apparati prima di riprovare. Dal 17 dicembre si applicano le condizioni di recupero descritte nella sezione sulla memoria delle fasce. In caso di errore di comunicazione dopo l’invio, l’esito è dichiarato incerto. Le richieste e gli invii sono registrati privatamente.

**Nessun riavvio hardware reale è stato eseguito nel collaudo di installazione.**

## Verifica firmware

La lettura `PV` conferma **1.5**. Nelle fonti ufficiali consultate non è stata trovata una versione successiva esplicitamente confermata per la PPB originale; **non è una certificazione che 1.5 sia l’ultima disponibile**. La verifica conclusiva richiede riconoscimento del dispositivo nel software ufficiale/supporto Pegasus e una proposta compatibile con il modello esatto. Le versioni del programma Windows o dei driver ASCOM non equivalgono a versioni firmware. Nessun aggiornamento o flashing è stato effettuato.

Riferimenti del produttore: [Pocket Powerbox originale](https://pegasusastro.com/products/pocket-powerbox/), [protocollo seriale PPB](https://pegasusastro.com/wp-content/uploads/2022/05/Pocket_Powerbox_Serial_Command_Table.pdf), [download ufficiali](https://pegasusastro.com/download/). Non usare firmware Micro/Advance come aggiornamento della PPB originale.

## Collaudo e limiti

- **15 test sintetici** riusciti: 9 sui controlli manuali e 6 sul riavvio; inclusi conferme mancanti, versione obsoleta, nessun retry dopo errore e blocco delle scritture se il registro non è scrivibile.
- Verificati sintassi PHP/JavaScript, archivio SQLite isolato, raccolta periodica reale e `quick_check=ok` del database.
- Sul servizio reale: letture, applicazione a valori invariati, rifiuto di percentuali non valide/stato obsoleto/peer non autorizzato; richiesta di riavvio senza conferma respinta. Nessun comando PF reale eseguito.
- Accessi senza login e dalla porta pubblica respinti con **403**. Verificati 11 hash protetti e PID/contatori di riavvio invariati per Allsky e rilevatori; riavviato soltanto il servizio Pegasus per caricare il proprio codice.
- Nel collaudo iniziale del 7 dicembre il percorso grafico autenticato completo non era stato verificato, per assenza di una sessione amministrativa attiva. Il successivo collaudo dei quattro grafici è documentato nella sezione dell’11 dicembre. Il riavvio fisico non è stato eseguito dall’assistente durante questi collaudi; non sono state cercate credenziali.

Il funzionamento del comando non attesta un sensore di temperatura della fascia o un effetto anticondensa misurato. Nessuna immagine o candidata meteora è stata coinvolta.

## Backup e rollback

Conservati backup mirati privati prima delle tre fasi: installazione pagina/servizio, aggiunta monitoraggio e aggiunta riavvio. Copie e manifesti di verifica rimangono separati sul Raspberry e su J:, fuori da Git. Non sono nuovi snapshot completi della configurazione Allsky e non sostituiscono la precedente copia pubblica sanificata.

Per rimuovere soltanto il riavvio, fermare esclusivamente `dsg-pegasus`, ripristinare insieme `control.py`, `history.py` e `pegasus.php` dalla copia precedente a quella fase e riavviare solo quel servizio. Il modulo `reboot.py` rimane inutilizzato. Per tornare alla fase iniziale usare il corrispondente lotto, senza mescolare revisioni di backend e pagina. Conservare database e audit; non ripristinare impostazioni fotografiche o servizi di acquisizione.

Per disabilitare l’interfaccia, fermare solo `dsg-pegasus` e rimuovere il collegamento dal menu con un confronto del file corrente. Ripristinare l’intero `index.php` precedente soltanto se non annulla modifiche successive. L’arresto del servizio non invia comandi di spegnimento o ripristino alle fasce e un rollback software non annulla un eventuale PF già inviato. Nessun rollback integrale o riavvio hardware è stato eseguito.

Lo [snapshot completo del 7 dicembre alle 19:41:47](allsky-configuration-backup.md#snapshot-completo-con-pegasus-e-gpio-7-dicembre-2026) include pagina/menu amministrativi, unit e i tre moduli Python Pegasus, oltre al drop-in GPIO. Telemetria, audit e dettagli hardware privati restano esclusi dall’export pubblico; il percorso seriale viene sostituito da un segnaposto. I backup mirati precedenti rimangono conservati. Il ripristino software non ripristina automaticamente EEPROM o potenze della Powerbox.

## Dati ambientali interni nel portale — 7 dicembre 2026

In fondo al riquadro cupola della [pagina Stato osservatorio](../status/index.md) sono disponibili **Temperatura ambiente** e **Umidità**, sotto il titolo **Interno cupola · Pegasus**. Questi valori si riferiscono all’interno della cupola, come indicato dall’Owner, e non al meteo esterno CloudWatcher né alla temperatura del sensore fotografico.

Il servizio di raccolta Allsky legge in sola lettura l’ultima misura SQLite già acquisita da Pegasus, senza aprire una seconda connessione seriale. Esporta esclusivamente temperatura, umidità, provenienza interna, stato e timestamp nel campo `indoor` del JSON pubblico esistente. Nessun controllo, corrente, tensione, percentuale delle fasce, audit o identificativo hardware è aggiunto alla proiezione pubblica. Il servizio Pegasus e le sue uscite non vengono modificati.

Il produttore accetta solo numeri finiti nei limiti di validazione del protocollo applicativo (temperatura −80…100 °C; umidità 0…100%), connessione seriale valida e misura non più vecchia di **180 secondi**; questi limiti servono a scartare dati invalidi, non sono soglie di sicurezza. Il browser aggiorna ogni 30 secondi, mostra l’ora italiana della misura e rimuove i valori alla scadenza, anche senza una nuova risposta. Dati mancanti, non validi, futuri oltre 5 secondi, scaduti o collegamento non disponibile mostrano trattini e un avviso. Il polling si sospende quando la pagina è nascosta.

Il trasporto riusa HTTPS e `dsg-live-data.json`; CORS è limitato all’origine del portale GitHub Pages, senza credenziali. Non è aperta alcuna nuova porta. L’interfaccia di comando Pegasus rimane amministrativa e protetta. Questi dati non costituiscono Safety Authority.

### Collaudo e ripristino della proiezione

Test sintetici del filtro sul PC e sul Raspberry: allowlist esatta, dati scaduti/futuri, valori fuori range o mancanti e seriale non connessa. Verificate letture reali, HTTP 200 e header CORS. Test browser automatizzati coprono aggiornamento, scadenza, errore della sorgente e contenimento del riquadro su desktop e telefono. Acquisizione, parametri fotografici, USB, maschere, calibrazione e rilevatori non sono modificati.

Prima dell’intervento sono state conservate copie private mirate del collettore e della configurazione HTTPS sul Raspberry e su J:. Lo snapshot completo delle **19:41:47** precede questa proiezione; non viene dichiarato come backup della nuova integrazione. Per ripristinarla, riportare il collettore alla copia precedente e rimuovere soltanto l’header CORS dedicato, validando la configurazione prima del reload del solo server web. Il modulo `pegasus_indoor.py` diventa inutilizzato. Nel portale, ripristinare insieme partial, CSS, script e riferimento MkDocs dalla revisione precedente. Non arrestare Allsky o Pegasus e non ripristinare potenze delle fasce.

Il codice riproducibile e il test del filtro sono in `tools/allsky/indoor/`. Il blocco UI conserva l’ingombro esterno della visualizzazione cupola e l’allineamento con l’anteprima Allsky.


## Backup completo dopo l’integrazione ambientale — 7 dicembre 2026

Il nuovo [snapshot delle 20:56:13](allsky-configuration-backup.md#snapshot-completo-con-ambiente-interno-pegasus-7-dicembre-2026) include l’interfaccia Pegasus completa, il filtro `pegasus_indoor.py`, il collettore aggiornato, la configurazione HTTPS privata e sei sorgenti pubblici del riquadro del portale fissati alla revisione della PR #664. La copia privata è conservata separatamente su Raspberry e J:; nel repository entra soltanto l’archivio sanificato con checksum. Telemetria, audit e candidati restano esclusi. Le verifiche hash, SQLite e continuità sono riuscite; nessun controllo della Powerbox o configurazione fotografica è stato modificato. Questo snapshot comprende la nuova proiezione, a differenza di quello precedente delle 19:41:47.


## Ripristino dei grafici dello storico — 11 dicembre 2026

### Causa e correzione

Le letture correnti funzionavano, mentre la pagina autenticata mostrava **«Storico non aggiornato: Nessuna risposta valida dalla Pegasus»**. Il servizio restituiva correttamente circa 1.387 campioni delle ultime 24 ore in un’unica riga JSON di circa 645 kB. In `html/pegasus.php`, `fgets($socket, 16384)` ne leggeva soltanto i primi 16 KiB circa: la decodifica della risposta troncata falliva. Non era una perdita dei dati nel database.

Corretta soltanto la lettura del socket nella pagina PHP: una riga completa, con limite di **4 MiB (4.194.304 byte, terminatore incluso)**, verifica del terminatore newline, controllo del timeout e rifiuto delle risposte vuote, incomplete o superiori al limite. Il timeout già previsto resta di 25 secondi. Il limite mantiene la memoria di lettura delimitata; non viene sostituito con una lettura senza limite o fino alla chiusura del socket. Il JSON continua a essere decodificato e validato dal percorso esistente.

Nessuna variazione al database, alla conservazione di sette giorni, ai campioni, alla finestra di 24 ore o ai colori delle serie. Restano invariati autenticazione, CSRF, restrizione dell’accesso pubblico e comandi di applicazione/riavvio. Non sono stati inviati comandi alle fasce o alle alimentazioni; nessun servizio è stato riavviato.

### Backup e collaudo

Prima della modifica è stato creato un **backup mirato privato Pegasus**, distinto da uno snapshot completo Allsky: pagina PHP, tre moduli Python, unit systemd, copia coerente SQLite e registro delle regolazioni. Il database copiato supera `quick_check`. Archivio e manifest sono conservati su Raspberry e J:, fuori da Git, con checksum verificato dopo il trasferimento. La copia contiene telemetria e audit privati e **non deve essere pubblicata**.

Verifiche completate:

- sintassi PHP valida;
- sei prove del blocco di lettura effettivo: risposte complete da 20, 700.000 e 4.194.304 byte; rifiuto di risposta vuota, senza terminatore e oltre il limite;
- risposta reale del servizio letta completamente e decodificata come JSON valido, circa 645 kB e 1.387 campioni;
- nella sessione amministrativa autenticata, visualizzati e selezionati tutti e quattro i grafici: temperatura/rugiada/margine, umidità, tensione e PWM A/B; legende presenti, registro delle regolazioni caricato e nessun errore o avviso nella console durante il collaudo;
- 49 file di configurazione/codice protetti invariati; esclusi dal confronto i cinque file `*-debug.json` dei moduli, aggiornati normalmente dal runtime;
- PID, contatore riavvii e istante di avvio invariati per acquisizione Allsky, servizio periodico, Pegasus e due servizi meteore;
- uscite e modalità Pegasus invariate tra prima e dopo, registro dei comandi invariato; accessi HTTP senza sessione ancora respinti con 403 per pagina e storico.

Il numero di campioni può cambiare naturalmente mentre scorre la finestra temporale. Non è stato eseguito un test fisico delle fasce o un ripristino integrale. USB, impostazioni fotografiche, maschere, calibrazione e candidati meteore non sono stati modificati.

### Ripristino mirato

Per annullare questa sola correzione, confrontare la pagina corrente con quella salvata nel lotto privato dell’intervento e ripristinare **soltanto `html/pegasus.php`**, dopo verifica di checksum e sintassi PHP. Non ripristinare database, audit, moduli Python, configurazione fotografica o unit; non riavviare Pegasus o Allsky e non applicare potenze alle fasce. Il ritorno alla versione precedente riproduce il limite di lettura e può far ricomparire l’errore dello storico.

Lo snapshot completo pubblico del 7 dicembre rimane una copia storica e **non include questa correzione dell’11 dicembre**. Il nuovo backup è mirato e privato: non è stata prodotta né sostituita una copia pubblica completa.

## Memoria delle fasce e avviso di discrepanza - 17 dicembre 2026

Il 14 dicembre entrambe le uscite sono passate dal 100% a zero dopo una lacuna nella telemetria. La causa resta incerta. Il 17 dicembre, dopo il backup privato su Raspberry e J:, il dispositivo ha confermato A e B al 100% (255/255), con Auto-Dew spento. La fascia Allsky usa A. Il PWM indica la potenza comandata. Per verificare il riscaldamento serve una misura fisica.

Il servizio ricava i valori dall'ultima applicazione confermata nel registro privato persistente. Una richiesta rimasta senza conferma invalida il riferimento. Conservare il registro durante la manutenzione. La pagina confronta le letture con la memoria e segnala in ambra eventuali differenze o memoria assente. Con Auto-Dew attivo confronta solo la modalità.

## Watchdog anticondensa Pegasus - 17 dicembre 2026

Il servizio controlla le uscite circa ogni minuto anche a pagina chiusa. Il controllo continuo sostituisce il recupero singolo all'avvio e copre anche il riavvio autonomo della Powerbox. Il segnale osservato riguarda le uscite azzerate, senza identificare la causa.

1. Servono tre campioni programmati consecutivi con entrambi i PWM a zero, Auto-Dew disattivato sia sul dispositivo sia in memoria e almeno un valore manuale salvato positivo. Errori di lettura interrompono la sequenza.
2. Prima di scrivere il servizio ricontrolla lo stato e la memoria. Ripristina solo i PWM richiesti e verifica la risposta e la successiva lettura, comprese le uscite 12 V e DSLR che restano escluse dai comandi.
3. Ogni nuovo tentativo richiede tre nuovi campioni. Dopo tre tentativi senza conferma il blocco persiste nel registro anche al riavvio. Verificare cablaggio, alimentazione e telemetria, quindi applicare e confermare dalla pagina i valori desiderati per sbloccare. Se un solo canale rimane a zero e l'altro risulta attivo, verificare manualmente.

**Per mantenere entrambe le fasce spente applicare zero su A e B dalla pagina Pegasus.** Un azzeramento esterno con memoria positiva potrebbe essere annullato dal watchdog.

Il pannello mostra stato, ora del controllo, tentativi e ripristini verificati con data dell'ultimo recupero. Le ultime regolazioni riportano tentativi ed esiti. Controllare anche la freschezza della telemetria.

### Collaudo e ripristino

Backup preventivo privato verificato su Raspberry e J:. Simulati recupero al terzo campione, Auto-Dew, azzeramento intenzionale, uscita parzialmente attiva, blocco e sblocco. Sul dispositivo sono stati verificati entrambi i PWM al 100% e il pannello attivo senza spegnere le fasce o riavviare fisicamente la Powerbox. Il processo di acquisizione Allsky ha mantenuto lo stesso avvio.

Per tornare alla versione precedente ripristinare insieme control.py, history.py e pegasus.php dal backup immediatamente precedente al watchdog. Conservare il database e il registro correnti. Verificare la sintassi e riavviare solo dsg-pegasus tenendo conto del precedente recupero singolo all'avvio.
