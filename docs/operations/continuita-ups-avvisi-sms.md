# Continuità UPS e avvisi SMS a Manciano

Trascrizione del [documento originale in PDF, 6 pagine](../assets/DSG-Notifiche-SMS.pdf){ .dsg-document-link tabindex="0" }, revisione 3.2 del 27 dicembre 2026. Gli schemi sono descritti in testo. Il verbale è un modello da compilare. Entrambi gli SMS manuali sono stati ricevuti. Le due regole automatiche restano disabilitate.

## 1. Continuità UPS e avvisi SMS

Un relè a monte del commutatore automatico (ATS) segnala al Teltonika RUT955 la perdita e il ritorno della rete ordinaria. Il router invia due SMS distinti tramite la SIM, anche senza Starlink, se resta acceso e registrato sulla rete mobile.

<div data-static-scroll role="group" tabindex="0" aria-label="Distinta materiali. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Relè K1 acquistato / materiali SMS</caption>
<thead>
<tr><th scope="col">Componente</th><th scope="col">Quantità</th><th scope="col">Fornitore o base</th><th scope="col">Importo</th></tr>
</thead><tbody>
<tr><th scope="row">Phoenix Contact 2966294 • K1</th><td>1</td><td><a href="https://it.rs-online.com/web/p/rele-elettromeccanici-di-interfaccia/3588294" class="dsg-document-link" tabindex="0">RS Italia</a></td><td>27,41 €</td></tr>
<tr><th scope="row">Cavo schermato 2 × 0,50 mm²</th><td>5 m</td><td><a href="https://www.h2volt.it/cavfr2oh2r16-2x0-5-cavo-schermato-antifiamma-2x05mmq-fr2oh2r16-prezzo-e-taglio-al-metro.html" class="dsg-document-link" tabindex="0">H2Volt • 0,83 €/m</a></td><td>4,15 €</td></tr>
<tr><th scope="row">Puntalini singoli 0,50 mm²</th><td>100 pz</td><td><a href="https://adajusa.it/it/semplici-puntali-isolati/1713-confezione-da-100-puntali-preisolate-da-05-mm-8435532817130.html" class="dsg-document-link" tabindex="0">ADAJUSA</a></td><td>0,99 €</td></tr>
<tr><th scope="row">Morsetti ed etichette</th><td>1 kit</td><td>Stima</td><td>4,00 €</td></tr>
<tr><th scope="row">Protezioni e accessori quadro</th><td>1 kit</td><td>Stima</td><td>15,00 €</td></tr>
<tr><th scope="row">RUT955, SIM e alimentatori</th><td>In sito</td><td>Riutilizzo</td><td>0,00 €</td></tr>
<tr><th scope="row">Connettori RUT955 • opzionali</th><td>1 set</td><td><a href="https://shop.marcomweb.it/it/accessori-analizzatori/set-connettori" class="dsg-document-link" tabindex="0">MARCOM</a></td><td>7,93 €</td></tr>
</tbody></table>
</div>

**Senza connettori 51,55 € Con il set opzionale 59,48 €**

Phoenix Contact PLC-RSC-230UC/21AU, codice RS 358-8294. MARCOM: 6,50 € + IVA 22%. Ordinare solo se manca il connettore I/O 2 × 5. Verificare la versione con il fornitore. I 5 m sono indicativi. Far confermare lunghezza, sezione, compatibilità dei puntalini e protezioni all’installatore. Morsetti, etichette e protezioni sono da scegliere sul posto. Esclusi posa, spedizioni e traffico SMS. Per l’UPS vedere pagina 2.

### Verifica RMS prima dei lavori

Observatory Manciano • RUT955 • RUT9XX_R_00.06.09.5. La WebUI mostrava DIN1 Open e nessuna regola di ingresso. Prima del cablaggio controllare fisicamente che i pin 1 e 6 siano disponibili. Nessuna regola è stata creata durante la verifica. Le due regole sono state salvate in seguito.

### Condizione necessaria per ricevere gli avvisi

