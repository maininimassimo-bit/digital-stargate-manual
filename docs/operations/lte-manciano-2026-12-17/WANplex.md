# WANplex a Manciano · Studio di fattibilità W01–W10

**DSG-NET-WP-01 · 18 dicembre 2026 · Revisione 1.0 · Studio documentale, nessuna modifica in produzione**

## Decisione proposta

**Sì alla prova separata con un RUTM51 europeo in prestito. Acquisto e migrazione restano sospesi.** Prima si misura quanto durano le interruzioni con il failover attuale. Se la continuità è già sufficiente, il costo e la dipendenza da un server esterno possono essere evitati. Se occorrono due operatori mobili contemporanei, passare al RUTM52 solo dopo aver dimostrato il valore del terzo percorso.

| Domanda | Esito |
|---|---|
| Si può attivare oggi sul RUT955? | No. Famiglia e firmware esclusi dai requisiti. |
| Si possono usare tre linee? | Il limite RMS è quattro interfacce. Servono due modem indipendenti oltre alla WAN Ethernet e la verifica delle interfacce selezionabili nel dispositivo specifico. |
| Si può garantire che la sessione astronomica resti aperta? | No. Va misurato il comportamento della sessione esistente quando cade una linea e quando cade il server. |
| Quale risultato giustifica il costo? | Riduzione misurata dei tempi di interruzione, nessuna perdita di controllo locale, rispetto delle soglie dati e recupero provato senza accesso al server di aggregazione. |

## W01 · Meccanismo e dati di partenza

