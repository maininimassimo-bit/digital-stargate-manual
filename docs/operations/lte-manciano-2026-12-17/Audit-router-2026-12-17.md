# Audit operativo del router RUT955 e prova Dual SIM

**DSG-OPS-LTE-20261217, aggiornamento v1.4 | 17 dicembre 2026, Europe/Rome**

## Rinnovo HTTPS e revisione L2TP del 17 dicembre 2026

**Stato alle 23:37 CET.** Il certificato locale della WebUI è stato sostituito con un certificato server autofirmato RSA 2048/SHA-256 e una nuova chiave. Scade il 17 dicembre 2027 alle 22:35:45 UTC. Programmare il prossimo rinnovo entro novembre 2027. Restano invariati il redirect HTTP e il certificato pubblico Allsky. La fiducia sui client non è automatica. Confrontare l’impronta SHA-256 con la copia pubblica custodita dall’amministratore prima di accettare il certificato.

Il primo tentativo ha superato il tempo di risposta RMS. La rilettura ha confermato il cambio, ma la verifica indipendente ha rilevato un’estensione duplicata. Il certificato è stato riemesso con profilo esplicito e la stessa nuova chiave. Usare solo il backup finale per recuperare lo stato aggiornato.

| Controllo | Esito |
| --- | --- |
| Prima emissione | Alle 23:31 e 23:32 RMS ha eseguito i controlli, Starlink ha risposto a 2 sonde su 2 per campione e i processi OpenVPN sono rimasti invariati. Pagina e immagine Allsky hanno risposto HTTP 200. |
| Emissione definitiva | Alle 23:35:49 e 23:36:39 RMS operativo, WAN cablata con 2 risposte su 2 per campione, stessi processi OpenVPN e traffico crescente sul tunnel. Alle 23:37:33 pagina e JPEG Allsky con HTTP 200 e immagine delle 23:37:22. Nessuna interruzione rilevata nei campioni. |
| WebUI | Verifica locale con fiducia esplicita nel certificato finale, controllo dell’indirizzo IP e risposta HTTP 200 su TLS. Verificate firma, estensioni, impronta e corrispondenza della chiave nella copia finale. Nessuna prova da un browser sulla LAN. |
| L2TP | Servizio mantenuto su indicazione del responsabile. Nessuna sessione PPP o traffico in ingresso rilevato nel campione iniziale. Il campione non dimostra inutilizzo. Nessun test di accesso esterno. Configurazione e firewall invariati. |
| Backup | Copie RMS delle 23:26 e 23:36, con archivi locali cifrati verificati. Su 192 percorsi distinti differiscono soltanto certificato, chiave e database delle metriche. Per il ripristino recuperare insieme certificato e chiave della stessa versione, riavviare solo la WebUI e ripetere i controlli. La coppia precedente al rinnovo contiene un certificato scaduto. |

## Fase B2-A — 17 dicembre 2026

**Esito delle 22:17 CET.** Disabilitata una sola eccezione WAN in ingresso per un server VPN senza listener locale. I due contatori TCP e UDP erano a zero. I profili in uso lavorano come client. Dopo il caricamento del firewall entrambe le autorizzazioni erano assenti dalle regole attive. Conservata l’eccezione associata a un servizio in ascolto, da riesaminare con il responsabile del servizio.

| Verifica | Evidenza e decisione |
| --- | --- |
| B04.1 · Inoltri | La prima regola HTTP prevale sulla seconda dalla WAN. Solo la seconda genera anche regole di riflessione dalla LAN. I contatori nulli non escludono usi occasionali. Conservate entrambe fino a prova locale. Il contatore dell’inoltro VPN dedicato ad Allsky cresceva già prima della modifica. |
| B04.3 · Amministrazione | Il certificato presentato dal router risulta scaduto. Rinviato il redirect obbligatorio fino al rinnovo, alla verifica dei client e alla prova di accesso alternativo. Il certificato pubblico Allsky è distinto. |
| B05 · Censimento | Tre stazioni sul primo AP, tutte con lease DHCP, nessuna sul secondo nei campioni. Associare le stazioni agli apparati sul posto prima di cambiare cifratura o isolamento. |
| B06 · Recupero | Due esecuzioni Wget riuscite alle 22:10 e 22:15. Lo script controlla un file non vuoto. Dopo il primo errore riprova subito, poi attende cinque minuti prima di valutare ciascuna ripetizione. Con 15 tentativi totali si stimano 14 attese, circa 70 minuti più i tempi delle richieste. Stima da codice, senza guasto provocato. |

**Continuità.** Alle 22:16:41, 22:17:05 e 22:17:32 Starlink ha risposto a 2 sonde su 2 per campione. RMS ha eseguito i comandi e confermato la WAN cablata. I due processi OpenVPN hanno mantenuto gli stessi PID. Dopo il caricamento sono cresciuti i byte ricevuti dal tunnel e il contatore di inoltro VPN. Alle 22:17:16 pagina e JPEG Allsky hanno risposto HTTP 200 con TLS verificato e immagine valida aggiornata alle 22:17:14. Nessuna interruzione osservata nei campioni.

