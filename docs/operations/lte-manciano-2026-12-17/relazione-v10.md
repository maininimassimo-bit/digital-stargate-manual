---
search:
  exclude: true
---

# Archivio LTE · Relazione v1.0

**Documento storico del 17 dicembre 2026.** Trascrizione del [PDF originale](Relazione-tecnica.pdf). Per gli aggiornamenti successivi consulta lo [studio LTE](index.md). Le condizioni e le proposte qui riportate si riferiscono alla data del documento.

Le tabelle si possono scorrere con le frecce laterali dopo averle selezionate con Tab. I collegamenti originali sono raccolti in fondo per pagina.

<section data-lte-transcript="true">
<h2>Digital StarGate | Studio connettività LTE</h2>
<p>Osservatorio Manciano (GR) • 17 dicembre 2026 • Relazione tecnica v1.0</p>
<h2>1. Sintesi e decisione</h2>
<p>La priorità è migliorare la qualità del collegamento in uplink e la continuità del controllo remoto. Le tre rilevazioni disponibili mostrano qualità radio critica. L&#x27;ultima lettura amministrativa conferma Iliad su B3 e un SINR di −5,7 dB. La commutazione automatica delle SIM risulta disabilitata. Occorre verificarne separatamente il comportamento con una prova autorizzata, poiché l&#x27;indicatore di failover WAN è attivo ma riguarda il passaggio fra interfacce.</p>
<p>La scelta preliminare è Poynting XPOL-2-5G V3-01, con posa entro i due cavi originali di 5 m e palo indipendente. Il primo settore da esplorare è 162–164° vero, circa 158–160° magnetico, sulla base di due localizzazioni OpenCellID di affidabilità bassa. La Torre Acquedotto Vodafone a 162,94° vero rappresenta un candidato particolarmente promettente per entrambe le SIM. In seconda battuta si esplora il settore Le Memorie (192,48°), che mostra margini radio meno favorevoli. La direzione finale è quella che massimizza il margine radio misurato e la stabilità di entrambe le SIM, dopo verifica sul campo. Le coordinate precise dei due tralicci non sono ancora confermate.</p>
<h2>2. Evidenza amministrativa e baseline</h2>
<p>Consultazione in sola lettura della Web UI Teltonika via RMS, ore 17:36–17:37 locali. Modello RUT955 LTE, firmware RUT9XX_R_00.06.09.5, SIM 1 Iliad, registrazione home, 4G; data connection Connected. Il router riportava WAN Wired e failover link enabled. SIM 1 primaria, automatic SIM switching non selezionato. Le condizioni visualizzate per limite dati, rete assente, rete negata e fallimento connessione dati erano selezionate ma la funzione automatica risultava disabilitata. Revisione hardware, modello modem, MCC/MNC nel router, EARFCN, PCI, contatori celle adiacenti non sono esposti nelle pagine di stato consultate. Nessuna modifica o riavvio effettuati. La presenza di WAN Wired impone di accertare in collaudo quale interfaccia trasporta effettivamente i test.</p>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Rilevazioni radio" style="overflow-x:auto"><table><caption>Rilevazioni radio</caption><thead>
<tr><th scope="col">Rilevazione</th><th scope="col">Operatore / banda</th><th scope="col">ECI</th><th scope="col">eNodeB / settore</th><th scope="col">RSSI dBm</th><th scope="col">RSRP dBm</th><th scope="col">RSRQ dB</th><th scope="col">SINR dB</th></tr>
</thead><tbody>
<tr><th scope="row">1 (utente)</th><td>non confermati</td><td>81940486</td><td>320080 / 6</td><td>−67</td><td>−109</td><td>−17</td><td>−13,1</td></tr>
<tr><th scope="row">2 (utente)</th><td>Iliad B3</td><td>81999361</td><td>320310 / 1</td><td>−75</td><td>−110</td><td>−17</td><td>−6,3</td></tr>
<tr><th scope="row">3 (17/12/26)</th><td>Iliad B3, SIM 1</td><td>81999361</td><td>320310 / 1</td><td>−75</td><td>−110</td><td>−17</td><td>−5,7</td></tr>
</tbody></table></div>
<p>ECI = 256 × eNodeB + settore. RSRP richiede circa +15 dB per raggiungere il minimo di −95 dBm; SINR richiede almeno +15,7 dB nel dato recente per raggiungere +10 dB. La differenza fra RSSI e RSRP, unita a RSRQ e SINR, giustifica un&#x27;indagine su sovrapposizione di celle, carico, propagazione multipath, schermatura e rumore. Il singolo cambio eNodeB non dimostra interferenza né consente di ricostruire la frequenza della prima misura.</p>
<p>Fonte configurazione: manuale Teltonika RUT955 Mobile legacy, WAN legacy.</p>
<h2>3. Identificazione geografica</h2>
<p>Cupola WGS84 42,48016726767645 N / 11,563335303045305 E; terreno 153 m Open-Meteo DEM e 152 m SRTM30m. Due stime cellulari sono state acquisite tramite interrogazione DuckDB dello snapshot OpenCellID 2026-10-06, filtrando MCC 222, LTE e intervalli ECI dei due eNodeB. La rete MNC 50 è Iliad. Entrambi i record sono del settore 0, un solo campione, posizione aggiornabile e campo range 1000 m. I settori 6 e 1 osservati dal router non sono presenti nel campione. Il range registrato non è un intervallo di confidenza geografica. Il campo unit non è sufficiente per confermare il PCI.</p>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Posizioni eNodeB" style="overflow-x:auto"><table><caption>Posizioni eNodeB</caption><thead>
<tr><th scope="col">eNodeB</th><th scope="col">Cella database</th><th scope="col">Lat. / lon. WGS84</th><th scope="col">Distanza km</th><th scope="col">Azimut vero</th><th scope="col">Magnetico</th><th scope="col">Affidabilità</th></tr>
</thead><tbody>
<tr><th scope="row">320080</th><td>81940480</td><td>42.34490 / 11.62290</td><td>15,805</td><td>161,91°</td><td>157,93°</td><td>bassa, stima cella</td></tr>
<tr><th scope="row">320310</th><td>81999360</td><td>42.30110 / 11.63270</td><td>20,695</td><td>163,96°</td><td>159,98°</td><td>bassa, stima cella</td></tr>
</tbody></table></div>
<p>Distanze geodetiche WGS84; declinazione WMM2025 +3,978° Est a dicembre 2026, quindi azimut magnetico = vero − 3,978°. La separazione di circa 2° è troppo piccola per isolare i due punti con il lobo principale di un pannello LTE convenzionale, e il margine di errore di localizzazione può essere superiore a tale separazione.</p>
<p>LTE Italy espone marker verificati dalla comunità e co-siti per reti 22250 e 22288, ma la vista pubblica interrogata non espone l&#x27;associazione eNodeB. Co-localizzazione e condivisione sono indizi, con attribuzione a Zefiro Net non accertata. Nei pressi della stima 320080 sono candidati Strada della Macchia (42,34449/11,60975, 5 tecnologie visualizzate), Via Aurelia (42,34252/11,61552, 2), e Torre Acquedotto Vodafone (42,34539/11,61909, 5). Per 320310 sono vicini Campeggio Riva dei Tarquini (42,29538/11,63406, microcella), Strada Murelle Montalto (42,31646/11,63707). La presenza di un marker verificato indica un sito censito dalla comunità; non prova il legame con il Cell ID ricevuto.</p>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Siti candidati" style="overflow-x:auto"><table><caption>Siti candidati</caption><thead>
<tr><th scope="col">Candidato geografico</th><th scope="col">km</th><th scope="col">Azimut vero</th><th scope="col">Motivazione</th></tr>
</thead><tbody>
<tr><th scope="row">Poggio Greppone (Manciano)</th><td>9,190</td><td>290,94°</td><td>co-sito anche Vodafone; profilo orografico da valutare</td></tr>
<tr><th scope="row">Le Memorie (Montalto)</th><td>9,563</td><td>192,48°</td><td>distanza ridotta; settore meridionale</td></tr>
<tr><th scope="row">Pescia Romana, Via dei Glicini</th><td>10,925</td><td>210,71°</td><td>alternativa meridionale</td></tr>
<tr><th scope="row">Capalbio, Via Aurelia</th><td>11,434</td><td>229,11°</td><td>alternativa sud-occidentale</td></tr>
<tr><th scope="row">Pescia Fiorentina (Vodafone)</th><td>8,243</td><td>236,60°</td><td>microcella; geometria backup</td></tr>
<tr><th scope="row">Manciano SP159</th><td>13,856</td><td>344,45°</td><td>candidato nord</td></tr>
<tr><th scope="row">Poggio alla Penna</th><td>13,877</td><td>306,17°</td><td>candidato nord-ovest</td></tr>
<tr><th scope="row">Farnese, Campo Sportivo</th><td>15,607</td><td>61,89°</td><td>candidato nord-est</td></tr>
</tbody></table></div>
<p>Fonti: LTE Italy mappa pubblica, worker mappa, OpenCellID snapshot, formato database, CC BY-SA 4.0, WMM NOAA, ARPAT impianti, CellMapper, AGCOM. I dati geografici delle BTS non sono certificati dagli operatori. Il catasto ARPAT è stato consultato, il vecchio endpoint SIRA non risulta risolvibile; non è stata ottenuta conferma indipendente delle due associazioni. Il confronto con CellMapper non ha confermato i due siti. Timestamp OpenCellID dei record: 16/09/2025 03:28:11 UTC e 02/08/2026 20:39:49 UTC.</p>
<h2>4. Verifica radioelettrica</h2>
<p>Per ogni collegamento si confrontano quote DEM del terreno, altezza antenna e curvatura terrestre. Scenario di calcolo 4 m AGL alla cupola, 25 m AGL alla BTS, k=4/3 per propagazione nominale. Le altezze sono ipotesi e non rilievi. La visibilità ottica geometrica ha k=1; la visibilità radio k=4/3 incorpora rifrazione standard. Alberi, fabbricati, antenne effettivamente montate e rifrazione variabile possono modificare i margini. I profili allegati mostrano le ipotesi e i margini di Fresnel, con assenza di dati indicata esplicitamente.</p>
<p>FSPL (dB) = 32,45 + 20 log10(d in km) + 20 log10(f in MHz). F1 (m) = sqrt(λ d1 d2 / (d1+d2)), con distanze in metri. A metà tratta F1 ≈ 8,657 sqrt(d_km/f_GHz). Per una tratta libera si cerca almeno il 60% di F1. La FSPL non include attenuazioni da terreno, fogliame, cavi, polarizzazione e potenza EIRP. Non confrontarla direttamente con RSRP senza potenza per risorsa LTE e guadagni reali.</p>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Bande e propagazione" style="overflow-x:auto"><table><caption>Bande e propagazione</caption><thead>
<tr><th scope="col">Banda</th><th scope="col">Frequenza indicativa</th><th scope="col">320080 FSPL / F1 al centro</th><th scope="col">320310 FSPL / F1 al centro</th></tr>
</thead><tbody>
<tr><th scope="row">B28</th><td>700 MHz</td><td>113,3 dB / 41,1 m</td><td>115,7 dB / 47,1 m</td></tr>
<tr><th scope="row">B20</th><td>800 MHz</td><td>114,5 dB / 38,5 m</td><td>116,8 dB / 44,0 m</td></tr>
<tr><th scope="row">B8</th><td>900 MHz</td><td>115,5 dB / 36,3 m</td><td>117,8 dB / 41,5 m</td></tr>
<tr><th scope="row">B3</th><td>1800 MHz</td><td>121,5 dB / 25,7 m</td><td>123,9 dB / 29,4 m</td></tr>
<tr><th scope="row">B1</th><td>2100 MHz</td><td>122,9 dB / 23,7 m</td><td>125,2 dB / 27,2 m</td></tr>
<tr><th scope="row">B7</th><td>2600 MHz</td><td>124,7 dB / 21,3 m</td><td>127,1 dB / 24,4 m</td></tr>
</tbody></table></div>
<p>Fonti metodologiche: ITU-R P.525, ITU-R P.526, Open-Meteo elevation, OpenTopodata SRTM30m.</p>
<h3>Risultato delle 18 simulazioni DEM</h3>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Simulazioni DEM" style="overflow-x:auto"><table><caption>Simulazioni DEM</caption><thead>
<tr><th scope="col">Punto candidato</th><th scope="col">Quota terreno m</th><th scope="col">Dislivello m</th><th scope="col">Elevazione°</th><th scope="col">LOS geometrica k=1</th><th scope="col">Margine 60% B3</th><th scope="col">Margine 60% B20</th></tr>
</thead><tbody>
<tr><th scope="row">320080 (stima)</th><td>40</td><td>−113</td><td>−0,334</td><td>sì</td><td>+4,0 m</td><td>+3,1 m</td></tr>
<tr><th scope="row">320310 (stima)</th><td>2</td><td>−151</td><td>−0,360</td><td>sì</td><td>−2,9 m</td><td>−10,2 m</td></tr>
<tr><th scope="row">Torre Acquedotto Vodafone</th><td>42</td><td>−111</td><td>−0,329</td><td>sì</td><td>+4,0 m</td><td>+3,2 m</td></tr>
<tr><th scope="row">Strada della Macchia</th><td>36</td><td>−117</td><td>−0,354</td><td>sì</td><td>+4,0 m</td><td>+1,1 m</td></tr>
<tr><th scope="row">Strada Murelle</th><td>28</td><td>−125</td><td>−0,311</td><td>sì</td><td>+4,0 m</td><td>+3,8 m</td></tr>
</tbody></table></div>
<p>Il modello segnala terreno libero lungo le direttrici dei due punti stimati in condizioni geometriche (k=1), a parità di ipotesi sulle antenne. Il punto 320310 mostra intrusione nella fascia del 60% della prima zona di Fresnel, con margine B3 minimo a circa 16,0 km dalla cupola. B20 presenta un raggio maggiore; la riduzione di FSPL alle basse frequenze va quindi valutata insieme alla diffrazione. Il candidato Torre Acquedotto è circa 15,66 km dalla cupola e si allinea quasi esattamente agli eNodeB stimati. È la miglior ipotesi geografica di compromesso Iliad/ho. da misurare, previa verifica della rete effettivamente utilizzata da ho. Le quote dei due punti stimati non sono quote certe dei tralicci. Poggio Greppone, pur essendo a 9,19 km, presenta margine LOS radio −134,3 m, e le alternative nord/ovest sono generalmente sfavorite dall&#x27;orografia. Montalto Le Memorie è marginale (LOS radio circa 0 m, B3 −9,4 m). La tabella CSV riporta anche LOS k=1 e margini per tutte e sei le frequenze nominali. Il PDF dei profili rappresenta B3 e B20 per ciascun punto. Il campionamento è 81 punti per tratta, 8 profili Copernicus GLO-90 / Open-Meteo e 10 SRTM30m / OpenTopodata; trascurare il dettaglio inferiore all&#x27;intervallo di campionamento e agli errori DEM.</p>
<h2>5. RUT955 e scelta antenna</h2>
<p>RUT955 Cat 4, due porte LTE SMA femmina MAIN/AUX, singolo modem con due slot. La variante europea O/H supporta B1/B3/B7/B8/B20; B28 non è universale. Varianti T/Z prevedono B28A e V B28; la variante M non ha B20. Verificare codice prodotto completo e modulo sul dispositivo o sulla scheda etichetta prima di pianificare B28. La BTS corrente è già effettivamente in B3; disponibilità delle altre bande per ciascun sito non accertata. I conteggi tecnologia indicati nelle mappe non consentono di ricostruire le singole frequenze.</p>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Confronto antenne" style="overflow-x:auto"><table><caption>Confronto antenne</caption><thead>
<tr><th scope="col">Prodotto</th><th scope="col">Copertura LTE</th><th scope="col">Guadagno dichiarato</th><th scope="col">Cavo / polarizzazione</th><th scope="col">Prezzo rilevato</th></tr>
</thead><tbody>
<tr><th scope="row">Poynting XPOL-2-5G V3-01</th><td>617–960, 1710–2170, 2300–2700 MHz (attuale)</td><td>9 dBi bassi, 10 dBi medi/alti; 11 dBi sopra 3 GHz</td><td>2×5 m HDF195, SMA M, ±45°</td><td>€210,95 + €4</td></tr>
<tr><th scope="row">KASER LPDA</th><td>698–2700 / 3300–3800 MHz</td><td>fino a 12 dBi, 7–12 dichiarati</td><td>2×10 m N–SMA, inclinazioni da verificare</td><td>€119,99 ordinabile</td></tr>
<tr><th scope="row">KASER V3</th><td>698–2700 / 3300–3800 MHz</td><td>fino a 12 dBi</td><td>2×10 m N–SMA, MIMO</td><td>€119,99 esaurita</td></tr>
<tr><th scope="row">Panorama WMM 8G-7-38-5SP</th><td>698–960, 1710–2170, 2396–2700 MHz</td><td>6 / 9 / 9 dBi picco</td><td>2×5 m CS29, SMA M, ±45°</td><td>€184,22 IVA inclusa, preventivo</td></tr>
</tbody></table></div>
<p>Poynting scheda storica: cavo HDF195 0,35 dB/m a 900 MHz, 0,53 a 2000, 0,60 a 2500. Stima massimi netti per ramo prima di connettori e protezioni B28 ≈7,5 dBi; B20 7,4; B8 7,25; B3 7,5; B1 7,3; B7 6,9. Questi sono limiti derivati da picchi sottobanda; non sono curve misurate per ogni frequenza. Guadagno di rami MIMO non si somma. IP65, −40/+80°C, radome ASA, staffa standard fino a 160 km/h, antenna fino a 250 km/h con staffa opzionale BRKT-030 secondo datasheet. I diagrammi polari azimut/elevazione sono pubblicati ma HPBW e fronte/retro numerici non tabulati. Panorama IP65 e −45/+80°C, grafici polari pubblicati (porte 8,6/7,5 dBi simulati pre-cavo a 1800 MHz), perdite/metrica vento/HPBW/F-B non quantificabili con la pagina consultata. KASER non documenta nelle fonti esaminate perdite cavo, diagrammi, HPBW, F/B, polarizzazione numerica, classe IP o valore vento. Se il cavo di 10 m avesse perdite HDF195, a B3 circa 5 dB, il picco di 12 dBi scenderebbe a circa 7 dBi netti prima di ulteriori perdite. Questo è uno scenario e non una specifica KASER. La documentazione RF e meccanica rende Poynting preferibile; la versione V3-02 con N femmina e cavi low-loss su misura è alternativa per posa superiore ai 5 m.</p>
<p>Fonti: Poynting ufficiale, datasheet 2020 con diagrammi pp. 3–5, eBay disponibilità 10, Galaxus €214,12, KASER LPDA, KASER V3, Panorama datasheet, Sphinx Italia, Teltonika PCN, varianti RUT955. Prezzi e stock sono istantanee web del 17/12/2026, da riconfermare prima dell&#x27;acquisto.</p>
<h2>6. Progetto di installazione</h2>
<p>Scegliere palo indipendente dalla cupola, fuori dal suo inviluppo di rotazione e dalle linee di vista degli strumenti. Posizionamento iniziale 4 m rispetto al terreno, da adattare a sicurezza meccanica, raffiche, spazi e ostacoli immediati. Verificare più quote con prova temporanea in sicurezza prima del fissaggio permanente. Puntare il pannello secondo il nord vero ricavato da un riferimento cartografico visibile, oppure bussola lontana da acciaio/motori corretta per declinazione. Prima orientazione 163° vero, circa 159° magnetico; inclinazione iniziale 0° e variazioni ±2° fino al migliore margine. Per LPDA sarebbe necessario rispettare configurazione ±45° e distanziamento previsto dal produttore. Con pannello il cross-pol è integrato.</p>
<p>Posare i due cavi di lunghezze e perdite comparabili, senza schiacciamenti, curve strette o bobine, segregati dai cavi di potenza e dai motori. Entrate stagne con pressacavo appropriato, gocciolatoio e nastro autoagglomerante resistente UV sulle giunzioni esposte. Router riparato all&#x27;interno, vicino al passaggio cavi. Se servono cavi più lunghi, calcolare la perdita per banda e due connettori; scegliere cavo e connettori da 50 Ω compatibili. Tenere libere le porte LTE, non collegare il ramo LTE alle porte Wi-Fi/GPS. Scambiare soltanto a router disalimentato, con tecnico presente e finestra autorizzata.</p>
<p>La progettazione di palo, equipotenzialità, messa a terra e protezioni antifulmine spetta a installatore qualificato in base alla valutazione del rischio e al sistema di terra del sito. Due SPD coassiali 50 Ω progettati per LTE, bassa perdita e compatibili con le frequenze e la potenza, installati presso ingresso al volume protetto e collegati secondo progetto equipotenziale. Non improvvisare una terra autonoma né una protezione garantita contro fulminazione diretta. Riferimento tecnico - IEC 62305-2:2024, valutazione del rischio da fulminazione. Distanza prudenziale dagli apparati scientifici e di controllo, da verificare empiricamente durante attività scientifica. Non interporre ostacoli nel fascio e non portare i cavi vicino all&#x27;alimentazione dei sensori. Verificare che struttura, cavi e scaricatori rispettino prescrizioni e manuali di montaggio.</p>
<p>Distinta indicativa: antenna V3-01 €214,95 consegnata (offerta rilevata); palo zincato e supporto dimensionato, 2 SPD, 2 brevi adattatori/jumper solo se necessari, pressacavi, fissaggi resistenti UV, protezione esterna e materiali di terra da quotare in base al progetto, montaggio e collaudo da quotare. La distinta materiali CSV aggiunge esempi di mercato: palo indicativo CBVICKY 4 m €29,90 (Testa Elettrica, configurazione meccanica da qualificare), DEHN DGA G SMA 929039 0–5,8 GHz €240,77 ciascuno IVA inclusa (TME, non in stock), nastro 3M Scotch 23 €27,37 (Nautica Store Italia). Subtotale riferimenti €753,76, inclusi antenna e trasporto antenna; restano da quotare protezioni effettivamente disponibili, struttura dimensionata, passacavi divisibili con tenuta e gommini, cablaggio, terra, materiali di fissaggio e manodopera. Non costituisce un preventivo. Fonti: Testa Elettrica, DEHN scheda, TME, Nautica Store, icotek KVT-ER.</p>
<h2>7. Collaudo replicabile</h2>
<ol role="list" style="list-style:none">
<li>1. Prima della trasferta salvare inventario e osservazioni di sola lettura, predisporre operatore locale, collegamento di soccorso e piano di rollback. Autorizzare espressamente la finestra di test per cambio antenna/SIM e traffico di prova. Registrare WAN effettiva, SIM, banda e contatori prima di avviare test. Evitare trasferimenti scientifici durante benchmark.</li>
<li>2. Baseline con antenne originali: registrare almeno 12 campioni a intervalli di 10 s e tre ripetizioni DL/UL su stesso endpoint, ping 100 pacchetti e jitter. Misurare entrambe le SIM soltanto con commutazione autorizzata. Registrare ora, meteo, banda, cella, RSRP, RSRQ, SINR, RSSI, PCI/EARFCN se disponibili. Verificare che traffico del test attraversi il percorso LTE previsto e non WAN Wired. Non confondere perdita di pacchetti da ICMP rate limit con perdita applicativa.</li>
<li>3. Installare il pannello su fissaggio temporaneo sicuro. Prima puntare 163° geografici e variare da 143 a 183° a passi di 5°, assestamento di circa 45–60 s per punto, registrare 12 letture a 10 s. Ripetere a 192–211° e per le altre direttrici realistiche incluse alternative Vodafone. In ogni punto registrare cella e banda; non confrontare direttamente RSRP fra celle senza contesto.</li>
<li>4. Sul miglior settore effettuare passi di 1° per ±5°, poi inclinazione ±2° per volta e, se possibile, diversa quota. Usare mediana e minimo SINR, RSRQ, stabilità ECI e upload ripetuto. Il miglior RSSI da solo è insufficiente.</li>
<li>5. Misurare prestazioni per Iliad e ho. Mobile con la stessa geometria. Se un orientamento ottimo Iliad rende inaffidabile ho, scegliere compromesso con margine su entrambe, oppure valutare antenna omnidirezionale ad alto rendimento o secondo modem/router con antenna dedicata (progetto distinto). Confermare la modalità e il percorso di failover WAN e SIM con operatore locale, soltanto dopo autorizzazione. Misurare durata indisponibilità e recupero dei servizi RMS/VPN e applicativi.</li>
<li>6. Monitoraggio 24–48 ore, campionando radio e reachability ogni 60–300 s. Eseguire throughput in finestre distribuite (ore di punta e notturne), con un file astronomico rappresentativo e checksum dopo il trasferimento. Annotare cambi cella, perdite, riconnessioni e interruzioni. Verificare una sessione astronomica notturna, qualità dati, controllo remoto e interferenze agli apparati.</li>
<li>7. Convalidare i criteri minimi e la robustezza di entrambe le SIM; conservare file misure con indirizzo, versione e orientamento. Se peggiorano connettività o controllo, attuare rollback locale concordato e ripetere baseline. Annotare separatamente dati misurati e ipotesi.</li>
</ol>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Indicatori di collaudo" style="overflow-x:auto"><table><caption>Indicatori di collaudo</caption><thead>
<tr><th scope="col">Indicatore</th><th scope="col">Minimo progettuale</th><th scope="col">Ideale</th></tr>
</thead><tbody>
<tr><th scope="row">RSRP</th><td>≥ −95 dBm</td><td>≥ −85 dBm</td></tr>
<tr><th scope="row">RSRQ</th><td>≥ −12 dB</td><td>≥ −10 dB</td></tr>
<tr><th scope="row">SINR</th><td>≥ +10 dB</td><td>≥ +20 dB</td></tr>
<tr><th scope="row">Download</th><td>≥ 30 Mbps</td><td>≥ 80 Mbps</td></tr>
<tr><th scope="row">Upload</th><td>≥ 10 Mbps</td><td>≥ 30 Mbps</td></tr>
<tr><th scope="row">Packet loss</th><td>&lt; 1%</td><td>0%</td></tr>
</tbody></table></div>
<p>Latenza e jitter: misurare mediana, 95° percentile e massimo sul medesimo endpoint; rilevare timeout e disconnessioni. Definire la soglia operativa applicativa durante il collaudo. Gli obiettivi sono criteri di progetto; nessuna previsione garantisce il loro raggiungimento. Il RUT955 Cat 4, carico rete, vincoli operatore e qualità uplink incidono sui risultati.</p>
<h2>8. Allegati e stato</h2>
<ul role="list" style="list-style:none">
<li>• Tabella BTS CSV, mappa HTML e KML, dati profili e PDF Fresnel nella cartella di studio. Indicano esplicitamente stime OpenCellID e siti verificati da LTE Italy senza associazione certa agli eNodeB.</li>
<li>• Registro Excel con misure originali e rilevazione amministrativa, criteri di accettazione e confronto antenne/materiali.</li>
<li>• Relazione e PDF riepilogativo. Le informazioni a confidenza bassa restano da verificare con coordinate/operatori ufficiali, PCI/EARFCN, verifica fisica e misure georeferenziate.</li>
</ul>
<p>La connettività effettiva resta da collaudare. Nessun acquisto e nessuna modifica al router sono stati effettuati durante lo studio. La scelta dell&#x27;antenna e il puntamento di partenza si basano sui dati raccolti, sulle ipotesi documentate e richiedono validazione in campo.</p>
</section>

