# Manciano · F-A · Monitoraggio e diagnosi

18 dicembre 2026 · Orari CET. [Checklist di campo](Visita-Manciano.md) · [Mediane LTE](FA-LTE.csv) · [Studio precedente](E05.md). Rilievo in produzione senza test distruttivi. F03 e attivazioni permanenti escluse.

## F02 e F05 · Due punti di osservazione

| Ora | Verifica da RMS sul router | Esito |
| --- | --- | --- |
| 19.19.20 | Starlink via Ethernet verso Cloudflare | 3/3, media 22,66 ms |
| 19.24.24 | Stessa uscita verso Google | 3/3, media 28,72 ms |
| Entrambe | RMS, uptime, due processi VPN | Online cablato, da 5h27 a 5h32, PID invariati e contatori RX/TX crescenti su entrambi |

La pagina locale Starlink risponde con titolo corretto e richiede JavaScript. Due risposte ICMP su due, media 1,90 ms sul percorso locale. Nessuna misura diretta di ostruzioni, uptime antenna, aggiornamenti, consumi o temperature. Acquisire in sito le statistiche dell’antenna con data e fuso. Il tempo di attività del RUT955 non misura quello dell’antenna.

Il secondo punto di osservazione ha interrogato il servizio pubblico Allsky. La sua indipendenza fisica dalla WAN va verificata. Per F-B usare un nodo esterno fuori dalla VPN e un agente LAN. Ogni 60 s confrontare due mete IP, risposta DNS e applicazione. Separare percorso primario e riserva. Se fallisce solo il nome verificare i resolver. Se la LAN acquisisce immagini ma l’esterno no, controllare inoltro e tunnel. Se mancano entrambi i punti, verificare prima l’alimentazione e l’ultimo contatto RMS. Campionamento RMS indicativo di 5 minuti, insufficiente per rilevare da solo guasti brevi.

## F08 e F09 · Priorità di rete

**WAN e LAN usano la stessa sottorete IPv4 /24.** Due rotte connesse confermate. Il gateway WAN passa dal lato Starlink e la destinazione Allsky dal lato LAN nelle interrogazioni di routing. Non si può escludere un conflitto per altri indirizzi. Prima di rinumerare inventariare prenotazioni, apparati statici e spenti, gateway, inoltri, VPN, accessi di emergenza e possibilità di ritorno via cavo. Preparare su banco un prefisso libero anche rispetto alle reti VPN. Nessuna variazione da remoto.

Sei prenotazioni, due voci nel file dei lease, sei vicini ARP completi in LAN e tre client associati al primo AP, zero al secondo. Insiemi sovrapposti. Sette apparati distinti per IP nella scheda privata, uno generico da identificare e una prenotazione senza riscontro ARP. La cache non certifica disponibilità né assenza di duplicati.

Risolti tramite percorso ordinario dominio Allsky, destinazione RMS legacy e sito del watchdog. Una prova sequenziale ha superato i dieci secondi del task. Nella ripetizione parallela i tre server automatici hanno restituito il nome Allsky. Tempo approssimativo fino a fine comando 0,27 s per il gateway e 5,08 s per ciascuno degli altri due. Possibili attese per famiglie di indirizzi o ritentativi. Non è una misura del solo tempo DNS. Una seconda coppia sullo stesso operatore non assicura indipendenza. Ripetere query A e AAAA separate con cache calda e fredda, almeno 20 prove per linea. Se cade il primario verificare per nome VPN, RMS e Allsky dopo cambio WAN. Non cambiare resolver prima di misurare il comportamento effettivo.

## F01 e F10 · Registri e alimentazione

Primo candidato per il ricevitore Syslog locale è l’host Allsky, presente in ARP con applicazione attiva. Qualificarlo solo se acceso continuativamente, con memoria di massa separata o resistente alle scritture, almeno il doppio dello spazio stimato per 30 giorni e acquisizioni invariate sotto carico. EAGLE3 è visibile ma dipende dalle sessioni osservative. Non è stato identificato un NAS dedicato. Preferire un nodo separato se disponibile. Perdita della VPN esclude il PC remoto come unico archivio. [Trasporto e prova di recupero](E05.md).

TecnoManager dispone di campioni di tensione, eventi batteria e guasto. Le 108 letture precedentemente esaminate non sono attribuibili a Manciano senza identificazione fisica. Collegare privatamente dispositivo, agente e presa. Convertire gli istanti in UTC, conservare ora di ricezione e scostamento, correlare eventi da 5 minuti prima a 5 minuti dopo ogni riavvio con uptime degli altri carichi. Per Wget estendere a 75 minuti prima. Segnalare le lacune come dato mancante. Nessun comando di spegnimento o prova di distacco.

## F04 e F11 · Avvisi

Due regole SMS abilitate, una per direzione, impronta identica al ripristino E02 nelle due letture e nei backup. Nessuna regola email o RMS di switch nel file, nessun cron di ritentativo messaged osservato. I valori 20 e 22 del registro storico non sono utilizzabili come quote mensili. La tabella temporanea corrente non ha restituito righe. Consumo residuo e recapito da verificare. Nessun SMS provocato.

