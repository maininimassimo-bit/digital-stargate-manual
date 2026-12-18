# Manciano · F-B · Monitoraggio operativo

18 dicembre 2026 · Ore CET. [Checklist di campo](Visita-Manciano.md) · [Rilievo F-A](FA.md) · [Cronologia dell’avvio](TerB.md).

## Risultato prioritario · due apparati ripartiti nello stesso minuto circa

Il kernel del router conferma l’avvio alle **13.51.50**. Sottraendo l’uptime pubblicato dal Raspberry Pi Allsky all’ora di generazione della sua telemetria, cinque campioni fra le 23.25 e le 23.29 collocano l’avvio apparente del Pi fra **13.52.04 e 13.52.06**. Il primo campione riporta 9 h 33 min 01 s alle 23.25.07. È una stima condizionata da sincronizzazione degli orologi e intervallo di aggiornamento del sensore.

La coincidenza rende prioritario controllare l’alimentazione condivisa, eventuali prese comandate e automazioni di riavvio. Il solo watchdog del router non spiega il riavvio del Pi in assenza di una dipendenza ulteriore. Il dato non dimostra un blackout. Verificare in sito il registro del boot precedente del Pi, gli eventi UPS e le azioni sulle uscite fra le 13.49 e le 13.55. Confrontare anche uptime Starlink ed EAGLE. I dati TecnoManager restano privi di associazione fisica confermata.

## Continuità dei servizi

| Ora | Starlink via Ethernet | RMS e OpenVPN |
| --- | --- | --- |
| 23.22.03 | 3 risposte su 3, media 20,23 ms | RMS operativo, due processi VPN |
| 23.27.50 | 3 su 3 su seconda destinazione, media 30,67 ms | RMS online su cavo, stessi due processi, RX e TX crescenti su entrambi |

Il Pi ha risposto a due sonde LAN su due. Allsky esterna ha restituito immagini con hash differenti. Nessun test di disconnessione o commutazione. I controlli puntuali non escludono microinterruzioni. Nessuna variazione rilevata nei file di indirizzamento, watchdog e VPN.

## FB01 · Piano di separazione, non applicato

Due rotte connesse /24 identiche persistono su LAN e WAN, con eccezione specifica per il gateway WAN. Il percorso al Pi usa la LAN. La scheda privata propone una /24 alternativa senza riferimenti nel backup, conserva gli ultimi ottetti come ipotesi e mappa sette indirizzi rilevati, sei prenotazioni e dipendenze in DHCP, firewall, rete e GPS.

1. Prima della finestra confrontare il candidato con tutte le rotte dei client, incluse le rotte VPN per singolo host, reti ospiti, apparati spenti e IP manuali. Scartare il candidato se si sovrappone. Distinguere il gateway a monte dai riferimenti LAN nel firewall.
2. Provare su banco con apparato isolato, gestione cablata e indirizzo di recupero. Verificare pool, prenotazioni, inoltri, riferimenti GPS, client, tunnel e accesso alla cupola. Pianificare a parte le eventuali modifiche VPN.
3. In sito procedere solo dopo approvazione dedicata, fuori acquisizione e con responsabile locale. Se un servizio critico non rientra, sospendere e ripristinare i parametri precedenti da console locale, inclusi quelli dei client. Ricontrollare entrambi i percorsi prima di lasciare il sito.

## FB02 e FB07 · Sonda e cruscotto privati

Il processo sul PC interroga ogni minuto via HTTPS la pagina pubblica, il fotogramma e la [telemetria Allsky](../allsky-live-panels.md). Controlla intestazioni, decodifica JPEG quando cambia la data, hash, luminosità, esposizione, temperatura, RAM, spazio e uptime. Nella verifica iniziale sono stati osservati quattro hash distinti. Il percorso pubblico è monitorato dal PC, senza attestazione di indipendenza fisica dell’ultimo miglio.

La soglia iniziale per l’immagine ferma è il maggiore fra 240 s e tre esposizioni. Dopo tre esiti negativi consecutivi compare un allarme locale. Il cruscotto HTML si aggiorna ogni 60 s e segnala campionamento scaduto dopo 180 s. Conserva fino a 30 giorni di metadati in SQLite. Nessun archivio di immagini. Nessun server web aperto. L’accesso è quello del PC locale. I dati RMS e LTE sono campioni datati, evidenziati dopo 15 minuti. Il test manuale dei tunnel non viene presentato come misura continua.

