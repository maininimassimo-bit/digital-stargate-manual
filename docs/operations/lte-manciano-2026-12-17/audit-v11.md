---
search:
  exclude: true
---

# Archivio LTE · Audit v1.1

**Documento storico del 17 dicembre 2026.** Trascrizione del [PDF originale](Audit-router-2026-12-17.pdf). Per gli aggiornamenti successivi consulta lo [studio LTE](index.md). Le condizioni e le proposte qui riportate si riferiscono alla data del documento.

Le tabelle si possono scorrere con le frecce laterali dopo averle selezionate con Tab. I collegamenti originali sono raccolti in fondo per pagina.

<section data-lte-transcript="true">
<h2>Audit operativo del router RUT955 e prova Dual SIM</h2>
<p>DSG-OPS-LTE-20261217, aggiornamento v1.1 | 17 dicembre 2026, Europe/Rome</p>
<h2>Esito e configurazione finale</h2>
<p>L’Owner ha autorizzato la commutazione temporanea su SIM2 e l’abilitazione della commutazione automatica delle SIM, chiedendo un audit generale in sola lettura per ogni altra impostazione. Il riscontro amministrativo finale alle 18:20 conferma SIM1 Iliad attiva e registrata in LTE, WAN Wired con failover WAN abilitato e RMS connesso. La configurazione ripristinata e riletta dopo il salvataggio mostra SIM1 primaria e Enable automatic switching abilitato.</p>
<p>La SIM2 ho. si è registrata correttamente in LTE B1 con connessione dati attiva. La commutazione manuale a SIM2 e il ritorno manuale alla SIM1 sono verificati. L’effettivo intervento delle regole automatiche in presenza di un guasto, il failover con WAN primaria indisponibile e le prestazioni applicative LTE richiedono un collaudo dedicato con operatore locale. Nessuna prova di disconnessione della WAN, throughput, latenza o packet loss è stata eseguita.</p>
<h2>1. Cronologia e nuove misure</h2>
<ul role="list" style="list-style:none">
<li>• 18:06 circa: confermata SIM1 Iliad, WAN Wired operativa e connessione mobile LTE B20 attiva. Acquisita la baseline pre-intervento.</li>
<li>• 18:07–18:08 circa: impostata temporaneamente SIM2 come primaria mantenendo inattiva la commutazione automatica. Il router ha riportato nuova registrazione operatore alle 18:08:25 e connessione dati alle 18:08:56. L’accesso WebUI tramite il link RMS iniziale non è stato più disponibile e l’Owner ha ripristinato la sessione. L’interruzione del link amministrativo non costituisce una misura della perdita della WAN primaria.</li>
<li>• 18:13–18:14: SIM2 Ready e registrata in rete ho. (home), connessione dati Connected, WAN Wired e RMS Connected. Acquisita la lettura radio.</li>
<li>• 18:15–18:16 circa: ripristinata la priorità SIM1 e abilitata la commutazione automatica. Dopo l’applicazione la pagina SIM Management è stata riaperta e ha mostrato entrambe le impostazioni salvate. Alle 18:16:24 il riepilogo confermava SIM1 Ready, Iliad LTE, WAN Wired, failover WAN attivo e RMS connesso. L’uptime non mostrava riavvio del router.</li>
<li>• 18:16–18:20: audit in sola lettura; riscontro finale degli stessi stati alle 18:20:27. Nessuna altra configurazione modificata.</li>
</ul>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Cronologia delle misure" style="overflow-x:auto"><table><caption>Cronologia delle misure</caption><thead>
<tr><th scope="col">Rilevazione</th><th scope="col">SIM / operatore</th><th scope="col">Banda</th><th scope="col">ECI / eNodeB / cella locale</th><th scope="col">RSSI dBm</th><th scope="col">RSRP dBm</th><th scope="col">RSRQ dB</th><th scope="col">SINR dB</th></tr>
</thead><tbody>
<tr><th scope="row">Utente 1</th><td>non confermata</td><td>non confermata</td><td>81940486 / 320080 / 6</td><td>−67</td><td>−109</td><td>−17</td><td>−13,1</td></tr>
<tr><th scope="row">Utente 2</th><td>Iliad</td><td>B3</td><td>81999361 / 320310 / 1</td><td>−75</td><td>−110</td><td>−17</td><td>−6,3</td></tr>
<tr><th scope="row">17:36</th><td>SIM1 Iliad</td><td>B3</td><td>81999361 / 320310 / 1</td><td>−75</td><td>−110</td><td>−17</td><td>−5,7</td></tr>
</tbody></table></div>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Cronologia delle misure, seguito" style="overflow-x:auto"><table><caption>Cronologia delle misure, seguito</caption><thead>
<tr><th scope="col">Rilevazione</th><th scope="col">SIM / operatore</th><th scope="col">Banda</th><th scope="col">ECI / eNodeB / cella locale</th><th scope="col">RSSI dBm</th><th scope="col">RSRP dBm</th><th scope="col">RSRQ dB</th><th scope="col">SINR dB</th></tr>
</thead><tbody>
<tr><th scope="row">18:06</th><td>SIM1 Iliad</td><td>B20</td><td>81940486 / 320080 / 6</td><td>−67</td><td>−110</td><td>−17</td><td>−11,3</td></tr>
<tr><th scope="row">18:13</th><td>SIM2 ho.</td><td>B1</td><td>17265707 / 67444 / 43</td><td>−81</td><td>−120</td><td>−15</td><td>−1,7</td></tr>
<tr><th scope="row">18:16</th><td>SIM1 Iliad</td><td>B20</td><td>81940486 / 320080 / 6</td><td>−67</td><td>−109</td><td>−20</td><td>−13,1</td></tr>
</tbody></table></div>
<p>Gli orari delle misure live sono riportati al minuto locale della consultazione. Le misure usano le antenne originali; PCI, EARFCN e MCC/MNC non erano disponibili nella pagina radio. L’associazione Iliad/320080/B20 è confermata nelle due nuove letture; la banda della prima rilevazione storica resta indeterminata. Confrontando i due campioni immediatamente precedenti e durante la commutazione, ho. mostra RSRP inferiore di 10 dB, SINR superiore di 9,6 dB e RSRQ superiore di 2 dB. Entrambe le reti restano sotto gli obiettivi progettuali RSRP, RSRQ e SINR. Il confronto proviene da due bande e celle diverse, senza misura di capacità o stabilità prolungata. La registrazione Excel aggiornata conserva i tre campioni precedenti e aggiunge i tre nuovi; i campi di velocità, latenza, jitter e perdita rimangono vuoti.</p>
<h2>2. SIM2 — localizzazione stimata e analisi DEM</h2>
<p>Interrogato lo stesso snapshot OpenCellID del 06/10/2026, filtrando MCC 222 e intervallo ECI 17265664–17265919. È presente un solo record pertinente, rete 222/10 Vodafone, ECI 17265695 (settore locale 31), coordinate 42.35950 N, 11.64470 E, TAC 33042, range 1000 m, un campione, changeable=1, timestamp 16/10/2025 11:58:12 UTC. Il settore 43 realmente ricevuto dalla SIM2 non compare nello snapshot. L’associazione di rete è coerente con il candidato Vodafone, ma l’MCC/MNC effettivo della sessione del modem non è esposto. La posizione fisica della BTS rimane a bassa affidabilità.</p>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Posizioni stimate" style="overflow-x:auto"><table><caption>Posizioni stimate</caption><thead>
<tr><th scope="col">Punto</th><th scope="col">Distanza km</th><th scope="col">Azimut vero</th><th scope="col">Magnetico</th><th scope="col">Quota terreno m</th><th scope="col">Dislivello m</th><th scope="col">Elevazione°</th></tr>
</thead><tbody>
<tr><th scope="row">320080 stima Iliad</th><td>15,805</td><td>161,91°</td><td>157,93°</td><td>40</td><td>−113</td><td>−0,334</td></tr>
<tr><th scope="row">320310 stima Iliad</th><td>20,695</td><td>163,96°</td><td>159,98°</td><td>2</td><td>−151</td><td>−0,360</td></tr>
<tr><th scope="row">67444 stima Vodafone</th><td>14,984</td><td>153,43°</td><td>149,45°</td><td>47</td><td>−105</td><td>−0,321</td></tr>
</tbody></table></div>
<p>Per 67444, quota terreno cupola 152 m e sito stimato 47 m da SRTM30m/OpenTopodata, 81 campioni. Distanza/azimut GeographicLib WGS84 e declinazione WMM2025 +3,978° Est. Scenario antenne +4 m e +25 m rispetto al terreno. LOS geometrica k=1 e LOS radio k=4/3 simulate libere con margine minimo campionato +4,0 m; margine minimo al 60% della prima zona di Fresnel B1 +4,0 m, B3 +4,0 m e B20 +2,2 m. FSPL B1 circa 122,40 dB, F1 massima circa 23,1 m. Queste grandezze descrivono il punto geografico stimato e le quote ipotetiche; vegetazione, edifici e posizione precisa delle antenne non sono determinati.</p>
<p>La direttrice della stima ho./Vodafone è circa 8,5°–10,5° più a est delle due Iliad. Confermata la raccomandazione preliminare Poynting XPOL-2-5G V3-01. Includere il settore 153–164° vero nella prova comune delle due SIM, partendo da 158–163° vero e misurando con antenna installata a passi di 5° e 1°. La mappa contiene ora 19 direttrici con la nuova stima distinta dagli altri siti e il PDF Fresnel comprende B1 per il nuovo punto.</p>
<p>Fonti: snapshot OpenCellID, schema OpenCellID, CC BY-SA 4.0, OpenTopodata SRTM, ITU-R P.525.</p>
<h2>3. Identificazione hardware e vincolo di aggiornamento firmware</h2>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Hardware e firmware" style="overflow-x:auto"><table><caption>Hardware e firmware</caption><thead>
<tr><th scope="col">Parametro</th><th scope="col">Evidenza della WebUI</th></tr>
</thead><tbody>
<tr><th scope="row">Modello</th><td>RUT955 LTE</td></tr>
<tr><th scope="row">Codice prodotto</th><td>RUT955H7VXXX (codice parzialmente mascherato dalla WebUI)</td></tr>
<tr><th scope="row">Revisione hardware</th><td>1105</td></tr>
<tr><th scope="row">Modem</th><td>Quectel EC25</td></tr>
<tr><th scope="row">Firmware</th><td>RUT9XX_R_00.06.09.5</td></tr>
<tr><th scope="row">Bande FDD della variante H secondo scheda tecnica Teltonika</th><td>B1, B3, B5, B7, B8 e B20</td></tr>
<tr><th scope="row">B28</th><td>Non supportata dalla variante H7V documentata</td></tr>
</tbody></table></div>
<p>La notifica PCN Teltonika collega l’introduzione della B28 alla migrazione H7V→T03. Le bande B28 analizzate nella relazione iniziale restano scenari geografici per eventuale hardware futuro. Il modem è di generazione legacy e il prodotto è EOL. La versione 06.09.5 del 19/05/2023 è l’ultima indicata per RUT955 legacy nel catalogo del produttore. Il catalogo avverte esplicitamente che le versioni RUT9_R_00.07.00 e successive non sono supportate dai dispositivi con codice legacy della famiglia 7V.</p>
<p>Non installare il firmware 7.6.23 suggerito genericamente da RMS su questo router.</p>
<p>Prima di qualsiasi modifica firmware verificare per iscritto compatibilità e percorso di rollback con Teltonika. Valutare un sostituto industriale supportato con bande LTE necessarie, failover, RMS/VPN, I/O e compatibilità impiantistica.</p>
<p>Fonti: PCN Teltonika H7V→T03, datasheet Teltonika RUT955, pagina 10, catalogo firmware ufficiale, stato EOL.</p>
<h2>4. Configurazione riletta e valutazione</h2>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Configurazione osservata" style="overflow-x:auto"><table><caption>Configurazione osservata</caption><thead>
<tr><th scope="col">Area</th><th scope="col">Configurazione osservata e stato</th><th scope="col">Valutazione</th></tr>
</thead><tbody>
<tr><th scope="row">WAN primaria</th><td>Wired, DHCP, modalità WAN Failover; Mobile selezionata come backup; Wi-Fi WAN esclusa</td><td>Coerente con topologia Starlink primaria e LTE backup. Failover reale non provocato.</td></tr>
<tr><th scope="row">Monitor WAN cablata</th><td>Intervallo 10 s, ICMP, timeout 1 s, 3 tentativi failover e 3 recovery</td><td>Coerente con baseline ottobre; dipendenza da unico host di controllo.</td></tr>
<tr><th scope="row">Monitor WAN mobile</th><td>Intervallo 5 s, ICMP, timeout 1 s, 3 tentativi failover e 3 recovery</td><td>Idem; distinguerlo dal controllo delle due SIM.</td></tr>
<tr><th scope="row">SIM</th><td>SIM1 primaria attiva, switching automatico ON, intervallo 3600 s</td><td>Abilitazione riletta. L’intervallo rende il rilevamento guasto molto lento.</td></tr>
<tr><th scope="row">Trigger SIM1→SIM2 e SIM2→SIM1</th><td>Limite dati, rete assente, rete negata, guasto dati ON; LCP echo; debole segnale, roaming, limite SMS OFF</td><td>Regole presenti in entrambe le direzioni. Rientro a tempo verso SIM1 OFF. Tempi da ottimizzare e collaudare.</td></tr>
<tr><th scope="row">Dati mobili</th><td>QMI/NAT, MTU 1500, IPv4 only, modo servizio Automatic, selezione frequenze Automatic per entrambe; APN auto su SIM1, manuale su SIM2; Force LTE attivo con intervallo 300 s, reregister OFF</td><td>Entrambe hanno registrazione e connessione dati. Nessun band locking.</td></tr>
<tr><th scope="row">Limiti dati mensili</th><td>Configurati 300 GB SIM1, 150 GB SIM2, avviso SMS abilitato</td><td>Valori del router da riconciliare con i piani dell’operatore.</td></tr>
<tr><th scope="row">NTP</th><td>Client e server NTP attivi, Europe/Rome, intervallo 3660 s, quattro pool europei</td><td>Configurazione coerente, sincronizzazione dei client non misurata.</td></tr>
<tr><th scope="row">VPN e gestione</th><td>Client OpenVPN attivo e Connected, server OpenVPN disabilitato, RMS connesso</td><td>Gestione operativa accessibile a fine verifica.</td></tr>
<tr><th scope="row">Indirizzamento</th><td>WAN e LAN nella stessa sottorete IPv4 /24, già segnalata nella baseline del 09/10/2026</td><td>Rischio di ambiguità routing, correzione pianificata con tecnico locale.</td></tr>
<tr><th scope="row">Firewall e accesso</th><td>Policy predefinite input e forward Reject, output Accept. Accesso amministrativo remoto HTTP/HTTPS/SSH/CLI/Telnet non abilitato. Telnet disabilitato</td><td>Impostazioni di base favorevoli; revisionare servizi locali, inoltri e segmentazione.</td></tr>
<tr><th scope="row">Inoltri e Wi-Fi</th><td>Tre regole di inoltro abilitate su sette, due con origine WAN e una VPN. Due AP attivi in modalità mista WPA/WPA2, entrambi elencati nella zona LAN</td><td>Verificare necessità, raggiungibilità effettiva, isolamento della rete ospiti e compatibilità WPA2-PSK/AES.</td></tr>
<tr><th scope="row">Backup</th><td>In RMS risultano backup periodici, incluso il 17/12/2026</td><td>Presenza verificata, contenuto/ripristino non verificati in questa sessione.</td></tr>
</tbody></table></div>
<p>Non sono pubblicati indirizzi privati, SSID, nomi regole, target delle porte, credenziali, identificatori degli abbonati o token. L’audit descrive le opzioni osservate nella WebUI e RMS; non comprende scansioni esterne, test di penetrazione, verifica completa di tutte le regole o esportazione segreta della configurazione.</p>
<h3>Tempi di commutazione SIM</h3>
<p>Con intervallo corrente di 3600 s la WebUI mostra, in entrambe le direzioni, questi tempi teorici: 60 minuti per limite dati, 240 minuti per rete assente, 120 minuti per rete negata e 120 minuti per guasto dati. Non sono tempi misurati. Il failover WAN, con propri controlli da 5/10 secondi, è una funzione diversa. Anche dopo aver abilitato la commutazione SIM, la configurazione originale non soddisfa un obiettivo di failover rapido tra operatori.</p>
<p>Fonte: SIM Management legacy WebUI, WAN legacy WebUI.</p>
<h2>5. Proposte per approvazione dell’Owner</h2>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Azioni proposte" style="overflow-x:auto"><table><caption>Azioni proposte</caption><thead>
<tr><th scope="col" id="action-col-0">Priorità</th><th scope="col" id="action-col-1">Azione proposta</th><th scope="col" id="action-col-2">Verifica e condizioni</th></tr>
</thead><tbody>
<tr><td headers="action-col-0 action-row-0">P1</td><th scope="row" id="action-row-0">Ridurre Check interval SIM da 3600 s a 60 s, conservando i trigger esistenti</th><td headers="action-col-2 action-row-0">Se i moltiplicatori esposti dalla WebUI restano invariati, attesi 1 / 4 / 2 / 2 minuti. Verificare nella pagina prima del salvataggio, collaudare con WAN primaria funzionante e recovery locale. Il default documentato è 30 s; 60 s è una proposta prudenziale per iniziare.</td></tr>
<tr><td headers="action-col-0 action-row-1">P1</td><th scope="row" id="action-row-1">Valutare il controllo ICMP per guasto dati sulle SIM QMI</th><td headers="action-col-2 action-row-1">LCP è attualmente selezionato. Confrontare con ICMP vincolato al percorso LTE e endpoint affidabile, verificare gli effetti sui falsi positivi e il rientro. Non cambiare finché non approvato.</td></tr>
<tr><td headers="action-col-0 action-row-2">P1</td><th scope="row" id="action-row-2">Pianificare sostituzione del RUT955 legacy EOL con router supportato</th><td headers="action-col-2 action-row-2">Scegliere modello compatibile con B1/3/7/8/20/28, MIMO, RMS, doppia SIM, VPN e requisiti I/O. Evitare firmware 7.x incompatibile. Migrazione e backup/rollback separati, prova su banco.</td></tr>
<tr><td headers="action-col-0 action-row-3">P2</td><th scope="row" id="action-row-3">Correggere sovrapposizione WAN/LAN</th><td headers="action-col-2 action-row-3">Piano di indirizzamento con inventario privato, DHCP/statici, DNS, accessi e configurazioni AllSky/EAGLE; presenza locale obbligatoria.</td></tr>
<tr><td headers="action-col-0 action-row-4">P2</td><th scope="row" id="action-row-4">Rivedere inoltri WAN/VPN e accessi amministrativi locali</th><td headers="action-col-2 action-row-4">Confermare necessità delle regole, limitare origine e percorso autorizzato, verificare compatibilità RMS, VPN e AllSky. Valutare HTTPS e redirect soltanto dopo test di accesso; valutare il drop dei pacchetti invalidi dopo analisi delle regole.</td></tr>
<tr><td headers="action-col-0 action-row-5">P2</td><th scope="row" id="action-row-5">Valutare isolamento rete ospiti e passaggio a WPA2-PSK/AES</th><td headers="action-col-2 action-row-5">Test compatibilità client, segmentazione e accesso ai soli servizi necessari. Intervento in finestra locale; nessuna variazione al Wi-Fi durante l&#x27;audit.</td></tr>
<tr><td headers="action-col-0 action-row-6">P2</td><th scope="row" id="action-row-6">Valutare criteri di rientro SIM1 e health check WAN</th><td headers="action-col-2 action-row-6">Rientro a tempo attualmente disabilitato. Evitare commutazioni pendolari su un modem singolo: stabilire timeout e criteri dopo test entrambe le SIM, con verifica dei servizi applicativi. Valutare host di monitoraggio ridondanti solo se la WebUI/firmware li supporta.</td></tr>
<tr><td headers="action-col-0 action-row-7">P3</td><th scope="row" id="action-row-7">Procedere con antenna MIMO, puntamento e collaudo della relazione</th><td headers="action-col-2 action-row-7">Verificare entrambe le SIM, includere 153–164° vero, throughput sul percorso LTE effettivo, latency/jitter/packet loss, failover WAN e SIM con operatore locale, monitor 24–48 h.</td></tr>
</tbody></table></div>
<p>Mantenere al momento disabilitato il trigger On weak signal: RSSI −67 dBm associato a SINR −11,3/−13,1 dB dimostra l’inadeguatezza di una decisione basata sul solo RSSI. Rivalutare band locking o cell locking soltanto dopo i test con la nuova antenna. Le proposte non sono state applicate. L’attivazione della commutazione automatica e la selezione temporanea della SIM2 con ripristino SIM1 erano le sole modifiche autorizzate e sono state eseguite e verificate.</p>
<h2>6. Stato dei deliverable</h2>
<p>Il dossier Studio connettività LTE contiene i PDF v1.0 come fotografia iniziale, questo addendum con la situazione successiva, il registro Excel con sei letture complessive e gli allegati DEM, CSV, HTML/KML ora estesi a 19 punti. I calcoli continuano a distinguere coordinate stimate e siti fisici verificati dalla comunità. La raccomandazione di antenna e le proposte di ottimizzazione restano soggette alla decisione dell’Owner e al collaudo sul campo.</p>
<p>Fonte di misura: Web UI Teltonika RUT955 consultata in sola lettura per le impostazioni di audit e mediante i due salvataggi autorizzati per la prova SIM. I manuali ufficiali del produttore sono riferimenti tecnici. Le osservazioni non attestano un audit di sicurezza esaustivo o la corretta configurazione di tutti i servizi e apparati dell’osservatorio.</p>
</section>

