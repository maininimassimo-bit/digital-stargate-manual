# Checklist per la visita a Manciano

**Rete dell’osservatorio · Riferimento [B2-B1](B2B1.md) e [C01–C04](Cbis.md) · 18 dicembre 2026**

Data __________ Operatore __________ Referente remoto __________ Finestra __________

Le verifiche iniziali possono essere svolte senza scollegare apparati. Le prove con modifiche o interruzioni vanno autorizzate separatamente. Annotare i risultati su una copia privata.

## EAGLE3

**Priorità della visita · [INC-20261222-EAGLE3](../incidents/INC-20261222-EAGLE3.md)** · RDP recuperato il 23 dicembre. Verificare lo stato effettivo all’arrivo. Se è acceso evitare di interromperlo per riprodurre il guasto. Se è spento seguire EAG-01–07 prima di alimentare.

### Diagnosi del 23 dicembre e priorità della visita

- [x] Analizzati cinque minidump del 22 dicembre con debugger Microsoft. Stessa firma NUServer64 in tutti i crash dopo circa 67–70 secondi. Consultati inventari USB, disco, RAM e hotfix. Confermato il quinto crash alle 18:33:50,075 dopo 68,056 s.
- [x] Confermata la catena AAG CloudWatcher → Prolific PL2303GT → porta 4 del Network USB Server → COM1 su EAGLE. Seriale coincidente e acquisizione attiva. Verificati backup dei due pacchetti, firme e appartenenza del driver del bus al catalogo. Ripristino non provato.
- [ ] Preservare MEMORY.DMP se ancora disponibile e verificare la causa della ripartenza spontanea e del calo a 1 W. Usare orari interni e uptime, distinguendo l’ora di scrittura del file.
- [ ] Solo dopo approvazione separata, con console e ripristino disponibili, valutare con il fornitore una prova reversibile sul solo componente interessato. Una variazione alla volta. In caso di perdita di controllo o sicurezza fermarsi e applicare il piano di ripristino.
- [ ] Dopo eventuale correzione controllare assenza di nuovi crash oltre i primi 70 secondi e per almeno 15 minuti presidiati, poi seguire il collaudo completo. Verificare ogni periferica necessaria e i servizi remoti prima della riconsegna.

### AAG CloudWatcher · Prova USB diretta da autorizzare sul posto

[Analisi delle cause](../incidents/Analisi-EAGLE3-20261222.md). Eseguire prima EAG-01 e i controlli preliminari di alimentazione. Non disabilitare il driver di rete per questa prova.

- [ ] **CW-01 · Preparazione.** Portare console locale, backup verificato, installatore compatibile, cavo USB dati della lunghezza necessaria e fermacavi. Verificare distanza, connettori, alimentazione e disponibilità di una porta USB locale stabile. Se il percorso richiede una prolunga non qualificata, rinviare la prova.
- [ ] **CW-02 · Stato sicuro.** Cupola chiusa, montatura parcheggiata, sequenze sospese, protezioni indipendenti operative e presidio locale. Prevedere un intervallo senza dati meteo. Fermarsi se manca una condizione o se il meteo non consente l'intervento.
- [ ] **CW-03 · Riferimento iniziale.** Fotografare etichetta e cablaggio, segnare porta 4 e adattatore. Salvare profili, assegnazioni COM, associazione del client USB, percorso e ora del file meteo. Annotare letture, timeout e stato ASCOM e N.I.N.A. Verificare eventuali altri utilizzatori della seriale.
- [ ] **CW-04 · Passaggio.** Arrestare ordinatamente l'acquisizione CloudWatcher, rilasciare la sola connessione Prolific nel client USB Server e spostare lo stesso adattatore dalla porta 4 alla USB locale verificata. Lasciare invariati RS232, alimentazione, soglie, altri dispositivi e driver. Se richiesto un riavvio o un nuovo driver, fermarsi.
- [ ] **CW-05 · Identità e ripresa.** Verificare seriale, stato PnP e percorso sotto il controller USB locale. Annotare la COM assegnata. Se cambia, selezionarla solo in CloudWatcher senza forzare COM1. Conservare 9600 baud 8N1, ciclo 10 s e timeout 5 s. Riprendere acquisizione e registrazione.
- [ ] **CW-06 · Collaudo.** Verificare più cicli di misure plausibili, file JSON aggiornato, assenza di nuovi timeout e coerenza di ASCOM, SafetyMonitor e N.I.N.A. Con movimenti inibiti e prova autorizzata, sospendere la produzione del dato oltre la soglia configurata, verificare che il dato scaduto impedisca il consenso e ripristinare il flusso. Non forzare SAFE. Se la prova non è conclusiva mantenere sospese le sequenze.
- [ ] **CW-07 · Stabilità.** Controllare RDP, Starlink, RMS, OpenVPN e Allsky. Solo per avvii autorizzati osservare i primi 70 s e almeno altri 15 min, controllare eventi 41, 6008, 1001 e nuovi dump. Registrare orari, esito e durata di osservazione. Richiedere validazione prolungata prima del ritorno non presidiato.
- [ ] **CW-08 · Ripristino se necessario.** Per errori seriali, dati assenti o protezioni incoerenti mantenere la cupola chiusa. Se sicuro, fermare l'acquisizione, riportare il Prolific alla porta 4, ripristinare l'associazione a EAGLE e il profilo COM1 originale, poi ripetere CW-06. In caso di crash o rischio elettrico interrompere le prove e preservare le evidenze. Registrare il rischio residuo del driver originale.

