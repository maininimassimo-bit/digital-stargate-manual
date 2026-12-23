# Capitolo 22 – Inventario tecnico e Asset Management

**Codice documento:** DSG-TM-001-22  
**Revisione:** 0.5 — integrazione Pegasus PPB Allsky verificata il 07/12/2026

## 22.1 Scopo

Questo capitolo definisce l'inventario ufficiale dei componenti dell'osservatorio e le regole per la gestione del loro ciclo di vita.

## 22.2 Categorie di asset

- struttura e cupola;
- alimentazione e rete;
- computer e storage;
- montatura;
- ottiche;
- camere;
- filtri e ruote portafiltri;
- fuocheggiatori;
- sensori e accessori;
- software, licenze e firmware.

## 22.3 Codifica asset

Formato:

```text
DSG-<CATEGORIA>-<NUMERO>
```

Esempi:

```text
DSG-NET-001
DSG-PC-001
DSG-MNT-001
DSG-OTA-001
DSG-CAM-001
```

## 22.4 Scheda asset minima

| Campo | Descrizione |
|---|---|
| Asset ID | identificativo univoco |
| Produttore | marca |
| Modello | modello commerciale |
| Numero di serie | seriale |
| Data installazione | data messa in servizio |
| Posizione | ubicazione fisica |
| Firmware | versione |
| Driver | versione |
| Stato | operativo, riserva, guasto, dismesso |
| Ultima manutenzione | data |
| Prossima manutenzione | data |

## 22.5 Inventario iniziale

| Asset ID | Componente | Modello | Stato |
|---|---|---|---|
| DSG-NET-001 | Connettività/router primario | Starlink, servizio residenziale con IP condiviso | Operativo; WAN cablata primaria del Teltonika, sito Allsky pubblicato tramite servizio separato |
| DSG-NET-002 | Router failover/VPN | Teltonika RUT955, firmware RUT9XX_R_00.06.09.5 | Operativo; tunnel pubblico Allsky collaudato; configurazione failover verificata, prova fisica pendente |
| DSG-NET-003 | SIM di backup, slot 1 | Iliad, collegamento 4G LTE | Registrata e con IP assegnato il 09/10/2026; subentro alla WAN non ancora provato |
| Da assegnare | Relè K1 presenza rete | Phoenix Contact PLC-RSC-230UC/21AU, 2966294 | Acquistato. Posa, collegamento DIN1 e prova SMS da verificare. |
| Da assegnare | UPS ramo critico | BlueWalker PowerWalker VFI 1000 AT, 10122180, 1.000 VA / 900 W | Acquistato. Seriale, posa e collaudo da registrare nel [verbale SMS (PDF)](../assets/DSG-Notifiche-SMS.pdf){ tabindex="0" } · [Continuità UPS e avvisi SMS in HTML](../operations/continuita-ups-avvisi-sms.md){ tabindex="0" }. |
| DSG-PC-001 | Computer di controllo | PrimaLuceLab EAGLE3 | Operativo |
| DSG-PC-009 | Computer Allsky | Raspberry Pi 4 Model B Rev 1.2, RAM 4 GB | Acquisizione e sito locale operativi, verificati 09/10/2026 |
| DSG-MNT-001 | Montatura | Celestron CGX-L | Operativo |
| DSG-OTA-001 | Telescopio | Celestron C8 XLT | Operativo |
| DSG-OTA-002 | Telescopio | Sky-Watcher Quattro 200P | Operativo |
| DSG-CAM-001 | Camera mono | QHY695A | Operativo; modello riconfermato dall'Owner per M27 il 11/10/2026 |
| DSG-CAM-002 | Camera OSC | ToupTek 294MC Pro | Operativo |
| DSG-CAM-003 | Camera Allsky | ZWO ASI290MC, fotogramma 1936 × 1096 pixel | Operativa, verificata 09/10/2026 |
| DSG-OPT-001 | Ottica Allsky | Fisheye 1,8 mm | Confermata fisicamente dall'Owner il 09/10/2026 |
| DSG-FOC-001 | Fuocheggiatore | Pegasus FocusCube | Operativo |
| DSG-FOC-002 | Fuocheggiatore | ESATTO 2" | Operativo |
| DSG-FLT-001 | Filtro rosso | ZWO R, serie/formato da identificare | Utilizzato per il master R M27; dichiarazione Owner 11/10/2026 |
| DSG-FLT-002 | Filtro verde | ZWO G, serie/formato da identificare | Utilizzato per il master G M27; dichiarazione Owner 11/10/2026 |
| DSG-FLT-003 | Filtro blu | ZWO B, serie/formato da identificare | Utilizzato per il master B M27; dichiarazione Owner 11/10/2026 |
| DSG-FLT-004 | Filtro anti-inquinamento luminoso, usato come luminanza | Optolong L-Pro | Utilizzato per il master L M27; dichiarazione Owner 11/10/2026 |

