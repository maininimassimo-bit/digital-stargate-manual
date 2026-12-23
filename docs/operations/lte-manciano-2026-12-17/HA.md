# Manciano · Verifiche H-A e progetto H-B

19 dicembre 2026 · Orari CET. Riferimenti [F-B](FB.md), [registro SMS e SIM](TerB.md), [checklist](Visita-Manciano.md).

## I20 e I21 · Chiusura delle 48 ore del 21–23 dicembre 2026

Finestra dalle 08:40 del 21 alle 08:40 del 23 CET, estremo finale escluso. Analisi dei soli dati locali. H18 concluso con esito zero il 21 alle 09:00, rapporto non vuoto relativo al 14–20 dicembre. Ricevute F-B del 22 e 23 verificate per backup e CSV RMS cifrati. Nessuna acquisizione ripetuta.

### I20 · Copertura e discontinuità

- Allsky ha restituito 2.860 esiti positivi su 2.864 osservazioni. Coperti 2.863 minuti su 2.880, con 17 minuti vuoti. Tre insuccessi il 21 tra le 15:43 e le 15:49 e uno il 22 alle 15:27.
- La sonda HTTPS esterna H14 dal PC ha restituito 575 successi su 576 letture. Un insuccesso il 21 alle 15:50. Coperte 575 fasce di cinque minuti su 576.
- Il 22 intorno alle 16:15 il riavvio del PC coincide con gli intervalli massimi tra letture Allsky (421 secondi) e HTTPS (606 secondi). Le lacune non dimostrano un fermo dei servizi.
- RMS conta 569 osservazioni deduplicate in 567 fasce di cinque minuti su 576. Intervallo interno massimo di 364 secondi. Mancano gli ultimi 25 minuti e 8 secondi. Su 568 letture cablate e una mobile, la sola lettura mobile (SIM1) cade il 21 alle 15:50, tra due letture cablate delle 15:44 e 15:55. Gli uptime collocano i riavvii del router e del Raspberry Pi intorno alle 15:48. Durata, causa e indisponibilità di Starlink restano indeterminate.
- Undici controlli puntuali su WAN cablata hanno dato 33 risposte su 33 verso una sola destinazione su `eth1`. Nessun controllo durante il campione mobile. **Manca il secondo ping indipendente vincolato a `eth1`.** HTTPS dal PC misura la raggiungibilità esterna di Allsky e non sostituisce quel ping.

### I21 · SIM e WAN

G03 registra 12 cambi SIM, sei passaggi alla SIM2 e sei rientri. La lettura RMS precedente era sempre cablata, da 27 a 300 secondi prima. I cambi SIM non dimostrano altrettanti cambi WAN. G03 lascia scoperti gli ultimi 5 minuti e 11 secondi. Un rientro del 22 alle 15:30 presenta l’indicazione di limite già segnalata, senza conferma di esaurimento. Per gli altri undici eventi manca una causa precisa.

Le mediane RSRP e SINR sono rispettivamente −119 dBm e −11,1 dB per SIM1 (489 letture) e −114 dBm e −5,1 dB per SIM2 (80 letture). Le fasce non sono equivalenti e mancano prove simultanee su più destinazioni per SIM. Il confronto passivo si chiude senza graduatoria degli operatori né variazioni di soglie o temporizzazioni. Prove residue nella [checklist](Visita-Manciano.md).

## K-A · Stato operativo del 21 dicembre 2026, sera

**Il rinnovo del PC è concluso. Le regole SMS sono state ripristinate di nuovo. La causa della perdita resta aperta.** Le scadenze residue indicate per il PC nelle sezioni precedenti sono storiche. Orari italiani salvo diversa indicazione. [Checklist per Manciano](Visita-Manciano.md).

### J09 e J12 · Client personale e collaudo

Prima del rinnovo sono stati verificati tre profili con lo stesso certificato e cinque file operativi. Copie di sicurezza protette con DPAPI e decifrate per confronto. Salvata anche la versione precedente del lettore delle ricevute. La protezione dipende dal contesto Windows originale. Per un altro PC utilizzare il portale RMS autorizzato.