### Prima di alimentare

- [ ] **EAG-01** Registrare operatore, ora CET/UTC, autorizzazione, configurazione iniziale e stato di cupola, montatura e meteo. Impedire avvii di sequenze e movimenti indesiderati con le procedure locali. Mantenere interblocchi, Starlink, RMS, OpenVPN e Allsky disponibili. Se manca uno stato sicuro verificabile, fermarsi e coinvolgere il responsabile.
- [ ] **EAG-02** Portare monitor e adattatore video compatibile, tastiera e mouse cablati, supporto privato per i log, cavo Ethernet, alimentatore compatibile verificato e strumenti per la misura in bassa tensione. Recuperare manuale della revisione installata e schema dei carichi.
- [ ] **EAG-03** Fotografare cablaggi ed etichette. Identificare Tapo, alimentatore, ingresso 12 V e dispositivi condivisi. Verificare assenza di alimentazioni di ritorno. Prima di toccare cablaggi isolare fisicamente le sorgenti secondo manuale. Un LED spento non dimostra l’assenza di tensione.
- [ ] **EAG-04** Verificare connettori, serraggi, ossidazione, umidità, cavi, prese, ventilazione, polvere e ventole. Controllare compatibilità di tensione, polarità, connettore e corrente rispetto al carico totale. Nessuna apertura dell’alimentatore. In caso di danni, odore o surriscaldamento interrompere e affidare al tecnico.
- [ ] **EAG-05** Tracciare il cavo fino al TP-Link. Verificare porta 5 con etichetta e MAC appreso, se disponibile. Annotare velocità e contatori prima della prova senza azzerarli. Identificare il percorso verso il router e distinguere i dispositivi adiacenti.

### Primo avvio presidiato e raccolta

