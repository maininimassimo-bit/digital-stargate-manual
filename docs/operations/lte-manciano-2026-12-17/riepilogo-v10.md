---
search:
  exclude: true
---

# Archivio LTE · Riepilogo v1.0

**Documento storico del 17 dicembre 2026.** Trascrizione del [PDF originale](Riepilogo-tecnico.pdf). Per gli aggiornamenti successivi consulta lo [studio LTE](index.md). Le condizioni e le proposte qui riportate si riferiscono alla data del documento.

Le tabelle si possono scorrere con le frecce laterali dopo averle selezionate con Tab. I collegamenti originali sono raccolti in fondo per pagina.

<section data-lte-transcript="true">
<h2>Ottimizzazione della connettività 4G</h2>
<p>Osservatorio Digital StarGate • Manciano, Grosseto Riepilogo tecnico e decisione preliminare | 17 dicembre 2026</p>
<h2>Decisione preliminare</h2>
<p>Poynting XPOL-2-5G V3-01, MIMO 2×2, cavi originali da 5 m e palo indipendente. Puntamento iniziale 163° geografici (circa 159° magnetici). Valutare la stabilità, SINR e upload di entrambe le SIM prima del fissaggio definitivo.</p>
<h2>Risultati radio osservati</h2>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Risultati radio" style="overflow-x:auto"><table><caption>Risultati radio</caption><thead>
<tr><th scope="col">Misura</th><th scope="col">Cella / eNodeB</th><th scope="col">Banda / SIM</th><th scope="col">RSRP</th><th scope="col">RSRQ</th><th scope="col">SINR</th></tr>
</thead><tbody>
<tr><th scope="row">Utente 1</th><td>81940486 / 320080</td><td>n.d.</td><td>−109</td><td>−17</td><td>−13,1</td></tr>
<tr><th scope="row">Utente 2</th><td>81999361 / 320310</td><td>B3, Iliad</td><td>−110</td><td>−17</td><td>−6,3</td></tr>
<tr><th scope="row">17/12 17:36</th><td>81999361 / 320310</td><td>B3, SIM 1 Iliad</td><td>−110</td><td>−17</td><td>−5,7</td></tr>
</tbody></table></div>
<p>Unità: RSRP dBm, RSRQ e SINR dB. RSSI rispettivamente −67, −75, −75 dBm. La qualità radio attuale richiede miglioramenti consistenti. Le evidenze sono compatibili con multipath, carico, rumore o sovrapposizione di celle. L’interferenza tra BTS non è dimostrata.</p>
<h2>RUT955 e continuità operativa</h2>
<p>Firmware RUT9XX_R_00.06.09.5. SIM 1 attiva e primaria, Iliad. WAN Wired e failover WAN abilitato. La commutazione automatica delle SIM risulta disabilitata. Verificare con prova autorizzata il percorso WAN e la seconda SIM. Revisione hardware, modem, PCI, EARFCN e celle adiacenti non acquisiti. B3 è verificata; B28 dipende dalla variante del router.</p>
<p>Fonti: lettura locale Web UI (sola lettura), documentazione Mobile legacy, varianti hardware.</p>
<h2>Direttrici e terreno</h2>
<p>Coordinate cupola 42,48016726767645 N / 11,563335303045305 E; quota terreno 152–153 m s.l.m.</p>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Direttrici" style="overflow-x:auto"><table><caption>Direttrici</caption><thead>
<tr><th scope="col">Identificativo (stima)</th><th scope="col">Lat. / lon.</th><th scope="col">km</th><th scope="col">Vero</th><th scope="col">Magnetico</th></tr>
</thead><tbody>
<tr><th scope="row">320080</th><td>42.34490 / 11.62290</td><td>15,805</td><td>161,91°</td><td>157,93°</td></tr>
<tr><th scope="row">320310</th><td>42.30110 / 11.63270</td><td>20,695</td><td>163,96°</td><td>159,98°</td></tr>
<tr><th scope="row">Torre Acquedotto Vodafone (candidato)</th><td>42.34539 / 11.61909</td><td>15,659</td><td>162,94°</td><td>158,96°</td></tr>
</tbody></table></div>
<p>Le due posizioni OpenCellID sono record della rete Iliad 222/50 con una osservazione per eNodeB e settore 0. I settori osservati dal router non sono nello snapshot. L’associazione con i tralicci fisici resta da verificare. LTE Italy conferma siti comunitari nell’area, senza legame univoco ai due eNodeB.</p>
<h2>Verifica DEM e Fresnel</h2>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Terreno e Fresnel" style="overflow-x:auto"><table><caption>Terreno e Fresnel</caption><thead>
<tr><th scope="col">Punto</th><th scope="col">Quota / Δ terreno</th><th scope="col">Elev.</th><th scope="col">LOS*</th><th scope="col">Margine 60% B3 / B20</th></tr>
</thead><tbody>
<tr><th scope="row">320080</th><td>40 / −113 m</td><td>−0,334°</td><td>Sì</td><td>+4,0 / +3,1 m</td></tr>
<tr><th scope="row">320310</th><td>2 / −151 m</td><td>−0,360°</td><td>Sì</td><td>−2,9 / −10,2 m</td></tr>
<tr><th scope="row">Torre Acquedotto</th><td>42 / −111 m</td><td>−0,329°</td><td>Sì</td><td>+4,0 / +3,2 m</td></tr>
</tbody></table></div>
<p>*Simulazione con altezze ipotetiche +4 m osservatorio e +25 m BTS. LOS geometrica k=1; margini radio k=4/3. FSPL B3 rispettivamente 121,52 / 123,86 / 121,44 dB. F1 massimo B3 circa 25,7 m e 29,4 m per i due eNodeB. Il punto 320310 presenta intrusione nella fascia del 60% della zona di Fresnel.</p>
<p>Profili completi su 18 direttrici. Poggio Greppone, pur più vicino (9,19 km), mostra forte ostacolo orografico. Le Memorie è marginale; il settore Torre Acquedotto è il candidato più interessante per una verifica di compromesso Iliad/ho.</p>
<p>Fonti: OpenCellID snapshot 2026-10-06, LTE Italy, Open-Meteo, OpenTopodata SRTM, NOAA WMM2025, ITU P.525.</p>
<h2>Antenna e collaudo</h2>
<p>Selezione su prestazioni RF, cavi, documentazione e robustezza.</p>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Antenne" style="overflow-x:auto"><table><caption>Antenne</caption><thead>
<tr><th scope="col">Prodotto</th><th scope="col">Guadagno dichiarato</th><th scope="col">Cavi</th><th scope="col">Prezzo</th></tr>
</thead><tbody>
<tr><th scope="row">Poynting V3-01</th><td>9–10 dBi sottobande LTE</td><td>2 × 5 m HDF195</td><td>€210,95 + €4</td></tr>
<tr><th scope="row">KASER LPDA</th><td>fino a 12 dBi</td><td>2 × 10 m</td><td>€119,99</td></tr>
<tr><th scope="row">KASER V3</th><td>fino a 12 dBi</td><td>2 × 10 m</td><td>€119,99 (esaurita)</td></tr>
<tr><th scope="row">Panorama WMM8G</th><td>6–9 dBi</td><td>2 × 5 m</td><td>€184,22 (preventivo)</td></tr>
</tbody></table></div>
<p>XPOL V3-01: SMA maschio, ±45°, IP65. Limite stimato di guadagno netto B3 circa 7,5 dBi per ramo, prima di connettori e scaricatori. La scheda Poynting fornisce diagrammi e perdite cavo. Per posa più lunga valutare V3-02 con cavo a bassa perdita. Prezzi rilevati il 17/12/26; accessori e posa da preventivare.</p>
<h2>Installazione e verifica</h2>
<ol role="list" style="list-style:none">
<li>1. Palo indipendente, altezza nominale 4 m, orientamento 163° vero, inclinazione iniziale 0°. Posa coassiali 50 Ω, protezione esterna e progetto equipotenziale e antifulmine a cura di installatore qualificato.</li>
<li>2. Baseline con antenne originali; applicare nuova antenna in finestra autorizzata. Scan orizzontale ±20° a 5°, poi ±5° a 1°; assestamento e almeno 12 campioni per punto. Provare entrambe le SIM, misurare uplink, download, latenza, jitter e perdita pacchetti sul percorso LTE effettivo.</li>
<li>3. Monitorare 24–48 h e una sessione astronomica notturna, verificare trasferimento file e controllo remoto; misura di commutazione SIM e WAN solo con presenza locale, autorizzazione e rollback concordato.</li>
</ol>
<div class="dsg-lte-samples" role="region" tabindex="0" aria-label="Obiettivi" style="overflow-x:auto"><table><caption>Obiettivi</caption><thead>
<tr><th scope="col">Obiettivo</th><th scope="col">Minimo</th><th scope="col">Ideale</th></tr>
</thead><tbody>
<tr><th scope="row">RSRP / RSRQ / SINR</th><td>−95 dBm / −12 dB / +10 dB</td><td>−85 / −10 / +20</td></tr>
<tr><th scope="row">Download / upload</th><td>30 / 10 Mbps</td><td>80 / 30 Mbps</td></tr>
<tr><th scope="row">Packet loss</th><td>&lt;1%</td><td>0%</td></tr>
</tbody></table></div>
<p>Fonti: Poynting, datasheet, KASER, Panorama, IEC 62305-2. Procedure complete e fonti commerciali nella relazione.</p>
</section>