Il router oggi si riavvia al passaggio sull’inverter. Proteggerne l’alimentazione e verificarne la continuità in entrambe le commutazioni. Se il router si riavvia, può perdere l’evento di apertura del contatto.

## 2. UPS per i servizi critici

### BlueWalker PowerWalker VFI 1000 AT

Codice 10122180 / Online a doppia conversione / 1.000 VA • 900 W

UPS acquistato. Installazione e collaudo da registrare.

<div data-static-scroll role="group" tabindex="0" aria-label="Distinta integrativa e budget complessivo. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Prezzi di riferimento per lo stesso UPS</caption>
<thead>
<tr><th scope="col">Fornitore</th><th scope="col">Solo UPS</th><th scope="col">Con kit base</th><th scope="col">Con opzionale</th></tr>
</thead><tbody>
<tr><th scope="row"><a href="https://www.octo24.com/it/PowerWalker-10122180-PowerWalker-VFI-1000-AT-USV%3A%3A895161.html" class="dsg-document-link" tabindex="0">Octo24 • 10122180</a></th><td>222,45 €</td><td>274,00 €</td><td>281,93 €</td></tr>
<tr><th scope="row"><a href="https://www.ollo.it/bluewalker-powerwalker-vfi-1000-at-doppia-conversione-online-1-kva-900-w-3-presa-e-ac/p_840128" class="dsg-document-link" tabindex="0">Ollo Store • 10122180</a></th><td>237,90 €</td><td>289,45 €</td><td>297,38 €</td></tr>
</tbody></table>
</div>

Prezzi rilevati il 22/12/2026, esclusa consegna. Per il consuntivo usare la fattura. I totali includono un solo UPS più i materiali di pagina 1, con o senza connettori. UPS e relè K1 già acquistati. Accessori residui stimati da 24,14 € a 32,07 €.

Riutilizzare i tre alimentatori originali, verificandone spine, ingombri e condizioni. I collegamenti sottolineati aprono le rispettive schede di acquisto.

### Verifiche prima della messa in servizio

Ingresso IEC C14 e tre uscite Schuko tipo F. Selezionare Online con ECO disattivata. Il costruttore indica 0 ms da linea a batteria in Online e 10 ms da ECO a batteria. Verificare ventilazione, assenza di condensa e temperatura tra 0 e 40 °C.

Carico di progetto stimato 280 W, compresa la CGX-L alimentata da EAGLE. Misurare W e VA anche durante il Park e con le periferiche attive. Annotare seriale, data di posa e risultati sulla scheda a pagina 6.

### Compatibilità VEVOR da verificare prima del servizio remoto

BlueWalker, pratica #670017 del 21/12/2026, non ha provato il VEVOR a onda modificata. I dati THD forniti riguardano l’uscita. Se l’UPS rifiuta la sorgente, le sue batterie interne si scaricano anche con le AGM ancora cariche.