- [ ] **EAG-06** Collegare console locale e supporto di raccolta. Allineare gli orari di osservazione senza correggere gli orologi durante la misura. Predisporre ripresa di monitor, LED e bip. Avviare sonde LAN, VPN, ping e TCP 3389, lettura DHCP, contatori Ethernet e Tapo. Registrare anche le mancate risposte.
- [ ] **EAG-07** Solo con autorizzazione e condizioni sicure, effettuare un avvio controllato. Far misurare da un tecnico la tensione in ingresso a EAGLE3 a riposo e sotto carico con strumenti idonei, annotando minimi e cadute. Non intervenire sul lato rete. Interrompere se si superano i limiti del produttore o scatta una protezione.
- [ ] **EAG-08** Annotare POST, schermate UEFI/BIOS, eventuali codici acustici, temperatura e velocità ventole, presenza disco e memoria. Non aggiornare firmware o salvare modifiche. Correlare il bip al dispositivo che lo emette. Verificare se il problema precede Windows.
- [ ] **EAG-09** Se parte Windows, esportare subito Sistema e Applicazione in EVTX dal Visualizzatore eventi su supporto privato, includendo il 22 dicembre e gli avvii recenti se ancora disponibili. Registrare ultimo avvio, uptime, fuso, cronologia affidabilità, log EAGLE3 Manager, attività pianificate, UPS e automazioni. Conservare eventuali minidump e schermate di errore. Verificare leggibilità, data e hash delle copie senza cancellare i registri.
- [ ] **EAG-10** Confrontare eventi User32 1074, Kernel-Power 41/42/109, EventLog 6005/6006/6008, BugCheck 1001, WHEA, disco, NTFS, controller storage, scheda di rete e avvisi termici. Leggere origine, testo e ordine temporale. Separare i tagli manuali documentati dagli arresti spontanei.
- [ ] **EAG-11** Al primo blocco verificare da console se orologio, tastiera e interfaccia rispondono. Confrontare ping locale e remoto, link, traffico, DHCP, uptime e assorbimento. Osservare in particolare i primi 60 s dal lease e i successivi 7 min. In condizioni sicure proseguire per almeno 15 min dopo l’anomalia. Evitare riaccensioni ripetute.

### Isolamento e riconsegna

- [ ] **EAG-12** Se emergono errori disco o dati a rischio, salvaguardare prima dati e configurazione. Verificare SMART, spazio libero, eventi I/O e integrità del filesystem in sola lettura. Rimandare riparazioni, reinstallazioni e test intensivi fino al backup verificato.
- [ ] **EAG-13** Verificare memoria con diagnostica dedicata e raffreddamento sotto carico graduale solo dopo stabilizzazione dell’alimentazione. Per prove comparative autorizzate usare una sorgente nota compatibile e configurazione minima. A sistema disalimentato isolare solo periferiche non essenziali, poi reintrodurle una per volta annotando carico, porte USB e uscite 12 V.
- [ ] **EAG-14** Esaminare risparmio energetico, sospensione, timer, watchdog, comportamento dopo ritorno alimentazione, software all’avvio e attività di arresto. Se la console resta attiva, verificare driver Ethernet, IP duplicati, lease, cavo e servizi RDP. Se necessario confrontare avvio normale e modalità provvisoria con accesso locale e piano di rientro. Nessuna modifica persistente senza approvazione.
- [ ] **EAG-15** Collaudo proposto dopo correzione autorizzata: almeno 30 min stabili con carico rappresentativo e operatore presente. Verificare uptime crescente, assenza di nuovi errori critici, tensione e temperature nei limiti, console e RDP utilizzabili, rete e servizi esterni continui. Provare acquisizione controllata senza movimenti automatici. Documentare stato finale e ripristino delle sole funzioni autorizzate.
- [ ] **EAG-16** Se il guasto ricorre, interrompere le prove, mettere in sicurezza, lasciare l’incidente aperto e preparare il dossier per assistenza. Chiudere solo dopo validazione del responsabile, allegando sintesi anonimizzata, causa o limiti residui, correzione e collaudo.

**Scheda da ripetere per ogni misura**

- Ora e fase della prova __________ Azione __________
- Tensione in ingresso __________ Potenza alla presa __________ Temperatura __________
- LED __________ Bip __________ Risposta della console __________
- DHCP __________ Link Ethernet __________ Ping __________ RDP __________
- Tempo di attività __________ Eventi rilevati __________ Esito __________

Responsabile __________ Evidenze private __________ Esito __________ Prossima decisione __________

## I20 e I21 · Verifiche del 23 dicembre 2026

- [x] Verificate le ricevute H18 e F-B e chiusa la finestra passiva di 48 ore. Copertura e lacune nel [verbale](HA.md).
- [ ] Allineare gli orologi delle fonti e registrare WAN, SIM, uptime e stato del PC per ogni anomalia. Correlare il rientro del 22 alle 15:30 con il periodo di fatturazione e il consumo dell’operatore, senza azzerare i contatori.

