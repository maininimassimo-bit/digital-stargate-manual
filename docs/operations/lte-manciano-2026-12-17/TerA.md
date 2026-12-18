# Manciano · B2-B1 ter-A

18 dicembre 2026 · Ore CET. Diagnostica senza modifiche al router. [Checklist](Visita-Manciano.md) e [riferimento precedente](Cbis.md).

**Aggiornamento delle 16.25** · [Ripristino delle sole regole SMS](TerB.md). I dati seguenti descrivono lo stato precedente.

## D03 · Avvisi da considerare indisponibili

Il backup delle 11.22 conteneva quattro regole. Nei due export delle 15.45 e 15.50 il file occupa un byte. Alle 15.47 e 15.49 UCI restituisce zero regole. Il demone eventi è attivo ma mancano sia le due azioni SMS sia le due azioni RMS. Nessuna azione email in quel file. Il failover è separato e resta abilitato. Non usare il silenzio degli avvisi come prova di stabilità.

Dall’uptime RMS risulta un avvio alle 13.51.56 circa. Il file risulta modificato alle 13.53. La successione temporale non dimostra la causa. Dopo l’avvio RMS osserva SIM2 alle 14.16 e SIM1 alle 14.46. Sono istanti di campionamento. Recapito, contatori e coda degli SMS restano da accertare. Conservare il backup Cbis finale come fonte delle sole quattro regole. Prima di ripristinarle, verificare chi riscrive il file e se le azioni RMS innescano nuovamente ritentativi. Richiesta approvazione separata. Nessun riavvio di prova da remoto.

## D04 e D05 · WAN e commutazione

Export RMS di 1.050 osservazioni dal 15 dicembre 00.02 al 18 dicembre 15.47. Nelle ultime 72 ore, 860 campioni cablati su 860, 834 su SIM1 e 26 su SIM2, otto cambi di slot osservati e un riavvio. Intervallo massimo nell’export 601 s. Le 14 diminuzioni del contatore di durata della connessione includono cambi SIM. Non equivalgono a 14 cadute Starlink.

| Ora | Uscita cablata | Risposte | RTT minimo / medio / massimo in ms |
| --- | --- | --- | --- |
| 15.47 | Google DNS | 3/3 | 37,8 / 44,1 / 49,4 |
| 15.49 | Cloudflare | 4/4 | 20,7 / 22,3 / 25,9 |

Variazione assoluta media tra RTT consecutivi rispettivamente 7,95 e 1,74 ms. Le sonde brevi non misurano il jitter di 72 ore. RMS non registra qui microinterruzioni, RTT continuo o riconnessioni dei singoli tunnel. Nessun test di saturazione.

WAN priorità 100 e riserva 99, controlli ogni 10 e 5 s, timeout 2 s, tre insuccessi e tre recuperi, medesima singola destinazione ICMP. Possibile falso positivo comune. Verificare su banco il supporto di più destinazioni e la logica di consenso prima di variare le soglie. Controllo SIM ogni 60 s, timeout 2 s, primo rientro dopo 30 min. Controllo watchdog web pianificato ogni 5 min. Tenere separati i tre meccanismi e correlare i log del riavvio con alimentazione e watchdog prima di cambiare i timer.

## D01 e D07 · Accessi e risorse

Due processi OpenVPN con PID invariati e contatori in aumento fra le due letture. RMS online su cavo, due comandi e due esportazioni riusciti. Il profilo di autenticazione ausiliario continua a segnalare il file mancante sei volte dalle 15.38.04 alle 15.48.04 a distanza di 120 s, coerente con lo script già esaminato in C02. Non è isolabile il consumo del singolo tentativo. L’accesso tramite task RMS funziona, la precedente sessione proxy è scaduta o indisponibile. Non è dimostrato che il profilo sia superfluo. Prima di D02 ottenere da Teltonika conferma del provisioning legacy e provare una nuova sessione alternativa. Nessun riavvio globale o creazione di credenziali.