## Collegamenti del PDF

<ul data-lte-links="true">
<li>Pagina 2 · <a href="https://maininimassimo-bit.github.io/digital-stargate-manual/operations/lte-manciano-2026-12-17/Registro-collaudo.xlsx">Registro di collaudo XLSX</a></li>
<li>Pagina 2 · <a href="https://huggingface.co/datasets/yuiseki/opencellid/resolve/main/parquet/2026-10-06/cell_towers.parquet">OpenCellID Parquet</a></li>
<li>Pagina 2 · <a href="https://docs.opencellid.org/docs/downloads/database-format">Formato OpenCellID</a></li>
<li>Pagina 2 · <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a></li>
<li>Pagina 2 · <a href="https://www.opentopodata.org/datasets/srtm/">OpenTopodata SRTM</a></li>
<li>Pagina 2 · <a href="https://www.itu.int/rec/R-REC-P.525-5-202411-I/en">ITU P.525</a></li>
<li>Pagina 3 · <a href="https://wiki.teltonika-networks.com/images/a/a6/PCN_RUT955_20201106_EN.pdf">Teltonika PCN 2020</a></li>
<li>Pagina 3 · <a href="https://poynting.tech/wp-content/uploads/resources/Partners/RUT955_Datasheet-v1.3.pdf#page=10">RUT955 scheda tecnica</a></li>
<li>Pagina 3 · <a href="https://wiki.teltonika-networks.com/view/RUT955_Firmware_Downloads">Firmware RUT955</a></li>
<li>Pagina 3 · <a href="https://wiki.teltonika-networks.com/view/RUT955">Manuale RUT955</a></li>
<li>Pagina 3 · <a href="https://wiki.teltonika-networks.com/view/RUT955">Manuale RUT955</a></li>
<li>Pagina 5 · <a href="https://wiki.teltonika-networks.com/view/RUT955_Mobile_%28legacy_WebUI%29">RUT955 Mobile</a></li>
<li>Pagina 5 · <a href="https://wiki.teltonika-networks.com/view/RUT955_WAN_%28legacy_WebUI%29">RUT955 WAN</a></li>
<li>Pagina 6 · <a href="https://maininimassimo-bit.github.io/digital-stargate-manual/operations/lte-manciano-2026-12-17/">Studio LTE</a></li>
</ul>