## K-A · Controlli aggiornati al 21 dicembre 2026, sera

Il rinnovo del PC è concluso. Le indicazioni J-B che lo davano in scadenza sono superate. [Verbale, diagnosi J10 e recupero](HA.md).

- [ ] Prima di interventi sull’alimentazione preservare gli eventi UPS e delle prese del 21 dicembre fra 15:40 e 15:55. Identificare i dispositivi USB, controllare gli orologi, verificare alimentatori e comandi condivisi con il Pi. Confrontare anche il 18 e il 19. Correlare la modifica SMS delle 15:44:23 con rientro WAN, orologio e operazioni precedenti al riavvio.
- [ ] Al primo avvio presidiato conservare i log prima della sincronizzazione dell’ora. Controllare subito le due regole SMS, l’assenza di email e l’impronta E02. Ripetere dopo 5 e 15 minuti. Se il file cambia annotare ora, processo ed evento prima di ripristinare.
- [ ] Verificare al primo cambio reale la ricezione di un solo SMS per direzione. Controllare separatamente il cambio WAN. Interrompere il collaudo se manca un accesso alternativo.
- [ ] Dal PC con il profilo 2029 verificare rotte e risposta della pagina interna. Dall’esterno controllare HTTPS e JPEG recente. Verificare che il client utente e il dispositivo siano presenti nell’hub.
- [ ] Verificare la risposta del fornitore su provisioning e CA del servizio legacy. Lasciare inalterati i due tunnel attivi e il servizio ausiliario fino alla definizione dell’intervento.
- [ ] Verificare il recupero isolato con chiave separata e le condizioni di attivazione K-A3 prima di considerare disponibile una copia esterna.

## J-B · Verifiche dopo il rinnovo del 21 dicembre 2026

Il certificato del dispositivo è stato rinnovato fino al 25 marzo 2029. Le voci J-A e I-C relative al rinnovo del router sono storiche. Consultare il [verbale J-B](HA.md).

- [ ] Gestire **prima della scadenza** il client utente rimasto a 21 giorni il 21 dicembre, senza attendere la visita. Verificare un percorso alternativo e la nuova configurazione del PC.
- [ ] Distinguere la sessione attiva dell’hub dal traffico applicativo. Verificare dal client autorizzato una destinazione interna attesa e il ritorno. Controllare separatamente Allsky e un JPEG nuovo.
- [ ] Conservare i log del servizio ausiliario. Verificare con Teltonika il file di autenticazione e la CA legacy. Nessuna disattivazione prevista.
- [ ] Prima e dopo il prossimo avvio presidiato verificare due SMS e zero email, impronta E02 e persistenza a 5 e 15 minuti. Conservare subito le evidenze in caso di riscrittura.
- [ ] Al primo cambio SIM effettivo controllare evento, ricezione SMS, assenza di duplicati e rientro. Non provocare failover fuori dalla finestra presidiata.
- [ ] Usare per il recupero la copia verificata successiva a rinnovo e ripristino SMS. Verificare anche la scadenza dal dispositivo dopo ogni ripristino.

## J-A · Priorità del 21 dicembre 2026

- [ ] Prima dell’11 gennaio 2027 alle 19:55 CET verificare i certificati client RMS e OpenVPN, assegnare il rinnovo e provare l’accesso alternativo. Controllare se la CA scaduta è usata.
- [ ] Conservare log UPS, prese, Pi e router intorno alle 13:52 del 18 e alle 21:23 del 19 dicembre. Identificare i dispositivi USB e sincronizzare gli orari delle evidenze.
- [ ] Prima di riavviare acquisire log e backup. Verificare SMS ed email subito, dopo 5 e 15 minuti e dopo avvio presidiato. Nessun invio di prova senza autorizzazione.
- [ ] Associare i due tunnel alle applicazioni. Verificare risposta e ritorno su ciascun percorso, separando gli errori di autenticazione dal traffico delle sessioni già attive.
- [ ] In una prova autorizzata confrontare due ping indipendenti vincolati a `eth1` e annotare separatamente HTTPS esterno dal PC. Ripetere le misure LTE in fasce equivalenti. Distinguere cambio SIM e cambio WAN.
- [ ] Verificare il recupero remoto di un archivio cifrato. Provare osservatore con PC assente e confrontare API con browser. Registrare esiti e intervalli non osservati nel [verbale](HA.md).