## Collegamenti del PDF

<ul data-lte-links="true">
<li>Pagina 1 · <a href="https://wiki.teltonika-networks.com/view/RUT955_Mobile_%28legacy_WebUI%29">RUT955 Mobile</a></li>
<li>Pagina 1 · <a href="https://wiki.teltonika-networks.com/view/RUT955_WAN_%28legacy_WebUI%29">RUT955 WAN</a></li>
<li>Pagina 2 · <a href="https://lteitaly.it/it/public/map.php">LTE Italy mappa</a></li>
<li>Pagina 2 · <a href="https://lteitaly.it/it/public/worker-min.js">LTE Italy worker JS</a></li>
<li>Pagina 2 · <a href="https://huggingface.co/datasets/yuiseki/opencellid/resolve/main/parquet/2026-10-06/cell_towers.parquet">OpenCellID Parquet</a></li>
<li>Pagina 2 · <a href="https://docs.opencellid.org/docs/downloads/database-format">Formato OpenCellID</a></li>
<li>Pagina 2 · <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a></li>
<li>Pagina 2 · <a href="https://www.ngdc.noaa.gov/geomag/declination.shtml">NOAA</a></li>
<li>Pagina 2 · <a href="https://www.arpat.toscana.it/impianti-di-radiocomunicazione/">ARPAT</a></li>
<li>Pagina 2 · <a href="https://www.cellmapper.net/">CellMapper</a></li>
<li>Pagina 2 · <a href="https://maps.agcom.it/">AGCOM</a></li>
<li>Pagina 3 · <a href="https://www.itu.int/rec/R-REC-P.525-5-202411-I/en">ITU P.525</a></li>
<li>Pagina 3 · <a href="https://www.itu.int/rec/R-REC-P.526/en">ITU P.526</a></li>
<li>Pagina 3 · <a href="https://open-meteo.com/en/docs/elevation-api">Open-Meteo</a></li>
<li>Pagina 3 · <a href="https://www.opentopodata.org/datasets/srtm/">OpenTopodata</a></li>
<li>Pagina 4 · <a href="https://poynting.tech/antennas/xpol-2-5g/">Poynting</a></li>
<li>Pagina 4 · <a href="https://www.netxl.com/poynting/docs/xpol-2-5g-10-datahseet.pdf">Scheda XPOL</a></li>
<li>Pagina 4 · <a href="https://www.ebay.it/itm/407403143173">eBay</a></li>
<li>Pagina 4 · <a href="https://www.galaxus.it/it/s1/product/poynting-xpol-2-5g-3g-4g-5g-gsm-antenna-wifi-66676073">Offerta XPOL</a></li>
<li>Pagina 4 · <a href="https://www.kaserstore.com/products/kaser-antenna-lpda-5g-4g-lte-esterno-mimo-logaritmica-698-2700-3300-3800-mhz-guadagno-fino-12-dbi-n-sma-ts9-cavi-da-10m">KASER LPDA</a></li>
<li>Pagina 4 · <a href="https://www.kaserstore.com/products/kaser-antenna-5g-4g-lte-pannello-esterno-mimo-698-2700-3300-3800-mhz-guadagno-fino-12-dbi-cavi-da-10m-v3">KASER V3</a></li>
<li>Pagina 4 · <a href="https://panorama-antennas.com/wp-content/uploads/2022/11/Datasheet-WMM8G-7-38-5.pdf">Scheda Panorama</a></li>
<li>Pagina 4 · <a href="https://sphinxitalia.it/panorama-antennas-wmm8g-7-38-5sp-antenna-4g-lte-5g-mimo-direzionale">Offerta Panorama</a></li>
<li>Pagina 4 · <a href="https://wiki.teltonika-networks.com/view/RUT955_Product_Change_Notifications">RUT955 aggiornamenti</a></li>
<li>Pagina 4 · <a href="https://nordtechnology.s3.amazonaws.com/uploads/RUT955-product-spec-NORD.pdf#page=10">RUT955 specifiche</a></li>
<li>Pagina 5 · <a href="https://webstore.iec.ch/en/publication/28137">IEC 62305-2</a></li>
<li>Pagina 5 · <a href="https://dev.testaelettrica.it/17-pali-staffe-kit-viteria">Pali e staffe</a></li>
<li>Pagina 5 · <a href="https://www.dehn.it/it-IT/store/f/295366/dehngate-limitatore-per-connessione-coassiale-7f1144a6">Limitatore coassiale</a></li>
<li>Pagina 5 · <a href="https://www.tme.eu/it/details/dehn-929039/limitatori-di-sovracorrente/dehn/dga-g-sma/">DEHN</a></li>
<li>Pagina 5 · <a href="https://www.nauticastoreitalia.it/articolo/nastro-autoagglomerante-3m-scotch-23-per-cavi-elettrici/?id=4430">Nastro isolante</a></li>
<li>Pagina 5 · <a href="https://www.icotek.com/it/prodotti/pressacavi/kvt-er">Passacavi</a></li>
</ul>
