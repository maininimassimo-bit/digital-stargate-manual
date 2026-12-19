# Digital StarGate | Studio connettività LTE

**[Verifiche H-A e progetto H-B](HA.md)** · Continuità dei servizi, commutazione SIM, recuperabilità e controlli da completare.

**[Monitoraggio operativo F-B](FB.md)** · Correlazione degli avvii di router e Allsky, DNS, backup e telemetria.

**[Monitoraggio F-A](FA.md)** · Verifiche di rete, dashboard e campagna LTE di sette giorni.

**[E05.1–E05.4 ed E04](E05.md)** · Tempi reali del watchdog, UPS, registrazione remota e verifica VPN.

**[E01–E03](TerB.md)** · Ripristinate due regole SMS alle 16.25. Verifica del recapito al prossimo evento.

**[B2-B1 ter-A](TerA.md)** · Regole di notifica assenti nel pomeriggio e vincolo firmware 7V.

**[Correzione avvisi e diagnosi C01–C04](Cbis.md)** · 18 dicembre 2026 · Profili radio e verifica GNSS.

**[Verifiche B2-B1](B2B1.md)** · 18 dicembre 2026 · [Checklist per Manciano](Visita-Manciano.md)

**[Fattibilità WANplex W01–W10](WANplex.md)** · 18 dicembre 2026 · Confronto router, costi, consumi e prove proposte.

**Osservatorio Manciano (GR) • 17 dicembre 2026 • Relazione tecnica v1.1**

**[Audit v1.4 · HTTPS, L2TP e fasi B2-A, B1 e pacchetto A](Audit-router-2026-12-17.md)** — Backup, DDNS, notifiche, accessi, VPN e continuità operativa.

Alle 19:20 sono stati verificati il controllo ogni 60 secondi e il rientro su SIM1 dopo 30 minuti con incremento di 30 minuti. Vedi l’[aggiornamento operativo](Audit-router-2026-12-17.md). Il PDF v1.1 conserva il rilievo delle 18:20.


| Campo | Valore |
|---|---|
| Identificativo | DSG-OPS-LTE-20261217 |
| Stato | Audit router e prova manuale Dual SIM completati, collaudo antenna e failover automatico da eseguire |
| Ambito | Backup LTE del RUT955, antenne esterne MIMO 2×2 |
| Pubblicazione | Integrale autorizzata dall’Owner il 17/12/2026 |

Il dossier è un approfondimento del [Capitolo 5 – Infrastruttura di rete](../../chapters/05-infrastruttura-rete.md). La baseline del 09/10/2026 identifica Starlink come Main WAN e Mobile quale backup abilitato. La rilevazione del 17/12/2026 mostra WAN Wired e SIM Iliad registrata. Non attesta un test di failover o che il traffico di controllo viaggiasse su LTE.

## Documentazione e allegati

Per navigare tra titoli e celle con un lettore di schermo, scegli le versioni HTML delle relazioni, del riepilogo e dei profili. Nelle tabelle dei profili, premi Invio sul nome del sito per aprire i dati e Tab per raggiungere la tabella.

| Documento | File |
|---|---|
| Relazione iniziale v1.0 | [Relazione storica HTML](relazione-v10.md) · [Relazione PDF](Relazione-tecnica.pdf) |
| Aggiornamento v1.1: audit RUT955, prova Dual SIM e proposte | [Relazione audit](Audit-router-2026-12-17.md) · [Audit storico HTML](audit-v11.md) · [Audit PDF](Audit-router-2026-12-17.pdf) |
| Riepilogo iniziale v1.0 | [Riepilogo storico HTML](riepilogo-v10.md) · [Riepilogo PDF](Riepilogo-tecnico.pdf) |
| Posizioni e direttrici | [Mappa interattiva HTML](Mappa-BTS-Manciano.html) · [KML per Google Earth](Mappa-BTS-Manciano.kml) |
| Comparazione dei 19 collegamenti | [CSV](BTS-candidate.csv) |
| Profili altimetrici e zone di Fresnel | [Tabelle HTML dei 19 profili](profili.md) · [PDF dei profili](Profili-DEM-Fresnel.pdf) · [campioni DEM JSON](Profili-DEM-Fresnel.json) |
| Antenne | [Tabella comparativa CSV](Confronto-antenne.csv) |
| Distinta materiali | [Prezzi e fornitori CSV](Distinta-materiali-prezzi.csv) |
| Registro e procedura di collaudo | [Excel](Registro-collaudo.xlsx) |
| Metodo di calcolo riproducibile | [Script Python](geografia.py) |