## I-C · Aggiornamento del 21 dicembre 2026

Consultare la [diagnostica I19 e I22 e le prove I23–I25](HA.md). Le attività di modifica richiedono autorizzazione separata.

- [ ] **Prima della scadenza VPN.** Il 21 dicembre RMS indicava 22 giorni residui per i due client. Confermare date effettive, referente e finestra presidiata. Verificare un accesso alternativo prima del rinnovo. Non attendere la visita se successiva alla scadenza.
- [ ] Distinguere il profilo di autenticazione in errore dalle due interfacce presenti. Confermare con Teltonika il provisioning previsto. Annotare i contatori prima e dopo una richiesta autorizzata per tunnel e verificare la rotta di ritorno.
- [ ] Preservare log e backup prima di riavviare. Confrontare orologio, dimensione e impronta delle regole SMS con gli eventi di avvio. Il controllo checksv esaminato non spiega la riscrittura.
- [ ] Scaricare una versione cifrata dalla replica indipendente e provarne il recupero isolato con chiave separata. Provare una ricevuta mancante e il rientro dal punto di osservazione esterno.
- [ ] Confrontare stato, WAN, aggiornamento e uptime dell'API con la pagina RMS. Verificare scadenza e revocabilità dell'accesso. Non annotare segreti o identificativi nella copia pubblica.

## I-A e I-B · Aggiornamento del 20 dicembre 2026

**Avvisi SMS assenti dopo il riavvio del 19 dicembre.** La verifica iniziale delle 16:12 è superata. Leggere il [verbale I-A, I-B e progetto I-C](HA.md) e il [riscontro SMS](TerB.md) prima delle prove.

- [ ] Prima di staccare cavi preservare i log di Pi, router, UPS, prese e Starlink del 18 dicembre 13:49–13:55 e del 19 dicembre 21:19–21:31 CET. Sincronizzare gli orologi dopo aver annotato gli scarti. Associare i dispositivi TecnoManager alle utenze e ricostruire il percorso di alimentazione comune.
- [ ] Annotare tensione e stato degli alimentatori, eventuali comandi programmati e allarmi UPS. Verificare la sequenza di avvio dei servizi e dei profili che gestiscono Events Reporting. Conservare log, impronte e backup prima di interventi.
- [ ] Verificare in dashboard età delle fonti, ultimo rapporto H18, integrità H19 e ricevute F-B, G03, H14 e Allsky. Documentare separatamente dati assenti e anomalie. Confrontare i consumi SIM2 dal 4 con il portale ho.
- [ ] Identificare i due tunnel per nome e destinazione, verificare RX e TX durante una richiesta autorizzata. Registrare anche la risposta applicativa. Non disattivare il percorso principale.
- [ ] Solo con autorizzazione e accesso alternativo collaudare un cambio alla volta. Annotare Starlink, RMS, OpenVPN e Allsky prima e dopo. Ricontrollare le regole SMS all'avvio, dopo 5 e 15 minuti e alla prima commutazione reale. In caso di perdita preservare le evidenze e sospendere le prove.

## H-D · Raccolta delle evidenze mancanti

- [ ] Prima delle prove sincronizzare gli orologi e verificare che H13 mostri sonda e immagine recenti. Annotare l’ultimo CSV RMS separatamente.
- [ ] Recuperare lo storico Starlink del 19 dicembre dalle 15:09 alle 15:14 CET. Confrontare passaggio mobile di 56 s e i due timeout HTTPS successivi.
- [ ] Nella sola prova presidiata già autorizzata campionare ogni 5–10 s uscita WAN, due bersagli indipendenti, stato dei due tunnel, contatori RX/TX e JPEG. Misurare i tempi di recupero separati. Fermarsi in caso di perdita del controllo.
- [ ] Confrontare gli esiti della sonda SIM con registrazione e radio allo stesso istante. Annotare se il cambio è per dati, quota o timeout.
- [ ] Identificare filesystem e capacità totale del Pi. Confrontare i GiB liberi su sette giorni e verificare la conservazione delle immagini.
- [ ] Controllare ultimo esito H19 e rapporto H18, distinguere intervalli privi di campioni da guasti accertati. Nessun token API o modifica delle sonde durante la visita.