### 22.5.0 Inventario fisico e associazione ai master M27

Owner conferma il 11/10/2026 camera QHY695A, marca ZWO dei filtri RGB e Optolong L-Pro usato come luminanza. I quattro master M27 originali, già attestati WBPP pre-stretch, sono stati riverificati SHA256: geometria scientifica 4634×2808 mono, metadati camera `695A-M` e filtri `Red`, `Green`, `Blu`, `L-Pro`. La marca e l'uso della luminanza derivano dalla dichiarazione Owner, non sono inferiti dai nomi dei file. L-Pro non va aggiunto alle curve RGB per questa acquisizione: è il canale L separato, non un filtro dichiarato in combinazione con R/G/B.

Gli identificativi dei quattro filtri sono assegnati in questa revisione documentale. Non sono stati acquisiti seriali, foto delle etichette, formato/diametro, revisione commerciale, posizione effettiva nella ruota, curve misurate o date di installazione. Le posizioni indicative del capitolo 10 restano da verificare fisicamente. La dichiarazione è riferita a M27 e non sostituisce l'inventario di altri set di filtri o la provenienza di altre riprese.

Nel database SPCC installato sono presenti curve nominali `ZWO R`, `ZWO G`, `ZWO B` e `OPTOLONG L-PRO Light Pollution`. La presenza di una curva non attesta equivalenza alla trasmissione misurata dell'esemplare fisico. La calibrazione del colore richiede inoltre soluzione astrometrica valida, catalogo spettrale, riferimento bianco e risposta del sensore documentati. Stato della nuova richiesta: [ripartenza lineare e calibrazione fotometrica](../project/PIAI-M27-PHOTOMETRIC-RESTART-2026-10-11.md).

### 22.5.1 Baseline Allsky e servizi associati

Gli identificativi Allsky sono assegnati in questo aggiornamento documentale. Seriali e date originali di installazione non sono stati acquisiti; la data di verifica non equivale alla data di acquisto o messa in servizio. L'indicazione precedente di ottica Allsky da 8 mm è sostituita da 1,8 mm, riscontrata nella configurazione e confermata fisicamente dall'Owner.

| Categoria | Configurazione / stato al 09/10/2026 |
|---|---|
| Sistema operativo DSG-PC-009 | Raspberry Pi OS / Raspbian 11 Bullseye, userland armhf e kernel aarch64 |
| Applicazione Allsky | AllskyTeam/allsky v2026.10.01, aggiornata il 09/10/2026 |
| Dipendenza corretta | NumPy 1.24.4; importazioni SciPy/OpenCV/Astropy verificate |
| Rete RUT955 | Client OpenVPN Allsky operativo; tunnel RMS esistente conservato. Firmware RUT9XX_R_00.06.09.5 verificato in WebUI |
| Ingresso Internet | IPStatico PRO condiviso; HTTPS pubblico sulla porta 23232 verificato dall’esterno; porta 443 esclusa dal piano corrente |
| Nome pubblico | dynDNS.it, hostname pubblico digitalstargate.freeddns.it; dettagli di accesso riservati |
| Certificato | RapidSSL emesso e installato; corrispondenza chiave, hostname e catena verificata. Scadenza del certificato: 25/04/2027 23:59:59 UTC, distinta dalla durata commerciale annuale |
| Failover | WAN cablata principale, SIM 1 Iliad come backup; Wi-Fi WAN esclusa. Controllo WAN ogni 10 s su 8.8.8.8, timeout 1 s, 3 errori per subentro e 3 successi per rientro; prova fisica non eseguita |
| Wi-Fi esterno proposto | Omada EAP610-Outdoor consigliato, collegamento Ethernet/PoE e copertura da verificare sul posto; acquisto e installazione non attestati, nessun asset operativo assegnato |
| Componenti fisici non censiti | Alimentatore, scheda/storage, contenitore e riscaldatore: modello, capacità, potenza e seriale da verificare |