Per sospendere la sonda disabilitare l’attività Windows **DigitalStarGate-FB-Allsky**. Per riprenderla riabilitarla e controllare che ora e fotogramma avanzino. La raccolta richiede computer disponibile, sessione utente attiva e rete. Nessun avviso esterno dalla sonda.

## FB03 e FB06 · Integrità e backup

In RMS la selezione del solo router mostrava già periodicità giornaliera. La finestra indica mezzanotte UTC, massimo dieci copie periodiche e possibile omissione dei duplicati. [Azioni RMS](https://wiki.teltonika-networks.com/view/RMS_Actions_menu). Non è stata modificata. La cifratura verificata riguarda le copie locali.

Export iniziale delle 23.21.21 e finale delle 23.28.06. AES-256-GCM, chiave separata, decifratura, SHA-256 e lettura dei 192 percorsi. Varia solo il database statistico. Il controllo confronta il file delle notifiche con l’impronta delle due regole SMS approvate. Superate la prova positiva e la prova negativa con la precedente configurazione vuota. Nessuna email di switch, nessuna nuova regola RMS di invio, nessun ritentativo messaged osservato in cron. Recapito da verificare al prossimo switch reale.

Automazione locale Codex **Manciano F-B · backup cifrato, SMS e telemetria RMS**, giornaliera alle 08.15. Esegue un nuovo export con sessione RMS valida, importa e verifica backup e storico, segnala gli impedimenti in chat. La verifica SMS avviene a ogni importazione, senza autoripristino. L’importatore è stato provato su dati reali. Il primo ciclo pianificato resta da osservare. Se il portale richiede login, ripristinare la sessione nel browser interno prima della nuova esecuzione. La copia locale non sostituisce una replica fuori macchina. Non è prevista cancellazione automatica degli archivi cifrati. Sospensione separata dalla sezione Automazioni del dispositivo.

## FB04 · Candidato Syslog

Pi raggiungibile con circa 85,1 GiB liberi, RAM utilizzata 9,3–9,5% e temperatura CPU 40,9–41,9 °C nel primo intervallo. Il dato RAM non misura il carico CPU. La vicinanza degli avvii costituisce un rischio di perdita contemporanea dei log. **Qualificazione sospesa per l’uso come unico ricevitore.** Nessun listener installato.

Prima di abilitarlo verificare tipo e usura del supporto, scritture e latenza di acquisizione per almeno un ciclo giorno/notte. A titolo di dimensionamento, 10 messaggi/s da 500 byte per 30 giorni richiedono circa 12,1 GiB grezzi. Riservare il doppio e spazio separato per le immagini. Richiedere copia indipendente, prova di interruzione su banco, controllo della ripresa e registrazione senza credenziali.

## FB05 · Diagnostica DNS

Richieste DNS UDP separate per il nome pubblico Allsky tramite percorso cablato. Le statistiche sono in millisecondi, con p95 al 19º valore ordinato su 20.

| Resolver e tipo | Risposte valide | Min | Mediana inferiore | p95 | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gateway WAN A | 20/20 | 52 | 96 | 132 | 144 |
| Gateway WAN AAAA | 20/20 | 51 | 57 | 93 | 100 |

Le risposte AAAA sono senza indirizzo, con codice di successo. I due resolver forniti dal collegamento mobile vengono instradati su Starlink durante la prova. Per ciascuno, 20 richieste A e 20 AAAA senza risposta valida entro 85 ms, soglia esplorativa breve. Una seconda richiesta per tipo e server non ha ricevuto risposta entro 1,5 s. I tempi di circa 5 s di nslookup in F-A non dimostrano ridondanza. Non dedurre un guasto su LTE. Ripetere su uscita mobile presidiata con timeout uniforme, distinguendo dati in cache e nuove interrogazioni. Nessun cambio DNS.

## FB08 · Telemetria LTE

Monitoraggio dinamico RMS già attivo, cadenza osservata circa 5 minuti. L’export di 566 letture dalle 00.03.20 del 17 dicembre alle 23.24.21 del 18 indica sempre WAN cablata e un calo di uptime. Ultimo campione SIM1, eNodeB 320336, RSRP −126 dBm e SINR −8,5 dB. Non equivale a una prova di traffico sulla riserva.

Il CSV viene cifrato e il campione più recente alimenta il cruscotto a ogni importazione giornaliera. Per lo stato corrente consultare Monitoring history in RMS. Per confronti su più export eliminare i duplicati per istante UTC prima delle aggregazioni. [Base statistica di sette giorni](FA-LTE.csv).