| Evento | Apertura proposta | Rientro |
| --- | --- | --- |
| Cambio SIM | Solo SMS esistente, verificare duplicazioni oltre due cambi in un’ora | Nessuna email |
| Regole SMS variate | Impronta ogni 5 min e dopo boot, conferma con seconda lettura | Due controlli coerenti, nessuna autoriparazione |
| RMS assente | Due campioni consecutivi mancanti | Nuovo contatto e uptime |
| Tunnel o Internet | Tre controlli negativi a 60 s con verifica indipendente | Cinque positivi |
| Allsky | Immagine ferma oltre due cicli attesi più margine | Due nuovi JPEG |
| Riavvio o GPS | Calo uptime confermato o riepilogo GPS giornaliero | Verifica della causa o fix valido |

Canale esterno separato da scegliere in F-B. Una chiave per sito, apparato e incidente. Una sola apertura e un solo rientro. Se cade la WAN aggregare gli effetti sui servizi. In manutenzione sospendere gli avvisi, conservare le misure. Nessuna automazione attivata.

## F06 · OpenVPN

Il profilo legacy richiede il file locale di autenticazione e richiama il servizio HTTPS. Lo script distingue l’istanza RMS e ha intervallo predefinito di 120 secondi. Errori alle 19.22.09 e 19.24.09, 11 righe per il file assente su 1.843 righe nel buffer campionato. Il rapporto non misura CPU o memoria. RMS Management esegue task ed export, RMS Connect ha raggiunto il login nella prova E04, i due tunnel dati sono separati. Nessun test di un nuovo hub RMS VPN. Il backup operativo non è una configurazione di fabbrica. Manca una procedura del produttore che confermi la generazione delle credenziali su questa revisione.

**Bozza per Teltonika, non inviata**

> On a legacy RUT955 7V running 6.09.5, teltonika_auth_service retries every 120 seconds because its authentication file is missing. RMS management, temporary WebUI access up to login and two separate data tunnels work. Is this profile expected to remain enabled? Which service provisions the file, and when? Can we restore or stop only this instance without restarting other tunnels? Please provide the supported procedure and rollback for this hardware revision.

Prima di intervenire verificare accesso cablato, esportare il profilo e salvare lo stato dei tunnel. Applicare solo la procedura confermata per l’istanza. In caso di regressione ripristinare la sua configurazione e verificare separatamente gestione, accesso WebUI e dati. Nessuna credenziale ricreata.

## F07 e F13 · Allsky e dashboard

Pagina e JPEG con HTTP 200 e TLS verificato, certificato con scadenza 25 aprile 2027 UTC. Fotogrammi decodificati 1936 × 1096 delle 19.23.12 e 19.24.18, hash diversi e luminanza media su 255 di 26,25 e 24,88. Due osservazioni non fissano una soglia di buio. Usare cadenza ed esposizione distinte fra giorno e notte. Se il file è immobile, verificare prima processo, spazio e file locale, poi il percorso VPN. Processi e disco della camera non misurati direttamente.

Il prototipo HTML privato mostra lo stato campionato e consente di filtrare per SIM, fascia e criterio di ordinamento. Non aggiorna i dati da solo. La versione operativa richiederà autenticazione e indicazione esplicita di dati scaduti. [Dimostrazione con dati sintetici](FA-demo.html).

## F12 · Backup

Archivi RMS delle 19.18.49 e 19.24.39 cifrati AES-256-GCM. Decifratura, SHA-256, lettura gzip e confronto di 192 percorsi. Cambia solo il database delle statistiche. Archivi, chiave e inventario esclusi dal repository.

Per F-B si propone acquisizione giornaliera fuori sessione e prima delle modifiche, copia cifrata fuori macchina, chiave separata, 7 giornalieri, 4 settimanali e 12 mensili. Confrontare tutte le configurazioni, classificare separatamente i dati dinamici e segnalare l’assenza di una copia valida entro 26 ore. Se fallisce la verifica preservare l’ultima copia buona. Prima di eliminare vecchie copie richiedere verifica della replica. Prova trimestrale su ricambio isolato senza duplicare identità.

## F14 · Campagna LTE

[Mediane per cella e fascia](FA-LTE.csv). Delle 2.239 righe RMS, 2.008 ricadono nelle ultime 168 ore fino al 18 dicembre alle 19.18.24 CET. Prima misura l’11 alle 19.21.09. Tutte indicano WAN cablata. Intervallo massimo 601 s. SIM1 in 1.982 letture, SIM2 in 26. Otto variazioni di SIM, 768 variazioni di ECI e 671 variazioni dell’identificatore eNodeB fra osservazioni consecutive, inclusi cambi operatore. Non sono conteggi completi delle commutazioni reali.

| eNodeB | Campioni | RSRP dBm | SINR dB |
| --- | ---: | ---: | ---: |
| 320080 | 650 | −109 | −12,1 |
| 320008 | 589 | −121 | −6,9 |
| 320310 | 45 | −114 | −5,9 |
| 67444 su SIM2 | 26 | −114 | −5,3 |

320080 è più frequente e potente ma ha qualità inferiore a 320310 nel campione. Non selezionare la direzione sul solo RSRP. La diversa numerosità impedisce di scegliere l’operatore. Le fasce 08–20 e 20–08 sono convenzioni orarie. Non sono disponibili in questo export lo storico di banda, il meteo o l’upload.

Ripetere per sette giorni prima della visita con telemetria RMS esistente ogni cinque minuti. Attesi circa 2.016 intervalli. Annotare lacune superiori a dieci minuti, ingressi e uscite di cella, SIM e PLMN. Calcolare eNodeB come parte intera di ECI diviso 256. Incrociare banda e meteo solo se disponibili con ora certa. Esportare e cifrare i dati grezzi. Confrontare le mediane per fascia con questa base e ripetere sul posto i test di upload senza blocchi di banda.