## Collegamenti del PDF

<ul data-lte-links="true">
<li>Pagina 1 · <a href="https://wiki.teltonika-networks.com/view/RUT955_Mobile_%28legacy_WebUI%29">RUT955 Mobile</a></li>
<li>Pagina 1 · <a href="https://wiki.teltonika-networks.com/view/RUT955_Product_Change_Notifications">Varianti RUT955</a></li>
<li>Pagina 2 · <a href="https://huggingface.co/datasets/yuiseki/opencellid">OpenCellID</a></li>
<li>Pagina 2 · <a href="https://lteitaly.it/it/public/map.php">LTE Italy</a></li>
<li>Pagina 2 · <a href="https://open-meteo.com/en/docs/elevation-api">Open-Meteo</a></li>
<li>Pagina 2 · <a href="https://www.opentopodata.org/datasets/srtm/">OpenTopodata</a></li>
<li>Pagina 2 · <a href="https://www.ngdc.noaa.gov/geomag/declination.shtml">NOAA</a></li>
<li>Pagina 2 · <a href="https://www.itu.int/rec/R-REC-P.525-5-202411-I/en">ITU P.525</a></li>
<li>Pagina 3 · <a href="https://poynting.tech/antennas/xpol-2-5g/">Poynting</a></li>
<li>Pagina 3 · <a href="https://www.netxl.com/poynting/docs/xpol-2-5g-10-datahseet.pdf">Scheda XPOL</a></li>
<li>Pagina 3 · <a href="https://www.kaserstore.com/collections/mondo-4g-5g-lte">KASER</a></li>
<li>Pagina 3 · <a href="https://panorama-antennas.com/wp-content/uploads/2022/11/Datasheet-WMM8G-7-38-5.pdf">Scheda Panorama</a></li>
<li>Pagina 3 · <a href="https://webstore.iec.ch/en/publication/28137">IEC 62305-2</a></li>
</ul>