Per ripetere i calcoli usare una copia della cartella con Python, `geographiclib`, `requests`, `matplotlib` e `folium`; lo script riusa i campioni DEM JSON disponibili e rigenera gli allegati geografici nella stessa cartella. I risultati pubblicati incorporano il nuovo punto radio SIM2 rilevato il 17 dicembre 2026.

La mappa HTML usa Leaflet e cartografia OpenStreetMap con risorse web esterne. I dati della mappa possono anche essere consultati mediante KML e CSV. Le posizioni delle tre celle OpenCellID sono stime e i dati derivati da OpenCellID mantengono l’attribuzione e la licenza [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
## Stato verificato alle 18:20 del 17/12/2026

Il successivo [audit operativo v1.1](Audit-router-2026-12-17.md) ha verificato la registrazione e la connessione dati SIM2 ho. su B1, eNodeB 67444, ECI 17265707, RSRP −120 dBm, RSRQ −15 dB, SINR −1,7 dB. La SIM1 Iliad è stata ripristinata come primaria e attiva e la commutazione automatica delle SIM è stata abilitata, salvata e riletta. WAN Wired e RMS risultavano operativi alla chiusura. Rimangono da approvare le proposte di modifica dei tempi e delle altre impostazioni e da collaudare la commutazione automatica effettiva. La revisione hardware 1105, codice RUT955H7VXXX, esclude il supporto B28 e il firmware 7.x secondo Teltonika. Il punto 67444 stimato a 153,43° geografici è incluso negli allegati aggiornati. I PDF iniziali v1.0 sono conservati come fotografia antecedente alla prova Dual SIM.

## 1. Sintesi e decisione

La priorità è migliorare la qualità del collegamento in uplink e la continuità del controllo remoto. Le sei rilevazioni disponibili mostrano qualità radio critica. Iliad è stata ricevuta su B3 e B20 e ho. su B1. La commutazione automatica SIM è stata abilitata nel successivo audit. Il suo intervento automatico e il failover WAN richiedono ancora prove controllate.

La scelta preliminare è **Poynting XPOL-2-5G V3-01**, con posa entro i due cavi originali di 5 m e palo indipendente. Il settore prioritario da esplorare è 153–164° vero, circa 149–160° magnetico, sulle tre localizzazioni OpenCellID di affidabilità bassa. Il nuovo eNodeB ho. 67444 ha una stima a 153,43° vero. La Torre Acquedotto Vodafone a 162,94° resta un sito candidato non associato alla cella ho. ricevuta. In seconda battuta si esplora il settore Le Memorie (192,48°), che mostra margini radio meno favorevoli. La direzione finale è quella che massimizza il margine radio misurato e la stabilità di entrambe le SIM, dopo verifica sul campo. Le coordinate precise dei tralicci non sono ancora confermate.

## 2. Evidenza amministrativa e misure radio

Consultazione in sola lettura della Web UI Teltonika via RMS, ore 17:36–17:37 locali. Modello RUT955 LTE, firmware RUT9XX_R_00.06.09.5, SIM 1 Iliad, registrazione home, 4G; data connection Connected. Il router riportava WAN Wired e failover link enabled. SIM 1 primaria, automatic SIM switching non selezionato. Le condizioni visualizzate per limite dati, rete assente, rete negata e fallimento connessione dati erano selezionate ma la funzione automatica risultava disabilitata. Revisione hardware e modello modem erano ancora da acquisire nella prima sessione e sono stati rilevati nell’audit successivo. MCC/MNC nel router, EARFCN, PCI e contatori celle adiacenti rimangono non acquisiti. Nella prima sessione non sono state eseguite modifiche o riavvii. La presenza di WAN Wired impone di accertare in collaudo quale interfaccia trasporta effettivamente i test.

| Rilevazione | Operatore / banda | ECI | eNodeB / settore | RSSI dBm | RSRP dBm | RSRQ dB | SINR dB |
|---|---|---:|---|---:|---:|---:|---:|
| 1 (utente) | non confermati | 81940486 | 320080 / 6 | −67 | −109 | −17 | −13,1 |
| 2 (utente) | Iliad B3 | 81999361 | 320310 / 1 | −75 | −110 | −17 | −6,3 |
| 3 (17/12/26) | Iliad B3, SIM 1 | 81999361 | 320310 / 1 | −75 | −110 | −17 | −5,7 |
| 4 (17/12/26 18:06) | Iliad B20, SIM 1 | 81940486 | 320080 / 6 | −67 | −110 | −17 | −11,3 |
| 5 (17/12/26 18:13) | ho. B1, SIM 2 | 17265707 | 67444 / 43 | −81 | −120 | −15 | −1,7 |
| 6 (17/12/26 18:16) | Iliad B20, SIM 1 | 81940486 | 320080 / 6 | −67 | −109 | −20 | −13,1 |

ECI = 256 × eNodeB + settore. La misura delle 17:36 richiedeva circa +15 dB per raggiungere il minimo RSRP di −95 dBm e +15,7 dB per raggiungere +10 dB SINR. La differenza fra RSSI e RSRP, unita a RSRQ e SINR, giustifica un'indagine su sovrapposizione di celle, carico, propagazione multipath, schermatura e rumore. Il singolo cambio eNodeB non dimostra interferenza né consente di ricostruire la frequenza della prima misura. Le letture successive delle 18:06 e 18:16 confermano 320080 su B20; quella SIM2 delle 18:13 conferma 67444 su B1. I campioni successivi e il rientro SIM1 sono descritti nell’audit v1.1 e nel registro Excel.

Fonte configurazione: [manuale Teltonika RUT955 Mobile legacy](https://wiki.teltonika-networks.com/view/RUT955_Mobile_%28legacy_WebUI%29), [WAN legacy](https://wiki.teltonika-networks.com/view/RUT955_WAN_%28legacy_WebUI%29).

## 3. Identificazione geografica

Cupola WGS84 42,48016726767645 N / 11,563335303045305 E; terreno 153 m Open-Meteo DEM e 152 m SRTM30m. Due stime cellulari sono state acquisite tramite interrogazione DuckDB dello snapshot OpenCellID 2026-10-06, filtrando MCC 222, LTE e intervalli ECI dei due eNodeB. La rete MNC 50 è Iliad. Entrambi i record Iliad sono del settore 0, un solo campione, posizione aggiornabile e campo range 1000 m. I settori 6 e 1 osservati dal router non sono presenti nel campione. Il range registrato non è un intervallo di confidenza geografica. Il campo unit non è sufficiente per confermare il PCI.

| eNodeB | Cella database | Lat. / lon. WGS84 | Distanza km | Azimut vero | Magnetico | Affidabilità |
|---|---:|---|---:|---:|---:|---|
| 320080 | 81940480 | 42.34490 / 11.62290 | 15,805 | 161,91° | 157,93° | bassa, stima cella |
| 320310 | 81999360 | 42.30110 / 11.63270 | 20,695 | 163,96° | 159,98° | bassa, stima cella |
| 67444 (audit SIM2) | 17265695 | 42.35950 / 11.64470 | 14,984 | 153,43° | 149,45° | bassa, stima cella |

Il record aggiuntivo 67444 è Vodafone 222/10, settore 31, un solo campione aggiornabile e range 1000 m, timestamp 16/10/2025 11:58:12 UTC. Il settore 43 effettivamente ricevuto da ho. non è presente nello snapshot. L’abbinamento della stima al traliccio richiede conferma.

Distanze geodetiche WGS84; declinazione WMM2025 +3,978° Est a dicembre 2026, quindi azimut magnetico = vero − 3,978°. La separazione di circa 2° è troppo piccola per isolare i due punti con il lobo principale di un pannello LTE convenzionale, e il margine di errore di localizzazione può essere superiore a tale separazione.

LTE Italy espone marker verificati dalla comunità e co-siti per reti 22250 e 22288, ma la vista pubblica interrogata non espone l'associazione eNodeB. Co-localizzazione e condivisione sono indizi, con attribuzione a Zefiro Net non accertata. Nei pressi della stima 320080 sono candidati Strada della Macchia (42,34449/11,60975, 5 tecnologie visualizzate), Via Aurelia (42,34252/11,61552, 2), e Torre Acquedotto Vodafone (42,34539/11,61909, 5). Per 320310 sono vicini Campeggio Riva dei Tarquini (42,29538/11,63406, microcella), Strada Murelle Montalto (42,31646/11,63707). La presenza di un marker verificato indica un sito censito dalla comunità; non prova il legame con il Cell ID ricevuto.

| Candidato geografico | km | Azimut vero | Motivazione |
|---|---:|---:|---|
| Poggio Greppone (Manciano) | 9,190 | 290,94° | co-sito anche Vodafone; profilo orografico da valutare |
| Le Memorie (Montalto) | 9,563 | 192,48° | distanza ridotta; settore meridionale |
| Pescia Romana, Via dei Glicini | 10,925 | 210,71° | alternativa meridionale |
| Capalbio, Via Aurelia | 11,434 | 229,11° | alternativa sud-occidentale |
| Pescia Fiorentina (Vodafone) | 8,243 | 236,60° | microcella; geometria backup |
| Manciano SP159 | 13,856 | 344,45° | candidato nord |
| Poggio alla Penna | 13,877 | 306,17° | candidato nord-ovest |
| Farnese, Campo Sportivo | 15,607 | 61,89° | candidato nord-est |

Fonti: [LTE Italy mappa pubblica](https://lteitaly.it/it/public/map.php), [worker mappa](https://lteitaly.it/it/public/worker-min.js), [OpenCellID snapshot](https://huggingface.co/datasets/yuiseki/opencellid/resolve/main/parquet/2026-10-06/cell_towers.parquet), [formato database](https://docs.opencellid.org/docs/downloads/database-format), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), [WMM NOAA](https://www.ngdc.noaa.gov/geomag/declination.shtml), [ARPAT impianti](https://www.arpat.toscana.it/impianti-di-radiocomunicazione/), [CellMapper](https://www.cellmapper.net/), [AGCOM](https://maps.agcom.it/). I dati geografici delle BTS non sono certificati dagli operatori. Il catasto ARPAT è stato consultato, il vecchio endpoint SIRA non risulta risolvibile; non è stata ottenuta conferma indipendente delle due associazioni. Il confronto con CellMapper non ha confermato i due siti. Timestamp OpenCellID dei record: 16/09/2025 03:28:11 UTC e 02/08/2026 20:39:49 UTC.

## 4. Verifica radioelettrica

Per ogni collegamento si confrontano quote DEM del terreno, altezza antenna e curvatura terrestre. Scenario di calcolo 4 m AGL alla cupola, 25 m AGL alla BTS, k=4/3 per propagazione nominale. Le altezze sono ipotesi e non rilievi. La visibilità ottica geometrica ha k=1; la visibilità radio k=4/3 incorpora rifrazione standard. Alberi, fabbricati, antenne effettivamente montate e rifrazione variabile possono modificare i margini. I profili allegati mostrano le ipotesi e i margini di Fresnel, con assenza di dati indicata esplicitamente.

FSPL (dB) = 32,45 + 20 log10(d in km) + 20 log10(f in MHz). F1 (m) = sqrt(λ d1 d2 / (d1+d2)), con distanze in metri. A metà tratta F1 ≈ 8,657 sqrt(d_km/f_GHz). Per una tratta libera si cerca almeno il 60% di F1. La FSPL non include attenuazioni da terreno, fogliame, cavi, polarizzazione e potenza EIRP. Non confrontarla direttamente con RSRP senza potenza per risorsa LTE e guadagni reali.

| Banda | Frequenza indicativa | 320080 FSPL / F1 al centro | 320310 FSPL / F1 al centro |
|---|---:|---:|---:|
| B28 | 700 MHz | 113,3 dB / 41,1 m | 115,7 dB / 47,1 m |
| B20 | 800 MHz | 114,5 dB / 38,5 m | 116,8 dB / 44,0 m |
| B8 | 900 MHz | 115,5 dB / 36,3 m | 117,8 dB / 41,5 m |
| B3 | 1800 MHz | 121,5 dB / 25,7 m | 123,9 dB / 29,4 m |
| B1 | 2100 MHz | 122,9 dB / 23,7 m | 125,2 dB / 27,2 m |
| B7 | 2600 MHz | 124,7 dB / 21,3 m | 127,1 dB / 24,4 m |

Fonti metodologiche: [ITU-R P.525](https://www.itu.int/rec/R-REC-P.525-5-202411-I/en), [ITU-R P.526](https://www.itu.int/rec/R-REC-P.526/en), [Open-Meteo elevation](https://open-meteo.com/en/docs/elevation-api), [OpenTopodata SRTM30m](https://www.opentopodata.org/datasets/srtm/).

### Risultato delle 19 simulazioni DEM

| Punto candidato | Quota terreno m | Dislivello m | Elevazione° | LOS geometrica k=1 | Margine 60% B3 | Margine 60% B20 |
|---|---:|---:|---:|---|---:|---:|
| 320080 (stima) | 40 | −113 | −0,334 | sì | +4,0 m | +3,1 m |
| 320310 (stima) | 2 | −151 | −0,360 | sì | −2,9 m | −10,2 m |
| 67444 (stima SIM2) | 47 | −105 | −0,321 | sì | +4,0 m | +2,2 m |
| Torre Acquedotto Vodafone | 42 | −111 | −0,329 | sì | +4,0 m | +3,2 m |
| Strada della Macchia | 36 | −117 | −0,354 | sì | +4,0 m | +1,1 m |
| Strada Murelle | 28 | −125 | −0,311 | sì | +4,0 m | +3,8 m |

Il modello segnala terreno libero lungo le direttrici dei tre punti stimati in condizioni geometriche (k=1), a parità di ipotesi sulle antenne. Il punto 320310 mostra intrusione nella fascia del 60% della prima zona di Fresnel, con margine B3 minimo a circa 16,0 km dalla cupola. B20 presenta un raggio maggiore; la riduzione di FSPL alle basse frequenze va quindi valutata insieme alla diffrazione. Il candidato Torre Acquedotto è circa 15,66 km dalla cupola e si allinea quasi esattamente agli eNodeB stimati. Resta un candidato geografico di compromesso Iliad/ho. da misurare. Il nuovo punto stimato per eNodeB 67444 è a 153,43° e va incluso nel confronto. Le quote dei tre punti stimati non sono quote certe dei tralicci. Poggio Greppone, pur essendo a 9,19 km, presenta margine LOS radio −134,3 m, e le alternative nord/ovest sono generalmente sfavorite dall'orografia. Montalto Le Memorie è marginale (LOS radio circa 0 m, B3 −9,4 m). La tabella CSV riporta anche LOS k=1 e margini per tutte e sei le frequenze nominali. Il PDF dei profili rappresenta B3 e B20 per ciascun punto, con B1 aggiunta per 67444 (margine +4,0 m e FSPL B1 122,40 dB). Il campionamento è 81 punti per tratta, 8 profili Copernicus GLO-90 / Open-Meteo e 11 SRTM30m / OpenTopodata; trascurare il dettaglio inferiore all'intervallo di campionamento e agli errori DEM.
## 5. RUT955 e scelta antenna

RUT955 Cat 4, due porte LTE SMA femmina MAIN/AUX, singolo modem con due slot. La variante europea O/H supporta B1/B3/B7/B8/B20; B28 non è universale. Varianti T/Z prevedono B28A e V B28; la variante M non ha B20. Il successivo audit ha identificato il RUT955H7VXXX, revisione 1105, modem EC25. La B28 non è supportata dalla variante H7V; la serie firmware 7.x è incompatibile con questa revisione. B3 e B20 sono osservate su SIM1, B1 su SIM2. Disponibilità delle altre bande per ciascun sito non accertata. I conteggi tecnologia indicati nelle mappe non consentono di ricostruire le singole frequenze.

| Prodotto | Copertura LTE | Guadagno dichiarato | Cavo / polarizzazione | Prezzo rilevato |
|---|---|---|---|---:|
| Poynting XPOL-2-5G V3-01 | 617–960, 1710–2170, 2300–2700 MHz (attuale) | 9 dBi bassi, 10 dBi medi/alti; 11 dBi sopra 3 GHz | 2×5 m HDF195, SMA M, ±45° | €210,95 + €4 |
| KASER LPDA | 698–2700 / 3300–3800 MHz | fino a 12 dBi, 7–12 dichiarati | 2×10 m N–SMA, inclinazioni da verificare | €119,99 ordinabile |
| KASER V3 | 698–2700 / 3300–3800 MHz | fino a 12 dBi | 2×10 m N–SMA, MIMO | €119,99 esaurita |
| Panorama WMM8G-7-38-5SP | 698–960, 1710–2170, 2396–2700 MHz | 6 / 9 / 9 dBi picco | 2×5 m CS29, SMA M, ±45° | €184,22 IVA inclusa, preventivo |

Poynting scheda storica: cavo HDF195 0,35 dB/m a 900 MHz, 0,53 a 2000, 0,60 a 2500. Stima massimi netti per ramo prima di connettori e protezioni B28 ≈7,5 dBi; B20 7,4; B8 7,25; B3 7,5; B1 7,3; B7 6,9. Questi sono limiti derivati da picchi sottobanda; non sono curve misurate per ogni frequenza. Guadagno di rami MIMO non si somma. IP65, −40/+80°C, radome ASA, staffa standard fino a 160 km/h, antenna fino a 250 km/h con staffa opzionale BRKT-030 secondo datasheet. I diagrammi polari azimut/elevazione sono pubblicati ma HPBW e fronte/retro numerici non tabulati. Panorama IP65 e −45/+80°C, grafici polari pubblicati (porte 8,6/7,5 dBi simulati pre-cavo a 1800 MHz), perdite/metrica vento/HPBW/F-B non quantificabili con la pagina consultata. KASER non documenta nelle fonti esaminate perdite cavo, diagrammi, HPBW, F/B, polarizzazione numerica, classe IP o valore vento. Se il cavo di 10 m avesse perdite HDF195, a B3 circa 5 dB, il picco di 12 dBi scenderebbe a circa 7 dBi netti prima di ulteriori perdite. Questo è uno scenario e non una specifica KASER. La documentazione RF e meccanica rende Poynting preferibile; la versione V3-02 con N femmina e cavi low-loss su misura è alternativa per posa superiore ai 5 m.

Fonti: [Poynting ufficiale](https://poynting.tech/antennas/xpol-2-5g/), [datasheet 2020 con diagrammi pp. 3–5](https://www.netxl.com/poynting/docs/xpol-2-5g-10-datahseet.pdf), [eBay disponibilità 10](https://www.ebay.it/itm/407403143173), [Galaxus €214,12](https://www.galaxus.it/it/s1/product/poynting-xpol-2-5g-3g-4g-5g-gsm-antenna-wifi-66676073), [KASER LPDA](https://www.kaserstore.com/products/kaser-antenna-lpda-5g-4g-lte-esterno-mimo-logaritmica-698-2700-3300-3800-mhz-guadagno-fino-12-dbi-n-sma-ts9-cavi-da-10m), [KASER V3](https://www.kaserstore.com/products/kaser-antenna-5g-4g-lte-pannello-esterno-mimo-698-2700-3300-3800-mhz-guadagno-fino-12-dbi-cavi-da-10m-v3), [Panorama datasheet](https://panorama-antennas.com/wp-content/uploads/2022/11/Datasheet-WMM8G-7-38-5.pdf), [Sphinx Italia](https://sphinxitalia.it/panorama-antennas-wmm8g-7-38-5sp-antenna-4g-lte-5g-mimo-direzionale), [Teltonika PCN](https://wiki.teltonika-networks.com/view/RUT955_Product_Change_Notifications), [varianti RUT955](https://nordtechnology.s3.amazonaws.com/uploads/RUT955-product-spec-NORD.pdf#page=10). Prezzi e stock sono istantanee web del 17/12/2026, da riconfermare prima dell'acquisto.

## 6. Progetto di installazione

Scegliere palo indipendente dalla cupola, fuori dal suo inviluppo di rotazione e dalle linee di vista degli strumenti. Posizionamento iniziale 4 m rispetto al terreno, da adattare a sicurezza meccanica, raffiche, spazi e ostacoli immediati. Verificare più quote con prova temporanea in sicurezza prima del fissaggio permanente. Puntare il pannello secondo il nord vero ricavato da un riferimento cartografico visibile, oppure bussola lontana da acciaio/motori corretta per declinazione. Prima orientazione 158–163° vero, circa 154–159° magnetico; inclinazione iniziale 0° e variazioni ±2° fino al migliore margine. Per LPDA sarebbe necessario rispettare configurazione ±45° e distanziamento previsto dal produttore. Con pannello il cross-pol è integrato.

Posare i due cavi di lunghezze e perdite comparabili, senza schiacciamenti, curve strette o bobine, segregati dai cavi di potenza e dai motori. Entrate stagne con pressacavo appropriato, gocciolatoio e nastro autoagglomerante resistente UV sulle giunzioni esposte. Router riparato all'interno, vicino al passaggio cavi. Se servono cavi più lunghi, calcolare la perdita per banda e due connettori; scegliere cavo e connettori da 50 Ω compatibili. Tenere libere le porte LTE, non collegare il ramo LTE alle porte Wi-Fi/GPS. Scambiare soltanto a router disalimentato, con tecnico presente e finestra autorizzata.

La progettazione di palo, equipotenzialità, messa a terra e protezioni antifulmine spetta a installatore qualificato in base alla valutazione del rischio e al sistema di terra del sito. Due SPD coassiali 50 Ω progettati per LTE, bassa perdita e compatibili con le frequenze e la potenza, installati presso ingresso al volume protetto e collegati secondo progetto equipotenziale. Non improvvisare una terra autonoma né una protezione garantita contro fulminazione diretta. Riferimento tecnico - [IEC 62305-2:2024](https://webstore.iec.ch/en/publication/28137), valutazione del rischio da fulminazione. Distanza prudenziale dagli apparati scientifici e di controllo, da verificare empiricamente durante attività scientifica. Non interporre ostacoli nel fascio e non portare i cavi vicino all'alimentazione dei sensori. Verificare che struttura, cavi e scaricatori rispettino prescrizioni e manuali di montaggio.

**Distinta indicativa:** antenna V3-01 €214,95 consegnata (offerta rilevata); palo zincato e supporto dimensionato, 2 SPD, 2 brevi adattatori/jumper solo se necessari, pressacavi, fissaggi resistenti UV, protezione esterna e materiali di terra da quotare in base al progetto, montaggio e collaudo da quotare. La distinta materiali CSV aggiunge esempi di mercato: palo indicativo CBVICKY 4 m €29,90 (Testa Elettrica, configurazione meccanica da qualificare), DEHN DGA G SMA 929039 0–5,8 GHz €240,77 ciascuno IVA inclusa (TME, non in stock), nastro 3M Scotch 23 €27,37 (Nautica Store Italia). Subtotale riferimenti €753,76, inclusi antenna e trasporto antenna; restano da quotare protezioni effettivamente disponibili, struttura dimensionata, passacavi divisibili con tenuta e gommini, cablaggio, terra, materiali di fissaggio e manodopera. Non costituisce un preventivo. Fonti: [Testa Elettrica](https://dev.testaelettrica.it/17-pali-staffe-kit-viteria), [DEHN scheda](https://www.dehn.it/it-IT/store/f/295366/dehngate-limitatore-per-connessione-coassiale-7f1144a6), [TME](https://www.tme.eu/it/details/dehn-929039/limitatori-di-sovracorrente/dehn/dga-g-sma/), [Nautica Store](https://www.nauticastoreitalia.it/articolo/nastro-autoagglomerante-3m-scotch-23-per-cavi-elettrici/?id=4430), [icotek KVT-ER](https://www.icotek.com/it/prodotti/pressacavi/kvt-er).

## 7. Collaudo replicabile

1. Prima della trasferta salvare inventario e osservazioni di sola lettura, predisporre operatore locale, collegamento di soccorso e piano di rollback. Autorizzare espressamente la finestra di test per cambio antenna/SIM e traffico di prova. Registrare WAN effettiva, SIM, banda e contatori prima di avviare test. Evitare trasferimenti scientifici durante benchmark.
2. Baseline con antenne originali: registrare almeno 12 campioni a intervalli di 10 s e tre ripetizioni DL/UL su stesso endpoint, ping 100 pacchetti e jitter. Misurare entrambe le SIM soltanto con commutazione autorizzata. Registrare ora, meteo, banda, cella, RSRP, RSRQ, SINR, RSSI, PCI/EARFCN se disponibili. Verificare che traffico del test attraversi il percorso LTE previsto e non WAN Wired. Non confondere perdita di pacchetti da ICMP rate limit con perdita applicativa.
3. Installare il pannello su fissaggio temporaneo sicuro. Prima puntare 163° geografici e variare da 143 a 183° a passi di 5°, assestamento di circa 45–60 s per punto, registrare 12 letture a 10 s. Ripetere a 192–211° e per le altre direttrici realistiche incluse alternative Vodafone. In ogni punto registrare cella e banda; non confrontare direttamente RSRP fra celle senza contesto.
4. Sul miglior settore effettuare passi di 1° per ±5°, poi inclinazione ±2° per volta e, se possibile, diversa quota. Usare mediana e minimo SINR, RSRQ, stabilità ECI e upload ripetuto. Il miglior RSSI da solo è insufficiente.
5. Misurare prestazioni per Iliad e ho. Mobile con la stessa geometria. Se un orientamento ottimo Iliad rende inaffidabile ho, scegliere compromesso con margine su entrambe, oppure valutare antenna omnidirezionale ad alto rendimento o secondo modem/router con antenna dedicata (progetto distinto). Confermare la modalità e il percorso di failover WAN e SIM con operatore locale, soltanto dopo autorizzazione. Misurare durata indisponibilità e recupero dei servizi RMS/VPN e applicativi.
6. Monitoraggio 24–48 ore, campionando radio e reachability ogni 60–300 s. Eseguire throughput in finestre distribuite (ore di punta e notturne), con un file astronomico rappresentativo e checksum dopo il trasferimento. Annotare cambi cella, perdite, riconnessioni e interruzioni. Verificare una sessione astronomica notturna, qualità dati, controllo remoto e interferenze agli apparati.
7. Convalidare i criteri minimi e la robustezza di entrambe le SIM; conservare file misure con indirizzo, versione e orientamento. Se peggiorano connettività o controllo, attuare rollback locale concordato e ripetere baseline. Annotare separatamente dati misurati e ipotesi.

| Indicatore | Minimo progettuale | Ideale |
|---|---:|---:|
| RSRP | ≥ −95 dBm | ≥ −85 dBm |
| RSRQ | ≥ −12 dB | ≥ −10 dB |
| SINR | ≥ +10 dB | ≥ +20 dB |
| Download | ≥ 30 Mbps | ≥ 80 Mbps |
| Upload | ≥ 10 Mbps | ≥ 30 Mbps |
| Packet loss | < 1% | 0% |

Latenza e jitter: misurare mediana, 95° percentile e massimo sul medesimo endpoint; rilevare timeout e disconnessioni. Definire la soglia operativa applicativa durante il collaudo. Gli obiettivi sono criteri di progetto; nessuna previsione garantisce il loro raggiungimento. Il RUT955 Cat 4, carico rete, vincoli operatore e qualità uplink incidono sui risultati.

## 8. Allegati e stato

- Tabella BTS CSV, mappa HTML e KML, dati profili e PDF Fresnel nella cartella di studio. Indicano esplicitamente stime OpenCellID e siti verificati da LTE Italy senza associazione certa agli eNodeB.
- Registro Excel con misure originali e rilevazione amministrativa, criteri di accettazione e confronto antenne/materiali.
- Relazione e PDF riepilogativo. Le informazioni a confidenza bassa restano da verificare con coordinate/operatori ufficiali, PCI/EARFCN, verifica fisica e misure georeferenziate.

La connettività effettiva resta da collaudare. Nessun acquisto è stato effettuato. Nel successivo audit sono state eseguite soltanto le modifiche autorizzate alla SIM primaria per il test e alla commutazione automatica, poi verificate con SIM1 attiva e prioritaria. La scelta dell'antenna e il puntamento di partenza si basano sui dati raccolti, sulle ipotesi documentate e richiedono validazione in campo.