Con il failover di Manciano Starlink trasporta normalmente il traffico. Con WANplex più linee possono trasportarlo nello stesso momento verso un server esterno che costituisce un punto di uscita comune. RMS gestisce l’associazione e mostra interfacce e traffico di sessione. Distinguere il piano di gestione dal percorso dati. Non assumere somma aritmetica delle velocità, duplicazione dei pacchetti, quote programmabili, indirizzo pubblico invariabile o continuità garantita della singola connessione. [Manuale WANplex](https://wiki.teltonika-networks.com/view/WANplex).

L’[audit RUT955 v1.4](Audit-router-2026-12-17.md) documenta il funzionamento ordinario di Starlink, RMS, OpenVPN e Allsky. La perdita fisica di Starlink non è ancora stata collaudata. I campioni radio sono storici e non simultanei.

| Ora CET | SIM | Banda | eNodeB | RSRP dBm | RSRQ dB | SINR dB |
|---|---|---|---:|---:|---:|---:|
| 17:36 | Iliad | B3 | 320310 | −110 | −17 | −5,7 |
| 18:16 | Iliad | B20 | 320080 | −109 | −20 | −13,1 |
| 18:13 | ho. | B1 | 67444 | −120 | −15 | −1,7 |

**Correzione dell’ipotesi iniziale.** Il campione 320310 appartiene a Iliad. Per ho. il rilievo verificato indica 67444. Celle differenti non provano indipendenza di alimentazione, sito o trasporto. Misurare ciascuna linea nelle stesse fasce orarie, con particolare attenzione all’upload notturno. Nessuna misura 5G disponibile. Il progetto deve funzionare anche in LTE.

## W02 · Compatibilità

Teltonika indica RUTX, RUTM e RUTC con RutOS almeno 07.26.1. Il RUT955 di Manciano usa RUT9XX_R_00.06.09.5. Escludere aggiornamenti incrociati e ripristini del suo archivio su modelli diversi. Le pagine firmware sotto indicate documentano una versione idonea per famiglia. Prima di ordinare chiedere conferma scritta di codice prodotto UE, disponibilità della funzione per quel codice, versione stabile consigliata, supporto residuo, licenze e combinazione di modem. Verificare in RMS con unità dimostrativa.

## W03 · Scelta del router

| Modello e fonte | Uso previsto | Valutazione |
|---|---|---|
| [RUTX11](https://wiki.teltonika-networks.com/view/RUTX11) · [firmware](https://wiki.teltonika-networks.com/view/RUTX11_Firmware_Downloads) | LTE Cat 6, due SIM a rotazione | Ciclo EOL avviato. Solo riuso. |
| [RUTX12](https://wiki.teltonika-networks.com/view/RUTX12) · [firmware](https://wiki.teltonika-networks.com/view/RUTX12_Firmware_Downloads) | Due modem LTE Cat 6, tre percorsi potenziali | Ciclo EOL avviato. Il [produttore](https://www.teltonika-networks.com/products/routers/rutx12) indica RUTM52 come sostituto. |
| [RUTX50](https://wiki.teltonika-networks.com/view/RUTX50) · [firmware](https://wiki.teltonika-networks.com/view/RUTX50_Firmware_Downloads) | 5G dual SIM, una linea mobile alla volta nel piano | Ciclo EOL avviato. Nessun vantaggio dimostrato rispetto al RUTM51 per il sito. |
| [RUTM50](https://wiki.teltonika-networks.com/RUTM50) · [firmware](https://wiki.teltonika-networks.com/view/RUTM50_Firmware_Downloads) | La wiki identifica il modello nordamericano | Escluso dalla distinta italiana in assenza di una variante UE documentata. |
| [RUTM51](https://www.teltonika-networks.com/products/routers/rutm51) · [firmware](https://wiki.teltonika-networks.com/view/RUTM51_Firmware_Downloads) | Starlink e un modem 5G/LTE, seconda SIM di riserva | Prima scelta per semplicità e costo. Durante lo switch SIM resta una sola WAN se Starlink è disponibile. |
| [RUTM52](https://www.teltonika-networks.com/products/routers/rutm52) · [firmware](https://wiki.teltonika-networks.com/view/RUTM52_Firmware_Downloads) | Due modem 5G con ripiego LTE | Per Starlink + Iliad + ho. simultanei. Verificare due interfacce mobili distinte in RMS e disponibilità di antenne per entrambi i modem. |

**Verifica impiantistica prima dell’ordine.** Confrontare con [inventario](../../chapters/22-inventario-asset-management.md) e cablaggio reale. Registrare tensione e picco di corrente sull’UPS, connettori e polarità, ingombro, dissipazione, fissaggio, porte Ethernet, eventuali seriali, I/O e GNSS. Verificare copertura B1/B3/B20 e B28 sul codice UE, bande 5G locali, numero di rami MIMO, cavi, attenuazione e protezioni. Non assumere compatibilità delle antenne attuali. Un’interfaccia critica mancante blocca la sostituzione.

## W04 · Server esterno e licenze

Il [manuale del servizio](https://wiki.teltonika-networks.com/view/WANplex) raccomanda 4 core e 8 thread, 16 GB RAM, NIC almeno 1 GbE e 10 GB liberi. Indica Linux, ad esempio Debian, Docker 29.4.3, systemd 247 e ss o netstat. Ricontrollare le versioni ammesse al momento della prova. Prevedere IP pubblico stabile raggiungibile, UDP 40000 predefinita configurabile e TCP 15095 in uscita verso RMS. Verificare con il fornitore instradamento UDP, limiti di transito, IPv4, copie e costi di uscita.

- Prova in UE con 8 vCPU e almeno 16 GB. Le vCPU condivise non garantiscono 4 core fisici. [Hetzner CPX42](https://www.hetzner.com/cloud-made-in-germany/) è un candidato dimensionale. Confrontare due sedi europee per RTT, perdita e jitter da tutte le WAN prima della scelta.
- A 100 Mbit/s utili continui si trasferiscono 32,4 TB in 30 giorni per direzione. Aggiungere overhead e verificare come si conteggia l’uscita. Misurare CPU e traffico in entrambe le direzioni, mantenendo almeno 30% di margine sul picco misurato.
- Gestione riservata, autenticazione forte, aggiornamenti, controllo dei log e copia cifrata. Installatore RMS e segreti esclusi dal repository. Monitorare da una rete indipendente. Non ospitare il server dietro lo stesso Starlink.
- RMS consente la scelta del server primario o secondario. Prima di accreditare l’alta disponibilità, provare caduta del primario, cambio di IP, tempi di ritorno e costo del secondo nodo in altra sede. Un secondo server da solo non garantisce continuità.

Secondo la [tabella crediti RMS](https://wiki.teltonika-networks.com/view/What_is_the_difference_between_Credits%2C_Management_packs%2C_Connection_data_packs%2C_and_company_data%3F) occorre un credito WANplex per dispositivo ogni 30 giorni, distinto dalla gestione. Il collegamento all’hub non richiede un pacchetto dati RMS. Restano i costi degli operatori e del server. Per la prova evitare il rinnovo automatico e registrare la scadenza.

## W05 · OpenVPN, IPStatico PRO e Allsky

Conservare il [percorso documentato nel capitolo 27](../../chapters/27-sistema-allsky.md) e il servizio [IPStatico PRO](https://ipstatico.pro/). Il client OpenVPN apre il tunnel verso il fornitore. Il visitatore usa la porta HTTPS condivisa assegnata. L’hub non sostituisce il contratto né autorizza una nuova pubblicazione.

1. In laboratorio usare un endpoint di prova separato. Non avviare contemporaneamente due client con l’identità di produzione. Verificare la disponibilità del secondo profilo e del certificato presso il gestore.
2. Verificare che il traffico verso l’hub percorra le WAN fisiche senza ricorsione. Controllare che il client OpenVPN usi l’uscita prevista e le risposte Allsky tornino nel tunnel corretto. Verificare NAT, DNS, MTU e MSS con trasferimenti grandi in entrambe le direzioni.
3. Dall’esterno controllare TLS, pagina, JPEG decodificabile con orario e hash nuovi, galleria e protezione delle aree riservate. Usare [Allsky](https://digitalstargate.freeddns.it:23232/allsky/) solo per i controlli in produzione autorizzati. Non esporre la WebUI o la LAN al server.
4. Provare una sessione persistente già aperta e una nuova durante ogni guasto. Registrare riconnessioni e variazioni dell’IP di uscita. Verificare separatamente il secondo tunnel esistente e la raggiungibilità RMS senza hub.

## W06 · Consumi Iliad e ho.

Il limite SMS non dice nulla sulla disponibilità di GB. Non risultano verificati plafond dati, rinnovi, uso in router, soglie di velocità o extra tariffari. Le quote sotto rappresentano scenari di traffico misurabile, non impostazioni garantite da WANplex.

**GB mobili = Mbit/s medi complessivi × ore × 0,45 × quota mobile × (1 + overhead).** Usare GB decimali, sommare upload e download. Per un’interruzione sostituire la quota ordinaria con 100% durante le ore di guasto. Se il modem è unico, attribuire tutti i GB alla SIM attiva nel periodo. Con due modem usare i contatori separati, senza ipotizzare automaticamente metà per ciascuno.

| Scenario su 30 giorni | Traffico utile | Quota mobile | GB mobili con 15% ipotetico |
|---|---:|---:|---:|
| Telemetria, 0,1 Mbit/s per 720 h | 32,4 GB | 10% | 3,73 |
| Uso misto, 1 Mbit/s per 720 h | 324 GB | 25% | 93,15 |
| Trasferimenti, 5 Mbit/s per 240 h | 540 GB | 50% | 310,50 |
| Solo emergenza, 2 Mbit/s per 24 h | 21,6 GB | 100% | 24,84 |

Esempio indipendente per Allsky con JPEG da 0,45 MB ogni minuto per un visitatore continuativo, senza cache. Il totale è 19,44 GB/mese prima dell’overhead. Con quota mobile 25% diventano 5,59 GB mobili. Non sommarli se il totale di rete li include già. Misurare separatamente sincronizzazioni e immagini scientifiche.

Per ogni SIM rilevare differenze dei contatori giornalieri e riscontro nel portale operatore per almeno sette giorni. Proiettare sul ciclo contrattuale, riservare almeno 24 h di emergenza e allertare al 50/75/90%. Se il traffico previsto supera il plafond meno la riserva, sospendere il bonding nella prova. Non affidare dati scientifici voluminosi al tunnel finché non è dimostrabile una separazione di traffico.

## W07 · Budget incrementale

Prezzi pubblici indicativi in euro IVA inclusa, consultati durante lo studio. Non costituiscono preventivo. Verificare codice UE, disponibilità e rinnovi al momento dell’ordine. Per il server si usa il prezzo di riferimento [OVHcloud VPS-4](https://www.ovhcloud.com/it/vps/) di 24,35 €/mese. La disponibilità in una sede UE al medesimo prezzo è da confermare. Non è il prezzo del CPX42. [Credito RMS](https://www.digitx.it/codice/c-rms_credit/brand-teltonika/id_prod-132945/) 4,27 €. Una copertura continua di 365 giorni richiede 13 crediti acquistati partendo da zero, tre anni circa 37, riutilizzando i giorni residui.

| Offerta hardware | Iniziale | 365 giorni incluso hardware | 36 mesi incluso hardware |
|---|---:|---:|---:|
| [RUTM51](https://www.digitx.it/codice/c-rutm51/brand-teltonika/id_prod-138909/) | 434,45 | 782,16 | 1.469,04 |
| [RUTM52](https://www.digitx.it/codice/c-rutm52/brand-teltonika/id_prod-138928/) | 1.277,17 | 1.624,88 | 2.311,76 |

Riferimenti di confronto EOL: [RUTX11](https://www.digitx.it/codice/c-rutx11/brand-teltonika/id_prod-132807/) 403,47 €, [RUTX12](https://computer.milano.it/teltonika-rutx12-rutx12000000.html) 675,25 €, [RUTX50](https://www.digitx.it/codice/c-rutx50/brand-teltonika/id_prod-132808/) 614,95 €.

- Pilota entro un mese di VPS e 30 giorni di licenza con apparato in prestito: 28,62 €. Se occorre anche un credito di gestione, 32,89 €. Confrontare con il prestito senza bonding, a parità di radio.
- Esercizio base con una macchina e un dispositivo: 292,20 € di hosting e 55,51 € di crediti nel primo anno. Un secondo server equivalente aggiunge 292,20 €/anno prima di eventuali ulteriori licenze. Con VPS tra 15 e 45 €/mese la parte ricorrente del primo anno varia da 235,51 a 595,51 €.
- Esclusi Starlink, SIM e IPStatico già in uso. Aggiungere gestione RMS se non trasferibile, differenziali tariffari, IP pubblico, traffico extra, assistenza, energia, installazione, alimentazione, antenne e cablaggi da quotare. Il sovrapprezzo hardware del doppio modem è 842,72 €.
- Confrontare il costo annualizzato con ore di osservazione effettivamente recuperate. Se il nuovo router è comunque necessario, confrontare sullo stesso hardware failover e bonding. Il costo marginale di quest’ultimo è principalmente il servizio ricorrente.

[Scenari numerici in CSV](wanplex-scenari.csv) · [Registro di prova vuoto](wanplex-collaudo.csv). Compilare il registro in area privata, pubblicare solo valori aggregati.

## W08 · Architettura e rischi

```text
LAN operativa ─ router candidato ─┬─ WAN Ethernet / Starlink ───┐
                                 ├─ modem 1 / Iliad ───────────┼─ hub UE ─ Internet
                                 └─ modem 2 / ho. (RUTM52) ────┘
RUTM51: ho. subentra a Iliad sullo stesso modem.
Ingresso Allsky: visitatore → IPStatico PRO → OpenVPN → inoltro VPN → Allsky.
```

| Guasto | Conseguenza da verificare | Contromisura e criterio |
|---|---|---|
| Hub o licenza indisponibili | Uscita bloccata pur con WAN sane | Provare instradamento diretto e gestione indipendente. Senza recupero locale ripetibile, fermare la migrazione. |
| LTE debole o congestionato | Jitter, ritrasmissioni e costo dati | Confrontare con Starlink da solo, escludere dal progetto i percorsi che peggiorano la sessione. |
| Router o alimentazione comuni | Caduta contemporanea di tutte le linee | UPS dimensionato e RUT955 pronto al ripristino fisico. Il bonding non elimina il guasto locale comune. |
| NAT e tunnel sovrapposti | Accesso Allsky parziale o risposte asimmetriche | Test di ritorno, MTU, certificati e JPEG nuovi da una rete indipendente. |
| Perdita del controllo remoto | Impossibilità di mettere in sicurezza la cupola via rete | Prima della prova verificare localmente gli interblocchi e la chiusura autonoma. Sospendere acquisizioni e mantenere presidio. |

**Alternativa transitoria.** RUT955 come uscita Ethernet di laboratorio verso il nuovo dispositivo, solo su rete separata e senza doppio DHCP. Introduce NAT aggiuntivo, dipendenze e un apparato legacy. Non può essere il terminale WANplex. Per la migrazione è preferibile conservarlo integro come riserva fisica.

## W09 · Piano di migrazione e collaudo

Le seguenti sono prove proposte, non eseguite. Nessuna autorizzazione di acquisto, interruzione, attivazione licenze o cambio rete è implicita nello studio.

### Preparazione remota

- [ ] Ottenere conferma del codice UE, delle combinazioni di interfacce, della licenza separata, dei limiti del server secondario e del comportamento senza hub. Richiedere preventivi per apparato in prova, antenne, VPS e assistenza.
- [ ] Verificare offerte SIM, misure radio e registro guasti. Raccogliere almeno 72 ore di riferimento per ciascuna configurazione, includendo due notti e una fascia di punta. Estendere a sette giorni per stimare i consumi.
- [ ] Preparare rete di banco separata con credenziali di test, WAN di prova, gestione indipendente e client esterno. Ricostruire solo i servizi necessari. Nessun caricamento del backup legacy sul nuovo modello.
- [ ] Provare prima il router nuovo in failover semplice, poi a due percorsi aggregati, infine a tre solo con due modem e consenso sui costi. Ripetere gli stessi carichi e usare UTC nel registro.

### Sessione presidiata a Manciano

- [ ] Operatore in sito con accesso cablato e alimentazione verificata. Cupola sicura, acquisizioni ferme, nessun intervento simultaneo su Wi-Fi o watchdog. Annotare cavi e porte. Verificare backup cifrato recente e disponibilità del RUT955 originale.
- [ ] Misurare prima il failover esistente. Provare sul banco perdita e ritorno di Starlink, guasto mobile, cambio SIM, degrado senza perdita di link, arresto hub e indisponibilità simultanea, in quest’ordine. Non simulare il guasto totale sull’impianto in osservazione.
- [ ] Per ciascun evento fare tre ripetizioni, compreso il ritorno. Campionare una sessione TCP persistente ogni secondo, RTT, perdita e jitter, aggiornamento RMS, stato di entrambi i tunnel, traffico e immagine da rete esterna. Non usare solo ping o un JPEG in cache.
- [ ] Prima di trasferire il servizio spegnere il client VPN precedente e separare i due DHCP. Ricreare le sole regole necessarie. Dopo ogni modifica verificare Starlink, RMS, OpenVPN e Allsky. Sorvegliare il ritorno automatico e l’assenza di oscillazioni per almeno 30 minuti.

### Soglie proposte per decidere

| Indicatore | Criterio di accettazione del pilota |
|---|---|
| Caduta di una sola WAN con altra sana | In tutte le ripetizioni nessun reset TCP o nuova autenticazione OpenVPN. Pausa massima 5 s e riduzione almeno del 50% rispetto al failover se il riferimento supera 5 s. |
| Servizi | RMS aggiornabile entro 120 s, pagina e JPEG HTTP 200 con TLS valido, nuovo fotogramma entro due cadenze effettive della camera. |
| Prestazioni | RTT al 95° percentile con tutte le WAN sane entro +30 ms rispetto alla migliore linea stabile, perdita inferiore a 1%, upload sufficiente al picco operativo con margine 30%. |
| Hub e ripristino | Gestione alternativa e uscita diretta entro 120 s nella prova di guasto hub. Ripristino fisico del RUT955 provato entro 15 minuti. |
| Costi e sicurezza | Plafond rispettati con riserva, nessuna nuova esposizione amministrativa e controlli locali sempre disponibili. |

**Ritorno alla configurazione precedente.** Arrestare il test al primo rischio per il controllo locale, perdita della gestione alternativa, esposizione indesiderata o fallimento dei criteri. Isolare il candidato, arrestare i client duplicati, ricollocare SIM, antenne e cavi etichettati sul RUT955, riattivare il solo gateway originale e verificare DHCP, DNS, Starlink, RMS, entrambe le VPN, Allsky e automazione. Usare il backup solo se necessario sul dispositivo compatibile. Terminare le risorse cloud di prova dopo aver raccolto le misure e verificare che non restino rinnovi.

## W10 · Tracciabilità e decisione successiva

Documento collegato all’[indice LTE](index.md), al [capitolo rete](../../chapters/05-infrastruttura-rete.md) e all’audit del 17 dicembre. I prezzi sono riferimenti pubblici, le soglie sono proposte progettuali. Le misure andranno registrate durante il pilota. La decisione successiva è autorizzare un pilota isolato solo dopo aver verificato le offerte dati e la disponibilità di hardware UE in prestito. Se il vantaggio rispetto al failover resta marginale, mantenere il failover ed esaminare separatamente il rinnovo del router.