- Alle 20:11 RMS online e WAN cablata, Starlink 3/3 con media 19,430 ms. Dal PC il router rispondeva 3/3 e la pagina Allsky interna restituiva HTTP 200 tramite VPN.
- Rinnovato soltanto il client utente. Il nuovo profilo mantiene i parametri precedenti esclusi certificato e chiave. Corrispondenza verificata anche nella copia importata. Scadenza PC **25 marzo 2029 alle 19:15:30 UTC**. Scadenza del dispositivo confermata il 25 marzo 2029 alle 08:19:49 UTC.
- Dopo il cambio, OpenVPN Connect mostrava connesso il nuovo profilo. Confermate le sei rotte specifiche dell’osservatorio, il ping al router 3/3 e Allsky interna HTTP 200. Entrambi i client erano presenti nell’hub. Starlink alle 20:16 rispondeva 3/3 con media 29,756 ms. I due processi VPN del router erano invariati. Il passaggio ha richiesto la riconnessione del PC.
- Il registro locale del PC riporta una disconnessione e una connessione alle 20:16 senza errori rilevati nella lettura delle 20:30. Il profilo precedente rimane per confronto. Non considerarlo un accesso di emergenza valido. In caso di reinstallazione usare il profilo aggiornato da RMS e verificare sia le rotte sia una risposta applicativa. [Gestione profili OpenVPN Connect](https://openvpn.net/connect-docs/command-line-functionality-windows/).

### J10 e J13 · Esito dello studio del servizio ausiliario

Il servizio di autenticazione integrato nel firmware è separato dai client RMS e Allsky. Il file di autenticazione risulta assente o vuoto sul dispositivo e assente nei 39 backup esaminati. Il supervisore riprova ogni 120 secondi. I tentativi osservati dopo il rinnovo del PC confermano che il certificato personale non ne era la causa.

Il riferimento esplicito alla CA legacy scaduta il 10 maggio 2024 compare nella configurazione OpenVPN del solo servizio ausiliario fra i file esaminati. I due profili operativi incorporano le rispettive CA. Non si può escludere un uso da altri componenti del firmware. La verifica della catena remota richiede il ripristino preliminare dell’autenticazione. Nessuna rimozione o modifica del servizio.

La [pagina del firmware legacy RUT955](https://wiki.teltonika-networks.com/view/RUT955_Firmware_Downloads_%28legacy_WebUI%29) elenca la versione installata 00.06.09.5 del 19 maggio 2023. Non è stata individuata una procedura ufficiale pubblica di rigenerazione per questa istanza. Chiedere al fornitore se il servizio sia ancora necessario per la gestione WebUI legacy, come ripristinare il provisioning e quale CA sia supportata. Non riutilizzare le credenziali personali. Valutare una modifica solo dopo risposta, con accesso alternativo e finestra presidiata. Accettare la correzione dopo almeno tre intervalli senza nuovi errori, prova WebUI, controllo di entrambi i tunnel e di Allsky.

### J11 e J14 · Terza ripartenza e notifiche

Il 21 dicembre il registro segnala WAN mobile alle 15:43:09 e rientro cablato alle 15:43:58. Immagine non valida alle 15:43:26. La successiva ripartenza stimata del router è delle 15:48:10, quella del Pi circa 12–13 secondi dopo. Altre due letture Allsky non valide alle 15:48:26 e 15:49:26, timeout HTTPS alle 15:50:12. Il registro segnala il rientro su WAN cablata alle 15:50:07 e il campione RMS delle 15:50:08 indica ancora Mobile. L’ora di un evento precedente al ripristino dell’orologio è incoerente. Evitare di stimare la durata esatta da quel dato.

È il terzo avvio ravvicinato dei due apparati dopo il 18 e il 19 dicembre. La correlazione giustifica un controllo prioritario di alimentazione, UPS, prese e comandi condivisi. Mancano evidenze elettriche per attribuire la causa. Il ping e la sessione del PC non documentano da soli la continuità del router.

Alle 20:11 il file delle notifiche era tornato a un byte. Il backup delle 20:12 conferma l’assenza di entrambe le regole. **Il file di un byte riporta come ultima modifica le 15:44:23**, 25 secondi dopo il rientro WAN registrato e 3 minuti e 47 secondi prima del riavvio stimato. Gli altri file di configurazione nello stesso archivio non presentano modifiche nella finestra 15:40–15:53. In precedenza il file ridotto a un byte riportava il 19 alle 00:55:54 e poi alle 21:24:57. Né il riavvio né il cambio WAN sono cause dimostrate. Verificare anche la sincronizzazione dell’orologio. Non è noto il processo che ha riscritto il file. Ripristinate alle 20:18:14 le due azioni SMS E02, una per direzione, senza email. Nessuna modifica all’avvio, alle soglie o al failover. Il gruppo temporaneo è tornato di sola lettura. Il backup delle 20:19 differisce dal precedente per la sola configurazione delle notifiche fra i file di configurazione e VPN esaminati. L’anomalia dei metadati firmware rispetto alla vecchia baseline è separata.

Alle 20:23:37 e alle 20:33:26 entrambe le regole sono ancora abilitate, con impronta E02 conforme e zero email. Starlink 3/3 con medie di 26,247 e 17,141 ms. Tra le due letture i contatori di entrambi i tunnel sono cresciuti in ricezione e trasmissione. Alle 20:32:17 il servizio ausiliario ha ancora segnalato un errore. Controlli J11 previsti per il 22 e il 23 dicembre alle 20:20. Consegna al prossimo evento reale e persistenza dopo riavvio restano da verificare.

### K01–K09 · Controlli locali

La sonda H14 alimenta la dashboard ogni cinque minuti. L’elaborazione locale avviene separatamente dalla richiesta HTTPS. La raccolta delle ricevute legge direttamente l’Utilità di pianificazione dopo un timeout osservato alle 20:20. Preservati orari e azioni delle attività esistenti.

- **K01–K03.** Scadenze da profilo PC importato, backup router, copia locale WebUI e servizio HTTPS. Evidenza entro 30 giorni. L’avviso sulla CA scaduta resta visibile. Verifiche SMS dai campioni e dai backup con limite di 26 ore. La dashboard registra gli eventi delle ultime 24 ore visibili negli ultimi 2 MiB del log OpenVPN Connect su questo PC. Distinguere le letture puntuali degli errori del router dal controllo applicativo periodico della VPN.
- **K04–K05.** Pagina interna verificata soltanto se la rotta Windows passa sull’adattatore VPN previsto. Controllo HTTPS esterno separato. Percentuali di copertura su intervalli di un minuto per immagini e cinque per HTTPS. Alle 20:27 su 7 giorni copertura circa 40,7% e 29,1%, su 30 giorni 9,5% e 6,8%. La serie inizia il 18 per le immagini e il 19 per HTTPS. Le lacune e il periodo precedente alla raccolta non sono indisponibilità accertate.
- **K06–K07.** Avvisi locali indicativi da 75 °C, RAM al 90% e spazio libero fino a 10 GiB. Soglie solo di visualizzazione. Nello storico disponibile 20 eventi di commutazione, 10 coppie osservate e permanenza mediana su SIM2 di 46,9 minuti. La nuova coppia del 21 va dalle 12:28:06 alle 14:01:45. Nessuna deduzione sui consumi dai soli tempi.
- **K08–K09.** Quattro attività del monitoraggio verificate per abilitazione, interprete e script su J, più presenza dei file necessari e disponibilità del percorso della chiave. La successiva convalida della ripartenza è documentata in H01. Dati sul PC e diagnostica RMS hanno periodicità diverse.

### K10 · Recupero e predisposizione K-A3

1. Conservare log, ora, ultima immagine e stato alimentazione. Prima di ogni riavvio confrontare WAN e uptime. Se RMS è raggiungibile, verificare separatamente il PC e il router. Evitare un ripristino globale per un problema isolato del client.
2. In assenza del solo tunnel PC verificare certificato, rotte e profilo selezionato. Se il problema riguarda il router, accertare la disponibilità di un accesso alternativo prima di reinviare configurazioni. Verificare sempre i due tunnel e un’immagine nuova.
3. Per la sola perdita SMS, acquisire un nuovo backup e confrontare con E02. Preservare i registri di avvio e ricaricare solo le regole approvate. Verificare subito, a 5 e 15 minuti e dopo 24 e 48 ore. Non forzare cambi SIM a distanza.
4. Per il recupero del monitoraggio controllare J e disponibilità della chiave separata, verificare gli archivi in ambiente isolato e controllare che le ricevute automatiche riprendano. In caso di regressione del quadro locale ripristinare solo i file precedenti dal backup DPAPI nel contesto originale.
5. **K-A3 predisposto, disattivato.** I23 ha superato la replica isolata di 39 backup e 12 CSV. Per l’attivazione scegliere una destinazione privata con versionamento e provare un recupero dal cloud. I24 ha superato la simulazione di omissione e rientro. Confermare repository privato e quota prima di trasferire ricevute aggregate. I25 ha superato la prova locale su schema e dati sintetici. Occorre un accesso di sola lettura autorizzato, conservato in Gestione credenziali, poi il confronto con RMS. Mantenere il controllo via browser.

## J-B · Manutenzione del 21 dicembre 2026

**Stato corrente.** Certificato del router rinnovato e installato. Due regole SMS ripristinate, nessuna email. Restano aperti il profilo ausiliario e la scadenza separata del client utente. Le misure J-A e I-C sotto riportate descrivono lo stato precedente. Orari CET salvo indicazione diversa. [Checklist aggiornata](Visita-Manciano.md).

### Rinnovo del solo dispositivo

Il confronto tra configurazione, nomi delle interfacce e processi identifica tre funzioni distinte. Il certificato con scadenza 11 gennaio 2027 era incorporato nel profilo dell’hub RMS, separato da quello di Allsky e dal servizio legacy di autenticazione. Il nome del file aveva portato a un’attribuzione imprecisa in J-A.

- Alle 09:15 backup preventivo. Alle 09:19 WAN cablata, RMS online, due processi attivi e ping Starlink 3/3 con media 40,201 ms.
- Dopo il rinnovo il portale mostrava due anni residui. La copia delle 09:20 conteneva ancora il vecchio certificato. Ping 3/3 con media 31,436 ms.
- Il reinvio al dispositivo ha riconnesso entrambi i tunnel. Una lettura RMS è scaduta. Alle 09:21:30 due inizializzazioni completate, alle 09:22 ping 3/3 con media 17,435 ms. Uptime continuo. I nuovi processi spiegano la ripartenza dei contatori.
- Il backup delle 09:22 conferma il nuovo certificato valido fino al **25 marzo 2029 alle 08:19:49 UTC** e la corrispondenza con la chiave. Profilo Allsky invariato. Il client utente separato indicava ancora 21 giorni al 21 dicembre. Richiede gestione indipendente.
- Alle 09:29 hub con sessione attiva e traffico di trasporto bidirezionale. Sul tunnel RMS i contatori applicativi erano ancora nulli. Il tunnel Allsky scambiava dati nelle due direzioni. Allsky ha restituito HTTPS 200 e immagini valide ai controlli attorno al reinvio. Non si può escludere una breve interruzione tra i campioni.

### Notifiche e verifiche

Il primo tentativo si è fermato prima della scrittura per la differenza tra formato nazionale e internazionale. Dopo verifica del destinatario già presente, alle 09:27:47 il router ha accettato le sole due regole di cambio SIM, una per direzione. Prima della sostituzione è stata verificata l’impronta dell’intero file rispetto a E02. Il comando temporaneo è stato sostituito con una lettura. Nessun invio di prova, commutazione forzata o riavvio del router.

Alle 09:28 due azioni SMS abilitate e zero email, WAN cablata e ping 3/3 con media 19,358 ms. Il quarto backup conferma le due regole e il certificato. Tutti e quattro gli archivi sono cifrati e verificati. Il controllo complessivo su 48 archivi è riuscito. Rimane una differenza preesistente nei metadati di aggiornamento firmware rispetto alla configurazione storica.

Alle 09:32:50 e 09:43:04, oltre 5 e 15 minuti dal ripristino, entrambe le regole erano ancora abilitate, con impronta conforme e zero email. Ping 3/3 rispettivamente a 24,013 e 39,723 ms. Processi VPN invariati dopo la riconnessione. Tra le 09:29 e le 09:37 i byte di trasporto RMS sono aumentati in entrambe le direzioni. Restano da verificare il traffico applicativo sul client RMS, la consegna SMS al prossimo evento reale e la persistenza dopo riavvio presidiato. Il primo rapporto H18 delle 09:00 è stato generato regolarmente.

### Servizio ausiliario mantenuto

Il servizio Teltonika separato richiede un file di autenticazione assente o vuoto. Il profilo compare in tutti i 37 backup esaminati. Nessuno include il file richiesto, quindi gli archivi non permettono di ripristinarlo. Il supervisore lo rilancia ogni 120 secondi. Il registro conferma nuovi errori anche dopo il rinnovo, alle 09:23, 09:25, 09:27 e 09:29. La CA indicata dal profilo è scaduta nel 2024. È un secondo elemento da verificare, senza prova che sia la causa dell’errore corrente. Per decisione del responsabile il servizio resta abilitato. Richiedere al fornitore la procedura di provisioning per il firmware installato prima di cambiare credenziali o catena di fiducia.

### Recupero

Conservare separatamente copia preventiva e copia successiva al rinnovo. In caso di regressione del client dispositivo usare la gestione RMS e verificare la configurazione corrente dell’hub prima di un nuovo invio. La copia preventiva contiene il vecchio certificato e non garantisce il recupero del tunnel. In caso di regressione SMS intervenire solo sulle regole dopo avere preservato i log. Evitare ripristini integrali e verificare sempre il ritorno di entrambi i servizi VPN.

## J-A · Verifiche del 21 dicembre 2026

**Priorità prima della visita.** Il certificato del profilo client di autenticazione nel backup scade l’11 gennaio 2027 alle 19:55 CET. Concordare il rinnovo prima di quella data, verificare separatamente i due client indicati da RMS e predisporre un accesso alternativo. La scadenza futura non spiega gli errori odierni. [Checklist operativa](Visita-Manciano.md).

### J01 e J05 · Copertura dei controlli

Finestra richiesta dal 18 dicembre alle 08:42 al 21 alle 08:42 CET. Le sonde hanno iniziato in orari diversi. I rapporti si riferiscono ai campioni, senza estrapolazioni sulle ore mancanti.

- **RMS, deduplicato per istante** · Intervallo osservato 18 alle 08:43 – 21 alle 08:12 · Riscontro 853 campioni Wired e 1 Mobile. Intervallo di 601 s il 18 dalle 11:18:52
- **Allsky, pagina e immagine** · Intervallo osservato 18 alle 23:26 – 21 alle 08:41 · Riscontro 3.399 campioni validi su 3.410. Intervallo massimo 29 min 2 s
- **HTTPS, pagina e riferimento immagine** · Intervallo osservato 19 alle 19:34 – 21 alle 08:40 · Riscontro 447 su 447 validi, intervallo massimo 302 s

Alle 08:40 RMS online, WAN cablata, Starlink 3 risposte su 3 con media 40,072 ms. Allsky e H19 regolari, H14 osservato in esecuzione. Prima esecuzione H18 prevista alle 09:00 con tolleranza fino alle 09:30. Verificare la ricevuta prima di considerare collaudato il riepilogo. Un vuoto di raccolta non prova un guasto.

### J02 · Avvii e I19

- **18 dicembre** · Router stimato 13:51:56 · Raspberry Pi stimato 13:52:06 · Scarto 10 s
- **19 dicembre** · Router stimato 21:23:12 · Raspberry Pi stimato 21:23:35 · Scarto 23 s

Stime da orologio e uptime, sensibili alla precisione degli orologi. Il primo campione del Pi è successivo di diverse ore. Controllare alimentazione e comandi condivisi. Nessuna prova diretta di blackout. Alle 08:40 il file delle notifiche occupava ancora un byte con ultima modifica il 19 alle 21:24. Nessun evento di riscrittura nel registro volatile disponibile. Restano assenti le due azioni SMS e disabilitate le email. Conservare i log di avvio prima di ogni correzione.

### J03 e I22 · OpenVPN

Il 21 tra le 08:18:27 e le 08:40:27 il registro mostra 12 errori per file di autenticazione assente o vuoto a intervalli di 120 secondi e 12 uscite fatali. Due processi invariati. Dalle 08:18:13 alle 08:40:27 il primo tunnel ha ricevuto 973.640 byte e trasmesso 64.957.997 byte. Il secondo era invariato dopo aver scambiato dati nella finestra precedente. Nessuna prova di caduta del secondo tunnel. Verificare l’associazione con i profili e la rotta di ritorno prima di intervenire.

### J04 e I21 · Radio e commutazioni

Mediane per fascia CET. Ogni cella indica campioni validi, RSRP in dBm e SINR in dB. Esclusa una lettura incompleta.

- **00–06** · SIM1 197 / −122 / −12,3 · SIM2 17 / −116 / −7,3
- **06–12** · SIM1 190 / −116 / −11,1 · SIM2 20 / −114 / −5,4
- **12–18** · SIM1 199 / −119 / −10,7 · SIM2 16 / −115 / −2,3
- **18–24** · SIM1 197 / −120 / −8,7 · SIM2 17 / −113 / −4,9

Sette passaggi a SIM2 e sette rientri. Nei sette campioni immediatamente precedenti il passaggio a SIM2 il SINR di SIM1 era sempre negativo, ma anche le mediane ordinarie sono negative. Tutti i 14 campioni precedenti erano Wired, da 23 a 262 secondi prima degli eventi. Nessuna attribuzione causale. Ultimo rientro il 20 alle 12:29. L’unica causale limite resta priva di conferma. Storico SIM2 presente per 4 giorni su 18. Le finestre non simultanee impediscono di scegliere la SIM migliore. Mantenere soglie, priorità e tempi.

### I20 · Osservazione WAN

Il solo campione Mobile è del 19 alle 21:25:40 su SIM1, dopo il riavvio. Il registro indica rientro su Wired alle 21:25:42. Durata effettiva non determinabile. Il controllo HTTPS dal PC osserva Allsky da fuori. Per confrontare due destinazioni indipendenti dalla stessa WAN manca la seconda sonda vincolata alla porta cablata. Il gruppo di lettura disponibile ne interroga una sola. Nessuna modifica alle sonde del router. Per la chiusura delle 48 ore vedere I20 e I21 in apertura.

### J06–J08 · Recupero, certificati e stato operativo

- 33 backup e 11 CSV verificati con recupero isolato, confronto del contenuto e controllo SQLite in memoria. I23 ha superato anche i test di conflitto, ripetizione e destinazione assente. I due account cloud locali richiedono una scelta della destinazione privata con versioni protette. Recupero remoto ancora da provare.
- I24 ha superato omissione, ripetizione e rientro simulati. Repository privato di osservazione non accessibile, quota da confermare. I25 ha superato i test sintetici di schema, identità e tempo. Verificare il token in sola lettura e confrontare con il browser prima dell’attivazione.
- Allsky ha presentato un certificato valido fino al 25 aprile 2027 alle 23:59:59 UTC. Copia locale WebUI con scadenza 17 dicembre 2027, da confrontare con il servizio in LAN. Nel backup il client Allsky scade il 9 ottobre 2051. Una CA scaduta il 10 maggio 2024 richiede verifica delle dipendenze prima di qualsiasi rimozione.
- Dashboard e checklist distinguono i rilievi puntuali dai controlli automatici. Nessun intervento sulle configurazioni del router.

## I-C · Diagnostica e prove del 21 dicembre 2026

**Priorità per la visita.** RMS mostra 22 giorni residui per entrambi i certificati client dell'hub VPN, incluso quello dell'osservatorio. Verificare la scadenza effettiva nel portale e pianificare il rinnovo prima del termine, con accesso alternativo collaudato. Nessun rinnovo, reinvio della configurazione, avvio di VPN o intervento sul router durante le verifiche.

### I19 · Persistenza degli SMS

Alle 00:47 CET il file Events Reporting misurava un byte. La data di modifica del 19 dicembre alle 21:24 coincide al minuto con l'evento di configurazione. Zero regole SMS ed email. La funzione events_reporting di checksv.sh restituisce solo zero e non scrive il file. Non sono emersi altri riferimenti diretti negli script di avvio e hotplug esaminati. Il registro volatile disponibile non copre il riavvio. La causa della riscrittura resta aperta. Al prossimo avvio presidiato conservare le evidenze prima di intervenire.

### I22 · Distinguere il profilo di autenticazione dalle due interfacce attive

- Il router cerca un file di autenticazione assente o vuoto. Nel registro disponibile alle 00:47 compaiono 11 errori di autenticazione fra le 00:26:17 e le 00:46:17, ogni 120 secondi, e 11 uscite fatali. Non sommare le finestre sovrapposte delle varie letture.
- Le due interfacce osservate non corrispondono al nome configurato per il profilo di autenticazione. La seconda coincide con il nome esplicito di un altro profilo. La prima non ha corrispondenza letterale. Il solo ordine dei contatori non identifica con certezza la rotta di Allsky.
- Fra le 00:38:50 e le 00:47:19 il primo tunnel ha ricevuto 703.916 byte e ne ha trasmessi 45.851.153. Il secondo è rimasto fermo. Stessi due processi. RMS VPN mostrava due sessioni attive, una dell'osservatorio. Mancano ancora una richiesta applicativa instradata con certezza sul secondo tunnel e la conferma Teltonika sul ruolo del profilo legacy. Non disabilitare il profilo sulla sola base dei contatori.
- RMS online su WAN cablata. Cinque serie di tre ping via Starlink, 15 risposte su 15. Allsky ha restituito pagina e JPEG aggiornato. Evidenze puntuali. Creato nel solo portale RMS un gruppo di diagnostica manuale senza pianificazione. Nessun comando di scrittura sul dispositivo.

### I23 · Replica cifrata

Il modulo locale sul volume J verifica l'inventario, autentica gli archivi e copia solo cifrati con nomi derivati dall'impronta e relativi file SHA-256. Non copia la chiave e non elimina versioni precedenti. In caso di conflitto interrompe la replica. Prova in cartella isolata superata su 32 backup con database SQLite e 9 CSV. Testate anche destinazione assente, seconda esecuzione e copia alterata. Prima della messa in esercizio confermare destinazione privata separata, versioni protette e recupero di una versione scaricata dal cloud. Una sincronizzazione locale da sola non certifica il recupero remoto.

### I24 · Controllo indipendente

Predisposti una sonda esterna HTTPS e un generatore di ricevute locali con orario e soli indicatori di stato. La sonda controlla pagina e data del JPEG con finestra di cinque minuti. Una ricevuta oltre 20 minuti segnala raccolta locale non confermata, senza attribuzione automatica a PC spento. Controllare separatamente il risultato del backup, della raccolta RMS e di Allsky. La prova locale distingue omissione, ripetizione e rientro. Prima di attivare il controllo orario confermare ambiente privato e quota disponibile. Verificare un ciclo reale con PC indisponibile. Nessun invio email previsto dal codice.

### I25 · API RMS

Client locale limitato al metodo GET sul singolo dispositivo e ai campi di identità, stato, WAN, uptime e istante di aggiornamento. Verificato con lo [schema API Teltonika](https://developers.rms.teltonika-networks.com/pages/api.html) e dati sintetici. Il client scarta risposte di un altro dispositivo e distingue dati obsoleti, autenticazione e limiti di richiesta. Il [permesso devices:read](https://developers.rms.teltonika-networks.com/pages/scopes.html) può includere altri dispositivi visibili all'account. Il portale non mostrava token personali attivi. Per la prova reale servono un token autorizzato custodito in Gestione credenziali Windows e il confronto con RMS. Mantenere F-B via browser. Nessun token o dato di accesso nel manuale.

I23–I25 sono predisposti localmente. La verifica operativa esterna resta aperta. I20 e I21 sono invariati.

## I-A · Verifiche del 20 dicembre 2026

**Restano aperte la perdita degli avvisi SMS e la verifica applicativa della VPN ausiliaria.** Il router non è stato modificato. Orari CET. Il presente aggiornamento integra [il verbale SMS](TerB.md) e la [checklist](Visita-Manciano.md).

### I01–I04 · Avvio, notifiche, backup e firmware

Il 19 dicembre alle 21:20:32 RMS riportava 113.313 secondi di attività e WAN cablata. Alle 21:25:40 ne riportava 148 con WAN mobile e alle 21:30:43 ne riportava 455 con WAN cablata. I due ultimi campioni collocano l'avvio fra le 21:23:08 e le 21:23:12. La data incoerente del primo evento mobile impedisce di calcolare la durata esatta del passaggio.

Anche il Pi si è riavviato. Alle 21:22:26 era attivo da oltre 31 ore. Dopo tre campioni Allsky falliti, alle 21:26:26 riportava 2 minuti e 41 secondi di attività. La coincidenza, già osservata il 18 dicembre, rende prioritario controllare alimentazione e comandi condivisi. Non dimostra un blackout. Verificare anche la sequenza temporale di watchdog e alimentazione del Pi.

Le due regole erano presenti alle 21:22:40. Alle 21:24:58 il router ha registrato una modifica a Events Reporting. Dalle 22:20:15 fino alla nuova lettura delle 23:35 del 20 dicembre, i campioni indicano solo un fine riga nel file e zero azioni SMS o email. Nessuna prova di invio.

Confronto fra l'ultimo archivio F-B del 19 e quello delle 08:36 del 20 dicembre.

- Differiscono solo Events Reporting, configurazione FOTA e database dei consumi. Nel file FOTA cambia l'ordine delle righe, a parità di contenuto. L'ultimo aggiornamento indicato è del 19 alle 10:54:41. Versione RutOS 00.06.09.5 invariata nei campioni prima e dopo l'avvio.
- Il profilo modello contiene un file vuoto, quello predefinito contiene due riferimenti a sendSMS. Nessuno dei due file coincide con il singolo fine riga osservato. Nessun riferimento diretto in rc.local. Il backup include solo parte degli script di avvio. Il registro delle configurazioni recenti RMS non mostra operazioni e il gruppo diagnostico ha eseguito letture. Mancano il processo autore della scrittura e la causa certa dell'avvio.
- Per discriminare una riscrittura locale da una sincronizzazione esterna acquisire log di sistema, avvio dei servizi e cronologia operazioni RMS con orologi allineati. Conservare le evidenze prima di ripristinare qualsiasi file. Nessuna installazione firmware durante l'indagine.

### I05–I07 · Misure di rete e SIM

Alle 23:29:12 e 23:35:15 del 20 dicembre RMS era online su WAN cablata. Starlink ha risposto a 6 ping su 6 con medie di 29,027 e 22,653 ms. Stessi due processi OpenVPN. Primo tunnel con 124.157 byte ricevuti e 3.904.228 trasmessi nell'intervallo. Secondo tunnel senza variazioni e con soli 288 byte in ingresso e zero in uscita dalle 16:51 alle 23:29. La configurazione OpenVPN nei due archivi coincide. Il comando restituisce contatori in ordine di interfaccia senza nome. La corrispondenza con i profili e la raggiungibilità applicativa richiedono un test mirato. Un tunnel inattivo può non avere traffico utile.

G03 delle 23:31 rileva SIM1 attiva e 18 transizioni distinte dal 17 dicembre. Il 20 dicembre i due passaggi a SIM2 per errore dati sono durati 31 min 20 s e 62 min 28 s, con rientro per timeout. Nessuna nuova causale limite. Nei CSV disponibili 893 letture Iliad e 65 ho. con SINR mediano rispettivamente di −10,7 e −5,7 dB. Campioni non simultanei e sbilanciati. Separare qualità radio, raggiungibilità della sonda e stato della WAN.

Il totale locale SIM2 nelle righe disponibili è passato da 1.612.341 a 1.677.689 byte fra mattino e sera, un aumento di 65.348 byte. Il backup del mattino copre 4 giorni su 17 dal 4 dicembre. Il totale delle righe disponibili non certifica il traffico fatturato né il residuo. Serve il confronto con ho. sullo stesso ciclo. Nessun azzeramento o modifica alle soglie.

### I08–I10 · Operatività locale

I quattro processi pianificati Windows puntano a J:. Verificati 41 archivi cifrati, inclusi 32 backup con database SQLite e 9 CSV. L'integrità dei file è distinta dalla conformità delle regole. Nelle 24 ore fino alle 23:35 Allsky ha restituito 1.439 campioni validi su 1.440. Le 288 richieste HTTPS H14 sono riuscite, con nove finestre di cinque minuti prive di lettura per la distribuzione degli orari. Alle 23:35:26 immagine aggiornata e 85,2 GiB liberi sul Pi. I campioni non garantiscono continuità fra osservazioni.

## I-B · Monitoraggio locale attivato

- **I11–I13.** Su J: in FB/I sono registrati campioni RMS aggregati. Il controllo F-B delle 08:15 comprende ora la diagnostica verificata in sola lettura. Il pannello confronta tempo trascorso e variazione di uptime con tolleranza di 125 secondi, impronta E02, azioni SMS ed email e differenze RX/TX per tunnel. Una discontinuità può dipendere dagli orologi. Le letture richiedono sessione valida. Il primo passaggio automatico esteso resta da osservare.
- **I14–I16.** La dashboard mostra sette giorni di eventi G03 deduplicati, intervalli fra passaggi consecutivi e causali documentate. Una causale non identificata resta da verificare. Lo spazio libero sul Pi riporta estremi e variazione nella finestra disponibile. Le date distinguono JPEG, sonda, esportazioni, diagnostica e backup. Il dato RMS giornaliero scade dopo 26 ore.
- **I17–I18.** H14 acquisisce ogni cinque minuti lo stato dei quattro task Windows. Il pannello separa stato del task e freschezza dei risultati. H14 può risultare in corso durante la propria lettura. H18 include anomalie, intervalli VPN, eventi SIM, disco e ricevute. Anteprima verificata, primo rapporto pianificato lunedì 21 alle 09:00 e H19 alle 08:50. Il PC spento non può generare allarmi locali. Le letture precedenti all'attivazione restano parziali.
- Per ripristinare la versione precedente conservare gli aggregati e recuperare le copie iniziali di monitor.py e H/servizi.py dalla cartella FB/I, previa verifica delle successive modifiche. Rimuovere solo l'integrazione I-B dal controllo F-B se si interrompe la raccolta. Nessuna modifica di rete necessaria.

## I-C · Progetto da approvare

1. **I19 · SMS.** Prima individuare chi riscrive il file. Salvare un backup cifrato, correggere la sorgente confermata e ripristinare selettivamente le due azioni. Controllare subito, a 5 e 15 minuti e dopo avvio presidiato. Accettare solo due SMS configurati, zero email e una notifica per cambio reale. In caso di duplicazioni ripristinare la sola configurazione precedente.
2. **I20 · WAN.** Confrontare per almeno 24 ore due destinazioni indipendenti e HTTPS con gli eventi Starlink, prima di proporre modifiche. Verificare il supporto del firmware. Evitare falsi passaggi senza ritardare un guasto reale. Collaudare con accesso alternativo e ripristinare la sonda originaria se peggiora il tempo di recupero.
3. **I21 · SIM.** Correlare errore dati, qualità LTE e risposta di più destinazioni per ciascuna SIM. Conservare priorità e soglie durante la prova. Valutare i tempi solo con dati comparabili e ripristinare gli intervalli precedenti se aumenta l'indisponibilità.
4. **I22 · VPN.** Associare interfaccia, profilo e destinazione autorizzata. Verificare una richiesta applicativa e il ritorno sul percorso corretto. Correggere solo il profilo ausiliario se il test fallisce. Tenere un accesso alternativo e annullare la modifica in caso di regressione del tunnel principale o di RMS.
5. **I23 · Replica.** Scegliere una destinazione indipendente con versioni protette. Copiare esclusivamente cifrati e impronte con chiave separata. Provare recupero isolato e destinazione irraggiungibile. Sospendere la replica in caso di errore, mantenendo le copie locali.
6. **I24 · Controllo esterno.** Usare un osservatore indipendente con ricevute prive di identificativi. Simulare una mancata ricevuta e un rientro. Distinguere PC spento, sessione scaduta e guasto remoto. Disattivare l'osservatore se produce duplicati. Nessun canale email previsto.
7. **I25 · API RMS.** Verificare copertura, costi e permessi minimi di sola lettura. Confrontare dati e orari con il browser prima della sostituzione. Custodire separatamente le credenziali e prevedere revoca e ritorno al controllo attuale. Nessun token creato.

Nessuna attività I-C attivata.

## Aggiornamento del 19 dicembre · H-D e attivazioni locali

Questa sezione aggiorna la fotografia delle 18:57 riportata più avanti. Nessuna modifica sul router. Il primo controllo RMS successivo è riuscito alle **19:20:29**. RMS online, WAN cablata, Starlink 3 risposte su 3 con media 24,823 ms, contatori RX e TX crescenti su entrambi i tunnel rispetto alle 18:34. Impronta delle notifiche conforme, due azioni SMS abilitate e zero azioni email di commutazione. Una successiva apertura alle 19:33 ha richiesto il login. Le misure HTTPS locali non sostituiscono una lettura autenticata.

### Diagnostica H-D in sola lettura

#### H21 · WAN

Il registro 41122 indica passaggio a Mobile alle 15:10:16, il 41131 ritorno a Wired alle 15:11:12. I due campioni RMS delle 15:09:12 e 15:14:18 non intercettano i 56 s. La commutazione è certa. Servono eventi del terminale Starlink e misure verso più destinazioni per distinguere un guasto di linea da un problema della sonda.

#### H22 · SIM

Il 41132 identifica un fallimento della connessione dati Iliad. Alle 17:39:50 risultano −123 dBm e −12,3 dB. Alle 17:44:51 ho. mostra −115 dBm e −0,7 dB. Il 41138 conferma il rientro per timeout. Il trigger è identificato. Restano da distinguere radio, percorso e mancata risposta ICMP. L’evento WAN delle 15:10 è distinto.

#### H23 · Frequenza

Dal 17 alle 18:08 al 19 alle 18:13 risultano 14 transizioni, sette coppie andata e ritorno. Un solo indicatore limite nel campione. Non equiparare le email ricevute al numero di cambi. Mantenere la priorità e confrontare i successivi eventi con l’operatore.

#### H24 · Sonde

Nel backup la WAN primaria usa un solo bersaglio ICMP, intervallo 10 s, timeout 2 s e tre tentativi sia in caduta sia in recupero. Entrambe le SIM interrogano uno stesso altro bersaglio su interfaccia mobile ogni 60 s con timeout 2 s. Un singolo bersaglio può risultare irraggiungibile anche con Internet attiva. Provare in parallelo due reti distinte e HTTPS prima di modificare la logica.

#### H25 · VPN e Allsky

Pagina, immagine e telemetria del Pi in timeout di connessione alle 15:11:26 e 15:12:26. Letture valide alle 15:10:26 e 15:13:26. Nessuna coppia di contatori VPN a cavallo dei 56 s. I due insuccessi seguono il ritorno cablato. Non è misurabile la durata esatta del disservizio o della riconnessione VPN.

#### H26 · Capacità Pi

AS_DISKFREE diviso per 2³⁰ misura GiB liberi. Tra il 18 sera e le 19:30 del 19, 1.164 letture con valore disponibile oscillano fra 84,9 e 85,2 GiB. 85,2 indica spazio libero. Nessun calo persistente osservato. Rilevare capacità totale, filesystem e andamento per almeno sette giorni prima di stimare l’autonomia.

#### H27 · Dipendenze

Le sonde locali e la lettura degli archivi funzionano senza login RMS. Nuovi export e letture del router via browser richiedono sessione valida. I task locali usano la sessione Windows dell’utente. Registrare separatamente dati obsoleti, PC indisponibile e guasto remoto. Nessun recupero automatico di credenziali.

#### H28 · API

La [documentazione RMS](https://developers.rms.teltonika-networks.com/) prevede accesso API con [permessi granulari](https://developers.rms.teltonika-networks.com/pages/scopes.html). Per un [token personale](https://wiki.teltonika-networks.com/view/RMS_API_Credits) è richiesta autenticazione a due fattori. Fattibile in linea di principio. Prima di attivare verificare permessi minimi di lettura, disponibilità e frequenza dei campi, limiti e revoca. Non assumere accesso a contatori tunnel o regole SMS. Nessun token creato.


### H13, H14, H18 e H19 · Esercizio locale

- **H13** aggiorna ogni 10 secondi l’età in dashboard anche a pagina aperta. Distingue ultimo tentativo, ultimo successo, età JPEG, ultima variazione, CSV RMS, backup, contatori e verifica archivi. Dopo 180 s la sonda è scaduta. Le età non costituiscono un nuovo test remoto.
- **H14** registra ogni 5 minuti in SQLite la durata della richiesta HTTPS dal PC alla pagina Allsky, compresi TLS e lettura della pagina. Controlla stato 200 e riferimento all’immagine. Espone successi, mediana, 95° percentile e finestre mancanti su 24 ore. Primo ciclo pianificato riuscito alle 19:35:10. I ping e il traffico VPN derivano solo dalle letture autenticate disponibili nel registro SMS. Nessuna misura ICMP dedotta da HTTPS.
- **H18** genera ogni lunedì alle 09:00 un file Markdown locale per la settimana civile precedente. Include copertura, switch osservati, dati radio, VPN, ping disponibili, HTTPS e backup. Primo ciclo ordinario atteso il 21 dicembre. Anteprima parziale separata, nessun invio.
- **H19** ogni lunedì alle 08:50 confronta l’inventario, autentica e decifra in memoria, verifica SHA-256, leggibilità CSV, contenuto degli archivi e integrità dei database. Primo avvio tramite scheduler riuscito con 30 backup, 30 database inclusi e 8 CSV. Prove isolate superate per alterazione, file mancante e indisponibilità simulata della chiave. Nessun ripristino sul router.

Per ripristinare lo stato precedente fermare solo i tre nuovi task locali H14, H18 e H19 e ripristinare la versione salvata della sonda Allsky. Conservare database e ricevute. H11 e H17 restano proposte. Nessuna cancellazione automatica.

**Restano aperti** il verbale SMS dopo il 20 alle 16:12, la riconciliazione ho., i registri di alimentazione e la verifica su una settimana completa.

## Fotografia precedente · 19 dicembre alle 18:57

## Continuità dei servizi

L’ultimo controllo congiunto delle 18:34 ha rilevato RMS online, WAN cablata, tre risposte Starlink su tre e crescita RX/TX di entrambi i tunnel OpenVPN rispetto alle 17:12. Allsky ha restituito un fotogramma valido. Alla riapertura di RMS alle 18:57 il portale ha richiesto il login. Serve una nuova lettura autenticata per confermare lo stato corrente dei tunnel e della WAN. La scadenza della sessione amministrativa da sola non indica una caduta del router.

Nessuna variazione al router, alle notifiche, alle soglie o al percorso di rete. Nessuna prova di interruzione forzata.

## H-A · Evidenze e decisioni

### H01 · Raccolta locale

Situazione del 19 dicembre prima della convalida su J. Ultimo avvio Windows alle 18:10:30, prima del trasferimento. Tra le 18:47:28 e le 18:57:26 risultano 11 campioni Allsky validi su 11, 9 immagini distinte e intervallo massimo di 63 secondi. Il controllo temporaneo G03 è terminato dopo il rientro. Restano il controllo SMS e i due giornalieri.

**H01 conclusa il 23 dicembre 2026 · Raccolta su J convalidata dopo l’avvio ordinario di Windows del 22 dicembre alle 16:15:37 CET.** Nessun riavvio indotto. La raccolta Allsky ha registrato i primi due campioni validi alle 16:20:27 e 16:21:27. Fino alle 09:08:26 del 23 dicembre risultano 1.008 campioni validi su 1.008 registrati. Le ultime due immagini sono distinte. Attività pianificata con esito zero, dashboard aggiornata alle 09:08:29 e controllo SQLite in sola lettura superato. La chiave separata su H ha consentito di verificare la decifratura dei nuovi archivi.

Le ricevute derivano dalle due esecuzioni automatiche successive all’avvio. Gli orari nominali e quelli osservati differiscono di pochi minuti.

- **F-B delle 08:15.** Backup protetto alle 08:15:35, telemetria archiviata alle 08:16:46 e campione diagnostico alle 08:17:22.
- **G02–G03 delle 08:37.** Lettura alle 08:34:49, ricevuta alle 08:35:36 e backup di riscontro protetto alle 08:36:18.

La verifica riguarda la ripartenza della raccolta sul PC. Restano aperte la perdita delle regole SMS e la causale di limite dati non confermata sulla seconda SIM. Conservare le copie precedenti e mantenere la prova separata di recupero isolato nella [checklist di Manciano](Visita-Manciano.md).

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