**Ripristino.** I backup RMS delle 22:12 e 22:17 sono conservati anche in copie locali cifrate e verificate con SHA-256 e lettura degli archivi. Su 192 percorsi di file distinti sono cambiati il database delle metriche e un solo flag nel firewall. Per tornare allo stato precedente ripristinare il flag originale della singola eccezione dal backup iniziale, ricaricare il firewall e ripetere i quattro controlli. Nessun ripristino integrale in produzione.

**Progetto B2-B.** Il firmware prevede il riavvio del modem come alternativa al riavvio del router. Il profilo Wget osservato seleziona una sola azione. Non realizza da solo il recupero progressivo. In prova presidiata distinguere un singolo host irraggiungibile dalla perdita di entrambe le WAN, lasciare completare il failover, recuperare il modem solo se LTE è guasto e rivalutare entrambe le linee prima di un eventuale riavvio completo. Impedire cicli di riavvio e non sovrapporre watchdog. Nessuna modifica a Wi-Fi, watchdog, SIM o tunnel in B2-A.

## Fase B1 — Verifiche del 17 dicembre 2026

**Stato operativo dopo il pacchetto A.** Questa sezione aggiorna i valori storici riportati più avanti. B04, B05 e B06 restano esclusi.

| Ora locale | Intervento | Riscontro |
| --- | --- | --- |
| 20:37 | Verifica iniziale | WAN cablata, RMS connesso, SIM1 pronta e OpenVPN connesso. |
| 20:45 | B01 · Monitor WAN | Timeout ICMP da 1 a 2 s su Starlink e LTE. Intervalli 10 e 5 s e soglie 3/3 invariati. Conservata la destinazione originale perché manca conferma del comportamento con risposte discordanti. |
| 20:51 | B03 · SMS | 10 SMS per mese su ciascuna SIM dal giorno 1, dopo conferma delle offerte. Commutazione per limite SMS disattivata. Nessun SMS di prova inviato. |
| 20:53 | B03 · Eventi | Rimosse 589 copie esatte di regole complete di invio RMS per cambio SIM. Restano 176 sezioni RMS, 43 senza azione e 2 SMS. |
| 20:57–20:59 | B02 · Verifica cellulare | ICMP echo verso 1.1.1.1 vincolato a wwan0 per entrambe le SIM, timeout 2 s. Sul profilo attivo Iliad osservate 3 richieste e 3 risposte LTE e zero pacchetti della prova su Ethernet. Confermati controllo 60 s e rientro 30 min con incremento 30 min. |

### Continuità dei servizi

Il primo tentativo WebUI ha perso il collegamento. La lettura SSH ha mostrato ancora 1 s. Dopo il salvataggio effettivo e la ricarica del monitor, la console SSH si è chiusa. RMS ha confermato una richiesta di aggiornamento alle 20:45:46. L’archivio successivo a B01 differiva dal precedente solo nel file multiwan. Il seguito è stato eseguito dal portale RMS.

Il controllo di Starlink ha usato la rotta primaria cablata e ping vincolati all’interfaccia. Dopo le modifiche sono stati controllati lo stato RMS, i processi OpenVPN e il servizio Allsky pubblicato via VPN. Dopo i limiti SMS e la bonifica i ping sono riusciti in entrambi i casi (2 su 2), i processi VPN sono rimasti invariati e i contatori del tunnel sono aumentati. Le letture HTTPS hanno verificato la pagina e l’integrità dei JPEG. Fra le 20:38:39 e le 21:00:20, 126 campioni hanno restituito HTTP 200 per pagina e immagine, con 22 impronte JPEG differenti.

Durante la prima prova B02 il controllo prudenziale ha ripristinato LCP perché il file della cattura cablata conteneva una riga anche in assenza di pacchetti. Il conteggio diretto ha mostrato 3 richieste e 3 risposte sul modem e nessun pacchetto sulla WAN cablata. La prova è stata ripetuta usando i contatori di cattura.

La prova non ha interrotto deliberatamente Starlink e non ha forzato un cambio SIM. I campioni non escludono brevi interruzioni tra due letture. Restano da collaudare la SIM secondaria in esercizio e il failover reale.

### B07 · Recupero e verifiche

Copie AES-256-GCM su disco diverso dal sistema, con chiave separata su un terzo disco ad accesso ristretto. Verificati decifratura indipendente da DPAPI, SHA-256, integrità gzip e lettura tar. Le quattro copie verificate coprono il prima e dopo DDNS, B01 e la configurazione B1 finale. Il confronto fra la copia successiva al DDNS e quella finale mostra modifiche solo a multiwan, sim_switch ed events_reporting. I dischi sono nello stesso PC. Restano da qualificare la custodia fuori sede e il ripristino su hardware isolato.