CPU RMS 14,33%, modem 46 °C, carico a un minuto da 0,53 a 0,19. RAM disponibile 92.540 su 125.984 KiB, overlay libero 1.264 su 2.944 KiB. Nessuna saturazione nelle letture. Evitare registrazione continua su flash. La causa del riavvio resta aperta.

## D06 e D08 · Pubblicazione e tempo

Risoluzione dal router e dal client esterno. Pagina e JPEG HTTP 200 con TLS valido fino al 25 aprile 2027 UTC, due immagini 1936 × 1096 con hash diversi alle 15.50.33 e 15.52.36. La [ricostruzione Allsky](Audit-router-2026-12-17.md) documenta IPStatico PRO, OpenVPN e inoltro dedicato. Il vecchio DDNS del router usa un altro nome. Titolare dell’aggiornamento esterno ancora da confermare. DNS WAN automatico, indipendenza dei resolver da verificare al cambio linea.

Client e server orari attivi, quattro nomi del pool europeo, intervallo 3.660 s, CET/CEST. UTC coerente al secondo con l’avvio dei task entro i tempi di esecuzione. Offset NTP preciso, ultimo aggiornamento riuscito e client LAN dipendenti non documentati. Verificare sui PC di acquisizione prima di cambiare sorgente. Nessuna correzione manuale.

## D09 · Vincolo hardware

**Escludere RutOS 7 su questo esemplare.** RMS riporta revisione 1105 e codice prodotto della famiglia 7V. La [nota ufficiale del produttore](https://wiki.teltonika-networks.com/view/RUT955_Firmware_Downloads#Notes) esclude esplicitamente questa serie. La proposta RMS 7.6.23 non è applicabile. Installata 6.09.5, ultima legacy elencata. Il [Security Centre](https://www.teltonika-networks.com/support/security-centre) indica per CVE-2026-82104 un intervallo RutOS 7 che non comprende questa versione. Ciò non garantisce copertura della serie legacy. Configurazioni firewall e VPN invariate rispetto a Cbis, L2TP mantenuto. Preparare apparato sostitutivo compatibile con il progetto WANplex, ricreare e collaudare i servizi su banco senza importare alla cieca il backup legacy.

## D10 · Recupero e monitoraggio

Due archivi privati AES-256-GCM delle 15.45.52 e 15.50.08, verificati con decifratura, SHA-256, gzip e lettura dei 192 file. Differisce solo il database delle statistiche. Entrambi documentano lo stato senza regole. Chiave su unità separata dello stesso PC. Serve una copia fuori macchina. Nessun ripristino in produzione.

1. In caso di perdita di accesso verificare da rete indipendente DNS, TLS e freschezza JPEG. Controllare ultimo contatto RMS, WAN, uptime e traffico di ciascun tunnel.
2. Con RMS disponibile acquisire prima i log, distinguere problema WAN, VPN o applicativo. Con RMS assente usare il percorso VPN già verificato. Se entrambi indisponibili passare al presidio locale via Ethernet e verificare UPS, alimentazione e collegamenti. Evitare riavvii alla cieca.
3. Provare recupera.py senza estrazione e ripristino solo su hardware compatibile isolato. Evitare doppie identità. Validare accessi, quattro regole, WAN, VPN e immagini prima del ritorno in servizio.

| Segnale proposto | Verifica prima di intervenire |
| --- | --- |
| RMS assente oltre 5 min o VPN oltre 2 min | Seconda via di accesso, uptime e log |
| WAN assente su più destinazioni | Verificare riserva, DNS e traffico |
| Più di due switch in un’ora o SMS all’80% | Contatori, regole e coda |
| JPEG invariato oltre due cicli | Acquisizione locale e inoltro |
| RAM disponibile sotto 15% o certificato entro 30 giorni | Trend o rinnovo pianificato |
| GPS senza fix dopo ripristino | Confrontare NMEA e antenna |

Soglie proposte, nessun allarme permanente attivato. Un solo avviso per incidente e uno di rientro. Per soglie inferiori alla cadenza RMS serve una misura più frequente.