I servizi di rete e il certificato sono dipendenze operative, non nuovi asset hardware. Nessuna chiave privata, credenziale, indirizzo LAN, coordinata precisa o numero di serie è incluso in questa scheda pubblica. Procedura, backup e attività residue: [Capitolo 27 — Sistema Allsky](27-sistema-allsky.md).

### 22.5.2 Controller anticondensa Allsky — verifica 7 dicembre 2026

**Pegasus Astro Pocket Powerbox originale (PPB), firmware 1.5**: collegamento USB al Raspberry verificato, risposta di identificazione `PPB_OK`, letture e controllo manuale delle due uscite PWM operativi. Identificativo patrimoniale da formalizzare; seriale, revisione fisica, data di acquisto e modello/potenza della fascia non acquisiti. Non confondere con il Pegasus FocusCube o con Pocket Powerbox Micro/Advance.

L’Owner ha dichiarato la fascia sul canale A; la mappatura dei carichi fisici resta da verificare prima di interventi sui collegamenti. Le impostazioni correnti sono variabili e vanno lette nella WebUI privata. Sensore ambiente Pegasus distinto da CloudWatcher; nessuna temperatura della fascia misurata. Firmware più recente non confermato, nessun aggiornamento effettuato. [Interfaccia, collaudi e limiti](../operations/allsky-pegasus-powerbox.md).

## 22.6 Procedura DSG-PROC-022-01 – Inserimento nuovo asset

1. Assegnare Asset ID.
2. Registrare dati tecnici e seriale.
3. Fotografare il componente e l'etichetta.
4. Registrare firmware e driver.
5. Associare manuali e file di configurazione.
6. Pianificare manutenzione.
7. Aggiornare il repository.

## 22.7 Ciclo di vita

Stati previsti:

```text
ACQUISTATO -> IN TEST -> OPERATIVO -> IN MANUTENZIONE -> RISERVA -> DISMESSO
```

## 22.8 Ricambi critici

Devono essere identificati i ricambi con elevato impatto sulla continuità operativa:

- alimentatori 12 V;
- cavi USB e di rete;
- fusibili e protezioni;
- adattatori meccanici;
- supporti di archiviazione;
- SIM di backup;
- sensori di finecorsa.

## 22.9 KPI

| KPI | Descrizione |
|---|---|
| Asset censiti | % sul totale |
| Asset con seriale registrato | % |
| Asset con firmware noto | % |
| Asset oltre manutenzione | Numero |
| Ricambi critici disponibili | % |

## 22.10 Dati da validare

Le verifiche del 09/10/2026 attestano modello/firmware RUT955, Raspberry Pi 4 con 4 GB, camera ASI290MC, ottica 1,8 mm (conferma fisica Owner), SIM 1 Iliad e configurazione failover. Il collaudo esterno attesta il sito pubblico Allsky, non la commutazione fisica Starlink → SIM.

> **DA VALIDARE:** numeri di serie e date di installazione; nessuna lettura delle etichette o documento di acquisto acquisito.

> **DA VALIDARE:** APN e stato/configurazione SIM 2; prova fisica del failover e rientro; copertura Wi-Fi esterna dopo eventuale installazione.

> **DA VALIDARE:** disponibilità e posizione dei ricambi critici.

## 22.11 Registro revisioni

| Revisione | Data | Modifica |
|---|---|---|
| 0.1 | Baseline precedente | Inventario iniziale |
| 0.2 | 09/10/2026 | Raspberry, camera e ottica Allsky censiti; firmware router e dipendenze software/rete aggiornati con limiti di verifica |
| 0.3 | 09/10/2026 | SIM 1 e failover riconciliati con WebUI; HTTPS/tunnel e certificato collaudati; access point solo proposto e verifiche fisiche residue esplicite |
| 0.4 | 11/10/2026 | Camera QHY695A riconfermata; filtri RGB ZWO e Optolong L-Pro come luminanza M27 censiti con provenienza Owner, limiti fisici e distinzione dalle curve nominali SPCC |
| 0.5 | 07/12/2026 | Pocket Powerbox originale PPB firmware 1.5 e integrazione privata Allsky censite; limiti fisici, firmware e collaudi esplicitati |