La bonifica B03 è stata provata su copia, ripetuta senza ulteriori variazioni e subordinata alla corrispondenza SHA-256 dei file di origine e destinazione. Il router ha riletto 221 sezioni UCI. Conservare le regole incomplete fino a quando ne sarà chiarita la provenienza. Monitorare eventuali rigenerazioni.

Per annullare una singola modifica recuperare solo la configurazione interessata dal backup precedente, confrontare con lo stato in esercizio e verificare WAN, RMS, OpenVPN e Allsky dopo ogni salvataggio. I valori iniziali erano timeout 1 s, LCP echo, 2 SMS al mese su SIM1 e limite disattivato su SIM2. Ripristinare gli eventi solo se necessario, perché la copia iniziale contiene i duplicati.

## Pacchetto A — Verifica operativa del 17 dicembre 2026, dalle 20:02

La verifica integra il rilievo delle 19:20. Sono state confrontate la WebUI legacy, le informazioni RMS, la configurazione esportata e le risposte DNS pubbliche. Il PDF v1.1 documenta lo stato precedente. Il piano seguente conserva la proposta originaria. Per lo stato eseguito consultare la fase B1 in apertura.

### Backup e continuità

- **A01 · Copia preventiva.** Esportazione della configurazione alle 20:02, 609.778 byte, 192 file regolari, 87 file sotto la cartella di configurazione. Verificati integrità gzip, lettura dell’archivio e confronto SHA-256 dopo cifratura e decifratura con Windows DPAPI. La copia locale è vincolata al profilo Windows. La prova di ripristino su hardware compatibile resta da eseguire. L’archivio contiene segreti e resta fuori dal repository.
- **A08 · RMS.** Pianificazione giornaliera attiva per il dispositivo. Cinque copie periodiche visibili dal 13 al 17 dicembre inclusi. Il controllo riguarda elenco e date. Non è stato eseguito un ripristino da RMS.
- **A07 · Recupero automatico.** Ping Reboot e Periodic Reboot disattivati. Wget Reboot attivo verso un singolo host esterno, azione Reboot, intervallo 5 minuti, timeout 5 secondi, 15 tentativi. Verificare in ambiente controllato la condizione effettiva di intervento e l’interazione con i timer LTE prima di introdurre ulteriori riavvii.

### DNS e connettività