## H-A · Verifiche da completare e consegne per la visita

[Misure e criteri H-A / progetto H-B](HA.md). Annotare data, ora CET, fonte, esito e responsabile per ogni voce.

- [x] **[H01 · 23 dicembre 2026](HA.md#h01-raccolta-locale).** Dopo l’avvio ordinario del PC del 22 dicembre, verificati raccolta su J, due nuovi campioni validi, esito zero, dashboard, SQLite, chiave separata su H e ricevute automatiche delle finestre 08:15 e 08:37. Copie precedenti conservate. Restano separati i controlli sulle regole SMS e sul limite della seconda SIM.
- [ ] Chiudere le 24 ore SMS dal 20 dicembre alle 16:12 con elenco delle lacune. Verificare due azioni SMS e nessuna email di commutazione.
- [ ] Con RMS autenticato rilevare WAN, ping Starlink, stato RMS e due letture RX/TX di entrambi i tunnel. Confermare nuovo JPEG esterno e orario della sonda.
- [ ] Prima di togliere alimentazione associare fisicamente UPS e prese, salvare registri del 18 dicembre 13:49–13:55 e annotare scarto degli orologi.
- [ ] Confrontare rinnovo, quota e residuo ho. con i giorni disponibili. Al prossimo cambio registrare causale testuale, segnale e WAN. Nessun azzeramento.
- [ ] Ripetere campioni LTE comparabili per entrambe le SIM. Evitare decisioni di priorità basate sulle sole mediane storiche.
- [ ] Identificare destinazione fuori macchina e ambiente isolato per la prova di recupero. Non attivare H-B durante la ricognizione.

## [F-B · Prima di riavviare o scollegare apparati](FB.md)

- [ ] **FB04.** Preservare i registri del Pi, UPS e prese delle 13.49–13.55 CET del 18 dicembre. Confrontare avvio router 13.51.50 e avvio stimato Pi circa 13.52. Verificare alimentazioni e comandi condivisi.
- [ ] **FB01.** Confrontare il piano privato con rotte VPN per host, riferimenti GPS, firewall e client spenti. Non rinumerare durante questa verifica.
- [ ] **FB02 e FB07.** Confrontare orologio PC, timestamp del JPEG e dati Pi. Verificare ripresa dopo sospensione della sonda e marcatura dei campioni scaduti.
- [ ] **FB03 e FB06.** Controllare primo ciclo automatico, data della copia cifrata e impronta delle regole. Confermare disponibilità di una replica fuori macchina.
- [ ] **FB04.** Verificare supporto, scritture, carico e cadenza immagini prima di abilitare Syslog. Serve una destinazione indipendente.
- [ ] **FB05 e FB08.** Durante la sola prova LTE autorizzata ripetere DNS A e AAAA con pari timeout, controllare percorso di uscita e confrontare telemetria RMS e campione locale.

## Priorità dopo la [diagnostica ter-A](TerA.md)

- [ ] **[E01–E03](TerB.md).** Due regole SMS ripristinate di nuovo il 19 dicembre e verificate alle 16.12. Confrontare il residuo ho. e il ciclo dal 4 con il traffico locale SIM2. Durante la prova presidiata con accesso alternativo, annotare il valore WebUI mentre SIM2 è attiva e dopo il rientro registrare la causale. G01–G04. Confrontare data di rinnovo, quota e residuo ho. con i giorni coperti nella dashboard. Annotare orario, SIM attiva, consumo locale, WAN e causale al rientro. Distinguere dati assenti da consumo zero. Non azzerare né cambiare soglie. Conservare i contatori e confrontare le regole prima e dopo il rientro dalla WAN mobile durante la prova presidiata. Rileggere all’avvio presidiato e dopo 5 e 15 minuti. Conservare log e backup se scompaiono. Verificare regole e contatori prima delle prove SIM. Senza presidio alternativo rinviare la prova. Non ripristinare integralmente gli archivi del pomeriggio per recuperare gli SMS.
- [ ] **D04–D05.** Confrontare UPS, alimentazione, watchdog e log intorno alle 13.52 CET del 18 dicembre. Registrare la causa solo se documentata.
- [ ] **D01–D07.** Provare nuova sessione RMS e accesso cablato, controllare memoria e ritentativi prima di qualsiasi intervento VPN.
- [ ] **D06–D08.** Identificare gestore del dominio e resolver, verificare sorgente e offset NTP dei PC di acquisizione.
- [ ] **D09–D10.** Verificare codice 7V sull’etichetta. Escludere RutOS 7, controllare disponibilità di ricambio e copia separata della chiave.

## [Watchdog, UPS e accesso remoto](E05.md)

- [ ] **E05.1.** Confrontare log web, DNS e WAN dalle 12.35 alle 13.55 CET del 18 dicembre. Non limitarsi agli ultimi cinque minuti.
- [ ] **E05.2.** Su banco provare guasto del solo sito, DNS, singola WAN e doppio guasto. Verificare che un guasto parziale non provochi riavvii.
- [ ] **E05.3.** Identificare UPS e agente TecnoManager con seriale privato. Tracciare le prese di RUT955, switch e Starlink. Confrontare eventi e orologi senza distacchi.
- [ ] **E05.4.** Individuare ricevitore separato e verificarne alimentazione, spazio e accessi. Su banco controllare perdita e ripresa dei log.
- [ ] **E04.** Provare login amministrativo locale e percorso alternativo. Accertare con il produttore il ruolo del profilo legacy prima di intervenire.

## [Monitoraggio F-A](FA.md)

- [ ] **F08 e F09.** Verificare sovrapposizione WAN/LAN, indirizzi statici anche ad apparati spenti, client generico e prenotazione USB. Nessuna rinumerazione senza accesso locale e piano di rientro.
- [ ] **F01 e F07.** Controllare disco, carico e cadenza Allsky diurna e notturna prima di scegliere il ricevitore Syslog.
- [ ] **F02 e F05.** Da rete esterna confrontare applicazione e acquisizione locale. Esportare statistiche Starlink con orari, ostruzioni e aggiornamenti.
- [ ] **F04 e F11.** Confrontare contatori di ciascuna SIM con il periodo di fatturazione e verificare deduplicazione al cambio autorizzato.
- [ ] **F06 e F10.** Annotare esito del chiarimento Teltonika e correlare UPS, uptime e ora degli altri apparati.
- [ ] **F12 e F13.** Provare lettura della replica separata e verificare la data dei dati sul cruscotto.
- [ ] **F14.** Confrontare sette giorni RMS e misure sul posto. Distinguere 320080 e 320310 per SINR, upload e stabilità.

## 1 · Preparazione e sicurezza

- [ ] Portare PC con Ethernet e adattatore, cavi di scorta, smartphone su rete indipendente, etichette, inventario privato e certificato pubblico verificato.
- [ ] Verificare disponibilità di backup cifrato recente, strumento di recupero e chiave separata. Provare la lettura prima della partenza.
- [ ] Confermare con il responsabile la finestra, l’assenza di acquisizioni e la disponibilità dei comandi locali della cupola. Verificare gli interblocchi secondo la procedura del sito.
- [ ] Fotografare privatamente ed etichettare alimentazione, UPS, WAN Starlink, LAN, GPS e connettori cellulari. Non scambiare le prese.
- [ ] Verificare accesso cablato e contatto telefonico esterno. Senza gestione locale funzionante sospendere i test invasivi.

## 2 · Diagnostica prioritaria senza disconnessioni

- [ ] **E03.** Verificare solo due azioni SMS, nessuna email e nessuna azione RMS per il cambio SIM. Annotare ultimo evento e contatori (riferimento 4/10 e 3/10). Al prossimo switch controllato distinguere ora del cambio, avviso e recapito. Verificare un solo SMS per direzione e assenza di email e ritentativi persistenti per almeno 15 min. Non azzerare i contatori.
- [ ] **C02.** Distinguere il profilo di autenticazione ausiliario dai due tunnel attivi. Registrare errori in 10 minuti e verificare accesso RMS alternativo. Chiarire con Teltonika se il profilo è ancora richiesto. Evitare riavvii globali della VPN.
- [ ] **C03.** Annotare satelliti in vista GSV e utilizzati GGA, GSA e RMC per 15 min. Verificare privatamente che data e posizione siano plausibili. Controllare cavo, connettori, adattatori, percorso e presa GNSS. Non intervenire in quota senza personale attrezzato.
- [ ] **B11.** Confrontare impronta del certificato LAN con il riferimento custodito, provare login HTTPS, RMS alternativo e client HTTP periodici. Rinviare redirect se un client dipende da HTTP o manca il recupero.
- [ ] **B13.** Associare ai tre client apparato, alimentazione, ruolo, SSID e dipendenze. Identificare prima il dispositivo generico. Non togliere alimentazione alla presa per identificarla.

## 3 · Solo per le prove autorizzate

- [ ] **C05.** A impianto in sicurezza confrontare antenna esterna attuale e antenna GNSS compatibile nota, a cielo libero senza prolunghe. Se entrambe falliscono, documentare i risultati per assistenza. Se il modem ha fix e la WebUI no, isolare il problema di lettura.

- [ ] **B14.** Censire anche dispositivi spenti. Provare WPA2-AES su un AP alla volta con PC cablato. Ripristinare la cifratura precedente se manca un apparato necessario.
- [ ] **B15.** Da smartphone Guest verificare DHCP, DNS e Internet, poi blocco verso LAN, router e altri ospiti. Se un servizio operativo dipende dalla rete Guest ripristinare la configurazione precedente.
- [ ] **B16.** Prima misurare lo stato normale. Solo con LTE pronta e operatore presente scollegare il solo collegamento WAN dati individuato. Cronometrare uscita mobile, RMS, OpenVPN e nuovo JPEG. Ricollegare subito in caso di regressione.
- [ ] **B17.** Provare separatamente Iliad e ho. prima con Starlink disponibile. Solo in sessione dedicata verificare la doppia commutazione automatica e il rientro dopo almeno 30 minuti. Verificare SMS e ripresa del traffico, senza ripetizioni inutili.
- [ ] **B18–B19.** Riprodurre guasti multipli e recupero watchdog su banco isolato. Usare solo hardware di riserva compatibile per il ripristino. Evitare identità RMS o VPN duplicate.
- [ ] **C04 / B20.** Rilevare la posizione iniziale e provare 153°, 156°, 160°, 164°, 169° e 170° veri. Attendere almeno 3 minuti per direzione. Annotare SIM, ECI, banda, PCI, RSRP, RSRQ, SINR, RTT, perdita e upload. Ripetere nelle due fasce, affinare di 2° e confrontare con l’assetto originale. Evitare blocchi di banda.

## 4 · Verifica dopo ogni singolo intervento

| Ora e azione | WAN prevista e ping | RMS aggiornato | Due tunnel e traffico | Allsky TLS, pagina e JPEG nuovo | Automazione locale | Esito |
|---|---|---|---|---|---|---|
| Iniziale | | | | | | |
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| Finale | | | | | | |

**Fermarsi** in caso di perdita del controllo locale, interblocchi incerti, mancato recupero della gestione alternativa, isolamento errato o servizio critico indisponibile. Ripristinare il cablaggio Starlink e l’ultima modifica nota. Verificare i servizi prima di riprendere.

- [ ] Confermare Starlink primaria, SIM1 pronta, assenza di switch ciclici, tunnel e nuovo fotogramma dall’esterno. Dopo il rientro osservare almeno 30 minuti.
- [ ] Controllare dispositivi critici, chiusura sessioni di manutenzione e backup finale. Registrare anomalie aperte, responsabile e data di riesame.

Esito __________ Note ____________________________________ Firma __________