[PowerWalker / Dati tecnici ufficiali del modello 10122180](https://powerwalker.com/de/produkt/10122180/){ .dsg-document-link tabindex="0" }

## 3. Distribuzione delle alimentazioni

Schema funzionale proposto per Manciano. Le linee indicano il flusso di energia. Il segnale del relè K1 è separato e descritto a pagina 4.

### Rete ordinaria 230 V AC / protezioni a monte

Prelievi prima del DEWIN. Verificare sul quadro che il Bosch sia alimentato solo dalla rete.

Nel disegno la rete ordinaria alimenta direttamente la sorgente A del commutatore. Prima del commutatore sono indicati due prelievi.

- K1 • Phoenix Contact. Bobina 230 V → vedi p. 4
- Bosch C40-Li • 5 A. Caricabatterie di rete. Il ramo prosegue verso le batterie e poi verso l’inverter, sorgente B.

2 AGM Green Cell in parallelo 12 V • 130 Ah complessivi

VEVOR 6000 W • acceso 12 V DC → 230 V AC

### A / Rete ATS DEWIN G2R • 2P • 63 A B / Inverter

Uscita comune verso il quadro di distribuzione della cupola

### Servizi diretti dal quadro

Motori, Starlink e altri servizi

Restano sul ramo esistente anche Tecnosky, sensori e CloudWatcher.

### PowerWalker VFI 1000 AT / ingresso C14

Ramo dedicato a valle ATS • modalità Online

- 1 Alimentatore EAGLE. EAGLE → CGX-L a 12 V
- 2 Alimentatore router. Teltonika RUT955
- 3 Alimentatore AllSky. Raspberry Pi 4

### Tre prese protette • mantenere i motori fuori dall’UPS

Le due AGM continuano ad alimentare il VEVOR. Non collegarle direttamente al PowerWalker. Far verificare protezioni, neutro, terra e separazione delle sorgenti da un elettricista qualificato. Il disegno non è uno schema esecutivo.

## 4. Collegamento del relè K1

### 230 V • Intervento riservato a personale qualificato

Prima di lavorare, isolare tutte le sorgenti, compresi inverter e UPS, e verificare l’assenza di tensione. Tenere separati potenza e segnale. Lo schema funzionale va validato sul quadro reale.

### Prelievo sulla rete ordinaria prima dell’ATS

Lo schema distingue la bobina dal contatto del relè K1 / 2966294.

<div data-static-scroll role="group" tabindex="0" aria-label="Rete protetta e bobina, arancio / 230 V AC. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Rete protetta e bobina, arancio / 230 V AC</caption>
<thead>
<tr><th scope="col">Rete protetta</th><th scope="col">Bobina K1</th></tr>
</thead><tbody>
<tr><th scope="row">L</th><td>A1</td></tr>
<tr><th scope="row">N</th><td>A2</td></tr>
</tbody></table>
</div>

<div data-static-scroll role="group" tabindex="0" aria-label="Segnale, verde / solo contatto pulito. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Segnale, verde / solo contatto pulito</caption>
<thead>
<tr><th scope="col">K1 / 2966294</th><th scope="col">RUT955 • I/O</th></tr>
</thead><tbody>
<tr><th scope="row">11 COM</th><td>6 GND1</td></tr>
<tr><th scope="row">14 NO</th><td>1 DIN1</td></tr>
<tr><th scope="row">12 NC</th><td>Libero</td></tr>
</tbody></table>
</div>

Il disegno identifica i morsetti per sigla, senza riprodurne la posizione fisica. Collegare solo il contatto isolato 11–14 al router. Non portare fase, neutro, 12 V o altre tensioni esterne su DIN1 o GND1. Verificare la numerazione sul connettore reale.

<div data-static-scroll role="group" tabindex="0" aria-label="Stati del relè e ingresso digitale. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Stati del relè e ingresso digitale</caption>
<thead>
<tr><th scope="col">Rete ordinaria</th><th scope="col">Bobina K1</th><th scope="col">11–14</th><th scope="col">DIN1</th></tr>
</thead><tbody>
<tr><th scope="row">Presente</th><td>Eccitata</td><td>Chiuso</td><td>Shorted</td></tr>
<tr><th scope="row">Assente</th><td>Diseccitata</td><td>Aperto</td><td>Open</td></tr>
</tbody></table>
</div>

Usare il contatto dorato solo per segnale. Far verificare la corrente di lettura DIN1 rispetto al carico minimo del relè. Phoenix indica 1 mA a 24 V e 100 mV a 10 mA. Questi dati non garantiscono da soli la commutazione al punto di lavoro di DIN1.

[Phoenix Contact / Scheda e schema dei morsetti 2966294](https://www.phoenixcontact.com/en-us/products/relay-module-plc-rsc-230uc21au-2966294?type=pdf){ .dsg-document-link tabindex="0" }

## 5. Configurazione del RUT955

### 1 SIM 1 e prove manuali via RMS

RUT955 di Observatory Manciano. In Network > Mobile > SMS Limit la soglia della SIM 1 passa da 10 a 50 SMS mensili, con rinnovo il primo del mese. In SMS Management > Send SMS entrambi i test manuali sono riusciti. Il destinatario ha confermato la ricezione di blackout e ripristino.

Aprire Services > Input/Output > Status. Con K1 alimentato verificare Digital input = Shorted. Se resta Open, fermarsi e far controllare il circuito. Annotare la configurazione iniziale e salvare una copia di sicurezza prima delle modifiche.

### 2 Regole DIN1 salvate e disabilitate

In Services > Input/Output > Input, verificare le due righe in Input Rules senza duplicarle. Entrambe le regole restano disabilitate in attesa del collaudo automatico.

<div data-static-scroll role="group" tabindex="0" aria-label="Regole SMS. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Regole SMS</caption>
<thead>
<tr><th scope="col">Campo</th><th scope="col">A / Blackout</th><th scope="col">B / Ripristino</th></tr>
</thead><tbody>
<tr><th scope="row">Enable</th><td>No</td><td>No</td></tr>
<tr><th scope="row">Input type</th><td>Digital</td><td>Digital</td></tr>
<tr><th scope="row">Trigger</th><td>Input open</td><td>Input shorted</td></tr>
<tr><th scope="row">Action</th><td>Send SMS</td><td>Send SMS</td></tr>
<tr><th scope="row">Destinatario</th><td>+39 e numero scelto</td><td>Stesso numero</td></tr>
</tbody></table>
</div>

**A / TESTO SMS**

DIGITAL STARGATE - MANCIANO ALLARME BLACKOUT RETE 230V. Verificare alimentazione di emergenza, EAGLE e stato chiusura cupola.

**B / TESTO SMS**

DIGITAL STARGATE - MANCIANO RIPRISTINO RETE 230V. Verificare stato UPS, batterie e automazione cupola.

### 3 Collaudo automatico da eseguire

I test manuali hanno verificato solo la consegna degli SMS. Dopo la verifica di K1 e DIN1, abilitare le regole per la prova presidiata. Registrare gli esiti automatici nel verbale a pagina 6.

[Teltonika / RUT955 Input/Output • manuale del firmware legacy](https://wiki.teltonika-networks.com/view/RUT955_Input/Output_%28legacy_WebUI%29){ .dsg-document-link tabindex="0" }

## 6. Verbale di collaudo SMS

Eseguire le prove di giorno, in presenza, con copertura chiusa e strumentazione in sicurezza. Le manovre di rete spettano al tecnico. Registrare orari, ritardi e anomalie. Interrompere se il router si riavvia o la sorgente di emergenza è instabile.

[Scarica il verbale SMS in testo semplice da compilare in locale](../assets/DSG-Verbale-SMS.txt){ .dsg-document-link tabindex="0" download="DSG-Verbale-SMS.txt" }.

Dati da registrare per la sessione di prova. Data, tecnico e SIM.

Per ciascuna prova annotare esito e ora.

### 01 Rete presente

K1 eccitato, DIN1 Shorted. Annotare uptime e ora del router.

### 02 Contatto aperto e richiuso dal tecnico

Verificare Open con SMS A e poi Shorted con SMS B.

### 03 Blackout controllato con ATS e VEVOR

DIN1 resta Open. Ricevere A senza riavvio del RUT955.

### 04 Permanenza su inverter

Verificare che l’UPS accetti il VEVOR e ricarichi la batteria.

### 05 Ritorno alla rete

Ricevere B una sola volta. DIN1 Shorted, EAGLE e CPWI connessi.

### 06 Prova senza Starlink, con presidio locale

Ripetere A e B tramite SIM. Ripristinare la connettività.

### 07 Avvio con contatto già aperto, in prova separata

Annotare se parte A al riavvio. Non presumere il reinvio.

Accettare il servizio solo dopo ricezione corretta di A e B in entrambe le prove, senza perdita di continuità. Un filo interrotto può simulare un blackout. Il relè non conferma la posizione ATS, lo stato della cupola o la disponibilità del VEVOR.

Verificare anche la continuità di EAGLE, N.I.N.A., CPWI e AllSky nei due passaggi e il Park in condizioni sicure. Gli SMS possono tardare. Mantenere attivi UNSAFE e interblocchi.

**Campi conclusivi da compilare**

- S/N UPS, posa, W e VA, esito Park
- Esito finale
- Firma