**A02 · DDNS.** Il client restituisce N/A. Il nome configurato restituisce NXDOMAIN dal resolver locale, da Google Public DNS e da Cloudflare. Risolvono il dominio superiore e il servizio di rilevamento dell’IP. Il router utilizza HTTPS per gli aggiornamenti, HTTP per rilevare l’IP pubblico, controllo ogni 10 minuti e aggiornamento forzato ogni 72 ore. Il precedente log indica tentativi ogni 60 secondi in errore. Nell’archivio il nome compare solo nel file DDNS. Eventuali dipendenze esterne e la titolarità presso il provider non sono verificabili dal backup. [Gestione host DynDNS.it](https://blog.dyndns.it/info/come-configurare-il-ddns/).

**Esito A02.** Su indicazione del proprietario, disabilitato il solo client DDNS dismesso e conservato il profilo. La pagina Services ha confermato DDNS disattivato e client OpenVPN abilitati. La copia delle 20:02 precede questa modifica. Per annullarla riabilitare il solo profilo dopo aver verificato il record presso il provider.

**Dipendenza Allsky.** Il [capitolo 22](../../chapters/22-inventario-asset-management.md) e il [capitolo 27, §27.15](../../chapters/27-sistema-allsky.md) identificano un altro nome pubblico, con IPStatico PRO condiviso, client OpenVPN e inoltro dedicato dalla VPN. L’unico profilo DDNS esportato punta al nome dismesso. Dopo la modifica, la [pagina Allsky](https://digitalstargate.freeddns.it:23232/allsky/) e il JPEG corrente hanno risposto HTTP 200 con verifica TLS attiva. Alle 20:11:55 locali il JPEG era valido, 1936 × 1096, con ultima modifica alle 20:11:31. Un secondo JPEG, modificato alle 20:12:32, ha contenuto e hash diversi. Il test copre il servizio in esercizio. Resta da provare il cambio WAN. Preservare il tunnel e l’inoltro VPN in B04.

**Confronto delle copie.** Fra i file di configurazione esportati prima e dopo sono cambiati soltanto il flag di abilitazione DDNS e la protezione DNS rebinding di dnsmasq, riattivata automaticamente dalla WebUI. Verificare in LAN eventuali nomi pubblici che restituiscono indirizzi privati. Nessuna variazione nei file VPN, firewall, WAN, Wi-Fi e SIM. Se occorre ripristinare il profilo, ricontrollare anche la protezione DNS.

**A09 · VPN.** La WebUI indica OpenVPN connesso e server OpenVPN disabilitato. Sono presenti configurazioni client per RMS e Allsky e un server L2TP abilitato. Il dato aggregato non certifica ogni tunnel. Prima di intervenire verificare separatamente raggiungibilità Allsky, dipendenze del server L2TP, percorsi VPN e accesso alternativo RMS. Non sono state interrotte sessioni per simulare guasti.

### Notifiche e SIM

**A03 · Correlazione degli eventi.** Il messaggio delle 19:37:20 corrisponde a un evento di Messaged. Dal campione delle 19:21:50 si osservano ripetizioni ogni 30 secondi senza corrispondenti riconnessioni LTE. Le due notifiche e-mail legacy di cambio SIM sono state rimosse su RMS prima del backup. Sono rimasti gli avvisi online/offline. Alle 19:58:44 l’ultimo evento SIM nel log risaliva alle 19:51:20. Il dato non garantisce che l’anomalia non si ripresenti.

| Regole nel file eventi | Numero | Riscontro |
| --- | ---: | --- |
| Invio RMS | 765 | 705 con evento SIM e abilitazione esplicita, 31 senza evento e 29 senza abilitazione esplicita |
| Azione assente | 43 | 29 verso SIM2, 14 verso SIM1, corrispondenti ai conteggi NA della WebUI |
| Invio SMS | 2 | Una per direzione, entrambe abilitate |

Le 765 sezioni RMS presentano 13 combinazioni distinte delle opzioni analizzate. Il conteggio delle sezioni non misura gli invii e non identifica da solo la causa. Evitare rimozioni massive. [Registro eventi legacy](https://wiki.teltonika-networks.com/view/RUT955_Events_Log_%28legacy_WebUI%29).

**A04 · SMS.** SIM1 ha un limite di due SMS al mese dal giorno 1, con un invio già conteggiato nel rilievo. SIM2 ha il limite disattivato. La commutazione per esaurimento SMS è esclusa su entrambe le SIM. Il limite di invio è distinto dal volume dati.

### Accessi e rete locale

**A05 · Firewall.** Input e forward predefiniti su Reject, output su Accept. Tre inoltri attivi su sette. Due inoltri WAN hanno gli stessi criteri di ingresso TCP verso destinazioni LAN diverse. Il terzo dipende dalla VPN. Verificare precedenza, contatori e servizio effettivo prima di rimuovere una regola. Fra le eccezioni in ingresso figurano ICMP e servizi VPN. Nessuna prova di raggiungibilità pubblica o scansione esterna. Il file utente non contiene direttive attive, sono presenti altri include.

**A06 · Wi-Fi.** Entrambi gli access point sono associati alla LAN, con cifratura WPA/WPA2 mista e isolamento client disattivato. La configurazione non dimostra segregazione Guest. La verifica da un dispositivo ospite resta da eseguire. [Opzioni Wi-Fi legacy](https://wiki.teltonika-networks.com/view/RUT955_Wireless_%28legacy_WebUI%29).

**GPS.** Ricevitore attivo, nessun fix anche dopo riavvio del servizio, prova GPS singolo e sincronizzazione UTC. Il modem risponde 516 e il servizio indica zero satelliti usati. Ripristinate le opzioni delle tre costellazioni. Prossimo controllo in sede con antenna compatibile e cavo corto di riferimento.

### Pacchetto B — Piano originale prima di B1

| ID | Modifica proposta | Verifica e ritorno allo stato iniziale |
| --- | --- | --- |
| B01 | Provare timeout WAN di 2 s mantenendo intervalli 10/5 s e soglie 3/3. Aggiungere una seconda destinazione solo se supportata con logica verificata. | Verificare entrambi i percorsi. Ripristinare timeout 1 s e destinazione originaria. |
| B02 | Provare ICMP solo dopo aver dimostrato che il controllo esce su LTE con WAN cablata attiva. | Verificare ogni SIM in manutenzione. Tornare a LCP echo se il percorso è ambiguo. |
| B03 | Verificare rigenerazione delle regole con RMS, poi bonifica selettiva su copia. Mantenere i due SMS e valutare un limite mensile di 10 su SIM1, previa verifica tariffaria. | Confrontare prima e dopo, ripristinare file eventi e limite 2 se necessario. |
| B04 | Verificare prima i due inoltri sovrapposti, le eccezioni VPN e i client HTTP. Abilitare redirect HTTPS solo con accesso alternativo provato. | Testare RMS, VPN e Allsky dopo ciascuna modifica. Ripristinare la singola regola precedente. |
| B05 | Verificare compatibilità WPA2-AES e separare Guest in una rete dedicata con solo accesso Internet. | Operatore locale, prova DHCP, DNS e isolamento. Ripristinare rete e cifratura precedenti in caso di incompatibilità. |
| B06 | Collaudare prima il watchdog Wget esistente. Privilegiare il recupero del modem e limitare i riavvii completi a guasti confermati di tutte le linee. | Evitare watchdog concorrenti. Ripristinare il solo profilo Wget iniziale. |
| B07 | Conservare RMS giornaliero e qualificare una copia cifrata indipendente con prova di recupero su apparato compatibile. | Verificare hash e ripristino senza sovrascrivere l’apparato in esercizio. |

**A10 · Pubblicazione.** Il capitolo 5 e l’indice LTE rimandano a questa verifica. Le evidenze pubbliche omettono credenziali, indirizzi di gestione, destinatari e file di configurazione.

## Aggiornamento del 17 dicembre 2026 — Rientro su Iliad

**Salvataggio verificato il 17 dicembre alle 19:20 (ora locale).** Dopo un nuovo accesso, la pagina SIM Management ha confermato i valori nella tabella. SIM1 Iliad era primaria, attiva e registrata in LTE. La commutazione automatica era abilitata. La WAN cablata era attiva con failover abilitato e RMS risultava connesso.

In entrambe le direzioni la pagina indica 1 minuto per limite dati, 4 per rete assente, 2 per rete negata e 2 per guasto dati (LCP echo). Sono soglie configurate. La durata effettiva comprende anche la registrazione e la ripresa della connessione.

| Parametro in SIM Management | Prima della modifica | Valore riletto |
| --- | --- | --- |
| Check interval | 3600 s | 60 s |
| Switch back to primary SIM card after timeout (SIM2) | Disattivato | Attivato |
| Initial timeout | Inattivo | 30 min |
| Subsequent timeout | Inattivo | 30 min |

Dopo la commutazione su ho. il modem tenterà di tornare su Iliad dopo 30 minuti. Se persiste la causa del passaggio, le attese successive saranno di 60, 90 e 120 minuti. Ogni tentativo può interrompere le sessioni che usano la rete mobile. Il failover WAN di Starlink resta indipendente.

Il collaudo su guasto richiede una prova separata. Registrare tempi di rilevamento, registrazione, ripresa dati e rientro, distinguendo il caso di esaurimento del traffico.

Per ripristinare la configurazione precedente, disabilitare il rientro temporizzato e riportare il controllo a 3600 s, mantenendo attiva la commutazione automatica.

[Manuale Teltonika RUT955 legacy](https://wiki.teltonika-networks.com/view/RUT955_Mobile_%28legacy_WebUI%29)

## Audit storico delle 18:20 prima della modifica dei timer

Le sezioni successive conservano il rilievo iniziale e le proposte di allora. Per intervallo e rientro fa fede la tabella delle 19:20.

L’Owner ha autorizzato la commutazione temporanea su SIM2 e l’abilitazione della commutazione automatica delle SIM, chiedendo un audit generale in sola lettura per ogni altra impostazione. Il riscontro amministrativo finale alle 18:20 conferma SIM1 Iliad attiva e registrata in LTE, WAN Wired con failover WAN abilitato e RMS connesso. La configurazione ripristinata e riletta dopo il salvataggio mostra SIM1 primaria e **Enable automatic switching abilitato**.

La SIM2 ho. si è registrata correttamente in LTE B1 con connessione dati attiva. La commutazione manuale a SIM2 e il ritorno manuale alla SIM1 sono verificati. L’effettivo intervento delle regole automatiche in presenza di un guasto, il failover con WAN primaria indisponibile e le prestazioni applicative LTE richiedono un collaudo dedicato con operatore locale. Nessuna prova di disconnessione della WAN, throughput, latenza o packet loss è stata eseguita.

## 1. Cronologia e nuove misure

- 18:06 circa: confermata SIM1 Iliad, WAN Wired operativa e connessione mobile LTE B20 attiva. Acquisita la baseline pre-intervento.
- 18:07–18:08 circa: impostata temporaneamente SIM2 come primaria mantenendo inattiva la commutazione automatica. Il router ha riportato nuova registrazione operatore alle 18:08:25 e connessione dati alle 18:08:56. L’accesso WebUI tramite il link RMS iniziale non è stato più disponibile e l’Owner ha ripristinato la sessione. L’interruzione del link amministrativo non costituisce una misura della perdita della WAN primaria.
- 18:13–18:14: SIM2 Ready e registrata in rete ho. (home), connessione dati Connected, WAN Wired e RMS Connected. Acquisita la lettura radio.
- 18:15–18:16 circa: ripristinata la priorità SIM1 e abilitata la commutazione automatica. Dopo l’applicazione la pagina SIM Management è stata riaperta e ha mostrato entrambe le impostazioni salvate. Alle 18:16:24 il riepilogo confermava SIM1 Ready, Iliad LTE, WAN Wired, failover WAN attivo e RMS connesso. L’uptime non mostrava riavvio del router.
- 18:16–18:20: audit in sola lettura; riscontro finale degli stessi stati alle 18:20:27. Nessuna altra configurazione modificata.

| Rilevazione | SIM / operatore | Banda | ECI / eNodeB / cella locale | RSSI dBm | RSRP dBm | RSRQ dB | SINR dB |
|---|---|---|---|---:|---:|---:|---:|
| Utente 1 | non confermata | non confermata | 81940486 / 320080 / 6 | −67 | −109 | −17 | −13,1 |
| Utente 2 | Iliad | B3 | 81999361 / 320310 / 1 | −75 | −110 | −17 | −6,3 |
| 17:36 | SIM1 Iliad | B3 | 81999361 / 320310 / 1 | −75 | −110 | −17 | −5,7 |
| 18:06 | SIM1 Iliad | B20 | 81940486 / 320080 / 6 | −67 | −110 | −17 | −11,3 |
| 18:13 | SIM2 ho. | B1 | 17265707 / 67444 / 43 | −81 | −120 | −15 | −1,7 |
| 18:16 | SIM1 Iliad | B20 | 81940486 / 320080 / 6 | −67 | −109 | −20 | −13,1 |

Gli orari delle misure live sono riportati al minuto locale della consultazione. Le misure usano le antenne originali; PCI, EARFCN e MCC/MNC non erano disponibili nella pagina radio. L’associazione Iliad/320080/B20 è confermata nelle due nuove letture; la banda della prima rilevazione storica resta indeterminata. Confrontando i due campioni immediatamente precedenti e durante la commutazione, ho. mostra RSRP inferiore di 10 dB, SINR superiore di 9,6 dB e RSRQ superiore di 2 dB. Entrambe le reti restano sotto gli obiettivi progettuali RSRP, RSRQ e SINR. Il confronto proviene da due bande e celle diverse, senza misura di capacità o stabilità prolungata. La [registrazione Excel aggiornata](Registro-collaudo.xlsx) conserva i tre campioni precedenti e aggiunge i tre nuovi; i campi di velocità, latenza, jitter e perdita rimangono vuoti.

## 2. SIM2 — localizzazione stimata e analisi DEM

Interrogato lo stesso snapshot OpenCellID del 06/10/2026, filtrando MCC 222 e intervallo ECI 17265664–17265919. È presente un solo record pertinente, rete 222/10 Vodafone, ECI 17265695 (settore locale 31), coordinate 42.35950 N, 11.64470 E, TAC 33042, range 1000 m, un campione, changeable=1, timestamp 16/10/2025 11:58:12 UTC. Il settore 43 realmente ricevuto dalla SIM2 non compare nello snapshot. L’associazione di rete è coerente con il candidato Vodafone, ma l’MCC/MNC effettivo della sessione del modem non è esposto. La posizione fisica della BTS rimane a bassa affidabilità.

| Punto | Distanza km | Azimut vero | Magnetico | Quota terreno m | Dislivello m | Elevazione° |
|---|---:|---:|---:|---:|---:|---:|
| 320080 stima Iliad | 15,805 | 161,91° | 157,93° | 40 | −113 | −0,334 |
| 320310 stima Iliad | 20,695 | 163,96° | 159,98° | 2 | −151 | −0,360 |
| 67444 stima Vodafone | 14,984 | 153,43° | 149,45° | 47 | −105 | −0,321 |

Per 67444, quota terreno cupola 152 m e sito stimato 47 m da SRTM30m/OpenTopodata, 81 campioni. Distanza/azimut GeographicLib WGS84 e declinazione WMM2025 +3,978° Est. Scenario antenne +4 m e +25 m rispetto al terreno. LOS geometrica k=1 e LOS radio k=4/3 simulate libere con margine minimo campionato +4,0 m; margine minimo al 60% della prima zona di Fresnel B1 +4,0 m, B3 +4,0 m e B20 +2,2 m. FSPL B1 circa 122,40 dB, F1 massima circa 23,1 m. Queste grandezze descrivono il punto geografico stimato e le quote ipotetiche; vegetazione, edifici e posizione precisa delle antenne non sono determinati.

La direttrice della stima ho./Vodafone è circa 8,5°–10,5° più a est delle due Iliad. Confermata la raccomandazione preliminare Poynting XPOL-2-5G V3-01. Includere il settore 153–164° vero nella prova comune delle due SIM, partendo da 158–163° vero e misurando con antenna installata a passi di 5° e 1°. La mappa contiene ora **19 direttrici** con la nuova stima distinta dagli altri siti e il PDF Fresnel comprende B1 per il nuovo punto.

Fonti: [snapshot OpenCellID](https://huggingface.co/datasets/yuiseki/opencellid/resolve/main/parquet/2026-10-06/cell_towers.parquet), [schema OpenCellID](https://docs.opencellid.org/docs/downloads/database-format), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), [OpenTopodata SRTM](https://www.opentopodata.org/datasets/srtm/), [ITU-R P.525](https://www.itu.int/rec/R-REC-P.525-5-202411-I/en).

## 3. Identificazione hardware e vincolo di aggiornamento firmware

| Parametro | Evidenza della WebUI |
|---|---|
| Modello | RUT955 LTE |
| Codice prodotto | RUT955H7VXXX (codice parzialmente mascherato dalla WebUI) |
| Revisione hardware | 1105 |
| Modem | Quectel EC25 |
| Firmware | RUT9XX_R_00.06.09.5 |
| Bande FDD della variante H secondo scheda tecnica Teltonika | B1, B3, B5, B7, B8 e B20 |
| B28 | Non supportata dalla variante H7V documentata |

La notifica PCN Teltonika collega l’introduzione della B28 alla migrazione H7V→T03. Le bande B28 analizzate nella relazione iniziale restano scenari geografici per eventuale hardware futuro. Il modem è di generazione legacy e il prodotto è EOL. La versione 06.09.5 del 19/05/2023 è l’ultima indicata per RUT955 legacy nel catalogo del produttore. Il catalogo avverte esplicitamente che le versioni RUT9_R_00.07.00 e successive non sono supportate dai dispositivi con codice legacy della famiglia 7V. **Non installare il firmware 7.6.23 suggerito genericamente da RMS su questo router.** Prima di qualsiasi modifica firmware verificare per iscritto compatibilità e percorso di rollback con Teltonika. Valutare un sostituto industriale supportato con bande LTE necessarie, failover, RMS/VPN, I/O e compatibilità impiantistica.

Fonti: [PCN Teltonika H7V→T03](https://wiki.teltonika-networks.com/images/a/a6/PCN_RUT955_20201106_EN.pdf), [datasheet Teltonika RUT955, pagina 10](https://poynting.tech/wp-content/uploads/resources/Partners/RUT955_Datasheet-v1.3.pdf#page=10), [catalogo firmware ufficiale](https://wiki.teltonika-networks.com/view/RUT955_Firmware_Downloads), [stato EOL](https://wiki.teltonika-networks.com/view/RUT955).

## 4. Configurazione riletta e valutazione

| Area | Configurazione osservata e stato | Valutazione |
|---|---|---|
| WAN primaria | Wired, DHCP, modalità WAN Failover; Mobile selezionata come backup; Wi-Fi WAN esclusa | Coerente con topologia Starlink primaria e LTE backup. Failover reale non provocato. |
| Monitor WAN cablata | Intervallo 10 s, ICMP, timeout 1 s, 3 tentativi failover e 3 recovery | Coerente con baseline ottobre; dipendenza da unico host di controllo. |
| Monitor WAN mobile | Intervallo 5 s, ICMP, timeout 1 s, 3 tentativi failover e 3 recovery | Idem; distinguerlo dal controllo delle due SIM. |
| SIM | SIM1 primaria attiva, switching automatico ON, intervallo 3600 s | Abilitazione riletta. L’intervallo rende il rilevamento guasto molto lento. |
| Trigger SIM1→SIM2 e SIM2→SIM1 | Limite dati, rete assente, rete negata, guasto dati ON; LCP echo; debole segnale, roaming, limite SMS OFF | Regole presenti in entrambe le direzioni. Rientro a tempo verso SIM1 OFF. Tempi da ottimizzare e collaudare. |
| Dati mobili | QMI/NAT, MTU 1500, IPv4 only, modo servizio Automatic, selezione frequenze Automatic per entrambe; APN auto su SIM1, manuale su SIM2; Force LTE attivo con intervallo 300 s, reregister OFF | Entrambe hanno registrazione e connessione dati. Nessun band locking. |
| Limiti dati mensili | Configurati 300 GB SIM1, 150 GB SIM2, avviso SMS abilitato | Valori del router da riconciliare con i piani dell’operatore. |
| NTP | Client e server NTP attivi, Europe/Rome, intervallo 3660 s, quattro pool europei | Configurazione coerente, sincronizzazione dei client non misurata. |
| VPN e gestione | Client OpenVPN attivo e Connected, server OpenVPN disabilitato, RMS connesso | Gestione operativa accessibile a fine verifica. |
| Indirizzamento | WAN e LAN nella stessa sottorete IPv4 /24, già segnalata nella baseline del 09/10/2026 | Rischio di ambiguità routing, correzione pianificata con tecnico locale. |
| Firewall e accesso | Policy predefinite input e forward Reject, output Accept. Accesso amministrativo remoto HTTP/HTTPS/SSH/CLI/Telnet non abilitato. Telnet disabilitato | Impostazioni di base favorevoli; revisionare servizi locali, inoltri e segmentazione. |
| Inoltri e Wi-Fi | Tre regole di inoltro abilitate su sette, due con origine WAN e una VPN. Due AP attivi in modalità mista WPA/WPA2, entrambi elencati nella zona LAN | Verificare necessità, raggiungibilità effettiva, isolamento della rete ospiti e compatibilità WPA2-PSK/AES. |
| Backup | In RMS risultano backup periodici, incluso il 17/12/2026 | Presenza verificata, contenuto/ripristino non verificati in questa sessione. |

Non sono pubblicati indirizzi privati, SSID, nomi regole, target delle porte, credenziali, identificatori degli abbonati o token. L’audit descrive le opzioni osservate nella WebUI e RMS; non comprende scansioni esterne, test di penetrazione, verifica completa di tutte le regole o esportazione segreta della configurazione.

### Tempi di commutazione SIM

Con intervallo corrente di 3600 s la WebUI mostra, in entrambe le direzioni, questi tempi teorici: 60 minuti per limite dati, 240 minuti per rete assente, 120 minuti per rete negata e 120 minuti per guasto dati. Non sono tempi misurati. Il failover WAN, con propri controlli da 5/10 secondi, è una funzione diversa. Anche dopo aver abilitato la commutazione SIM, la configurazione originale non soddisfa un obiettivo di failover rapido tra operatori.

Fonte: [SIM Management legacy WebUI](https://wiki.teltonika-networks.com/view/RUT955_Mobile_%28legacy_WebUI%29), [WAN legacy WebUI](https://wiki.teltonika-networks.com/view/RUT955_WAN_%28legacy_WebUI%29).

## 5. Proposte per approvazione dell’Owner

| Priorità | Azione proposta | Verifica e condizioni |
|---|---|---|
| P1 | Ridurre Check interval SIM da 3600 s a 60 s, conservando i trigger esistenti | Se i moltiplicatori esposti dalla WebUI restano invariati, attesi 1 / 4 / 2 / 2 minuti. Verificare nella pagina prima del salvataggio, collaudare con WAN primaria funzionante e recovery locale. Il default documentato è 30 s; 60 s è una proposta prudenziale per iniziare. |
| P1 | Valutare il controllo ICMP per guasto dati sulle SIM QMI | LCP è attualmente selezionato. Confrontare con ICMP vincolato al percorso LTE e endpoint affidabile, verificare gli effetti sui falsi positivi e il rientro. Non cambiare finché non approvato. |
| P1 | Pianificare sostituzione del RUT955 legacy EOL con router supportato | Scegliere modello compatibile con B1/3/7/8/20/28, MIMO, RMS, doppia SIM, VPN e requisiti I/O. Evitare firmware 7.x incompatibile. Migrazione e backup/rollback separati, prova su banco. |
| P2 | Correggere sovrapposizione WAN/LAN | Piano di indirizzamento con inventario privato, DHCP/statici, DNS, accessi e configurazioni AllSky/EAGLE; presenza locale obbligatoria. |
| P2 | Rivedere inoltri WAN/VPN e accessi amministrativi locali | Confermare necessità delle regole, limitare origine e percorso autorizzato, verificare compatibilità RMS, VPN e AllSky. Valutare HTTPS e redirect soltanto dopo test di accesso; valutare il drop dei pacchetti invalidi dopo analisi delle regole. |
| P2 | Valutare isolamento rete ospiti e passaggio a WPA2-PSK/AES | Test compatibilità client, segmentazione e accesso ai soli servizi necessari. Intervento in finestra locale; nessuna variazione al Wi-Fi durante l'audit. |
| P2 | Valutare criteri di rientro SIM1 e health check WAN | Rientro a tempo attualmente disabilitato. Evitare commutazioni pendolari su un modem singolo: stabilire timeout e criteri dopo test entrambe le SIM, con verifica dei servizi applicativi. Valutare host di monitoraggio ridondanti solo se la WebUI/firmware li supporta. |
| P3 | Procedere con antenna MIMO, puntamento e collaudo della relazione | Verificare entrambe le SIM, includere 153–164° vero, throughput sul percorso LTE effettivo, latency/jitter/packet loss, failover WAN e SIM con operatore locale, monitor 24–48 h. |

Mantenere al momento disabilitato il trigger On weak signal: RSSI −67 dBm associato a SINR −11,3/−13,1 dB dimostra l’inadeguatezza di una decisione basata sul solo RSSI. Rivalutare band locking o cell locking soltanto dopo i test con la nuova antenna. Le proposte non sono state applicate. L’attivazione della commutazione automatica e la selezione temporanea della SIM2 con ripristino SIM1 erano le sole modifiche autorizzate e sono state eseguite e verificate.

## 6. Stato dei deliverable

Il dossier [Studio connettività LTE](index.md) contiene i PDF v1.0 come fotografia iniziale, questo addendum con la situazione successiva, il registro Excel con sei letture complessive e gli allegati DEM, CSV, HTML/KML ora estesi a 19 punti. I calcoli continuano a distinguere coordinate stimate e siti fisici verificati dalla comunità. La raccomandazione di antenna e le proposte di ottimizzazione restano soggette alla decisione dell’Owner e al collaudo sul campo.

Fonte di misura: Web UI Teltonika RUT955 consultata in sola lettura per le impostazioni di audit e mediante i due salvataggi autorizzati per la prova SIM. I manuali ufficiali del produttore sono riferimenti tecnici. Le osservazioni non attestano un audit di sicurezza esaustivo o la corretta configurazione di tutti i servizi e apparati dell’osservatorio.
