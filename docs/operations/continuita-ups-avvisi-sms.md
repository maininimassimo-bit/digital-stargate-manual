# Continuità UPS e avvisi SMS a Manciano

Trascrizione del [documento originale in PDF, 6 pagine](../assets/DSG-Notifiche-SMS.pdf){ .dsg-document-link tabindex="0" }, revisione 2.0 del 21 dicembre 2026. Gli schemi sono descritti in testo. Il verbale è un modello da compilare. Il progetto e le prove restano da validare sul posto.

## 1. Continuità UPS e avvisi SMS

Un relè a monte del commutatore automatico (ATS) segnala al Teltonika RUT955 la perdita e il ritorno della rete ordinaria. Il router invia due SMS distinti tramite la SIM, anche senza Starlink, se resta acceso e registrato sulla rete mobile.

<div data-static-scroll role="group" tabindex="0" aria-label="Distinta materiali. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Distinta materiali</caption>
<thead>
<tr><th scope="col">Componente</th><th scope="col">Quantità</th><th scope="col">Base prezzo</th><th scope="col">Importo</th></tr>
</thead><tbody>
<tr><th scope="row">Phoenix Contact 2966294 • K1</th><td>1</td><td>RS, IVA incl.</td><td>27,41 €</td></tr>
<tr><th scope="row">Cavo di segnale a due conduttori</th><td>1 tratta</td><td>Stima</td><td>5,00 €</td></tr>
<tr><th scope="row">Puntalini, morsetti ed etichette</th><td>1 kit</td><td>Stima</td><td>5,00 €</td></tr>
<tr><th scope="row">Protezioni e accessori del quadro</th><td>1 kit</td><td>Stima</td><td>15,00 €</td></tr>
<tr><th scope="row">RUT955 con SIM attiva</th><td>Esistente</td><td>Riutilizzo</td><td>0,00 €</td></tr>
</tbody></table>
</div>

Totale indicativo dei materiali 52,41 €

Esclusi spedizione, manodopera, UPS, traffico SMS ed eventuale morsettiera I/O a 10 poli mancante. L’installatore definisce protezioni, sezione e lunghezza dei cavi.

[Acquisto / RS Italia • 358-8294 / PLC-RSC-230UC/21AU](https://it.rs-online.com/web/p/rele-elettromeccanici-di-interfaccia/3588294){ .dsg-document-link tabindex="0" }

### Verifica RMS prima dei lavori

Observatory Manciano • RUT955 • RUT9XX_R_00.06.09.5. La WebUI mostrava DIN1 Open e nessuna regola di ingresso. Prima del cablaggio controllare fisicamente che i pin 1 e 6 siano disponibili. Nessuna regola è stata creata durante la verifica.

### Condizione necessaria per ricevere gli avvisi

Il router oggi si riavvia al passaggio sull’inverter. Proteggerne l’alimentazione e verificarne la continuità in entrambe le commutazioni. Se il router si riavvia, può perdere l’evento di apertura del contatto.

## 2. UPS per i servizi critici

### BlueWalker PowerWalker VFI 1000 AT

Codice 10122180 / Online a doppia conversione / 1.000 VA • 900 W

Acquisto comunicato dal proprietario. Installazione e collaudo da registrare.

<div data-static-scroll role="group" tabindex="0" aria-label="Distinta integrativa e budget complessivo. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Distinta integrativa e budget complessivo</caption>
<thead>
<tr><th scope="col">Voce</th><th scope="col">Quantità</th><th scope="col">Base</th><th scope="col">Importo</th></tr>
</thead><tbody>
<tr><th scope="row">PowerWalker VFI 1000 AT</th><td>1</td><td>Riferimento</td><td>237,20 €</td></tr>
<tr><th scope="row">Relè e materiali SMS (pagina 1)</th><td>1 kit</td><td>Stima</td><td>52,41 €</td></tr>
</tbody></table>
</div>

Totale indicativo dei materiali 289,61 €

Il prezzo UPS è quello rilevato in precedenza su Ollo. Sostituirlo nel consuntivo con il valore in fattura. Esclusi spedizione, posa e adeguamenti del quadro. Riutilizzare i tre alimentatori originali, verificandone spine, ingombri e condizioni.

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

### 1 Verificare la SIM e lo stato del contatto

Accedere tramite RMS alla WebUI di Observatory Manciano. Verificare la SIM attiva, la registrazione cellulare e la disponibilità degli SMS in uscita. Concordare il numero destinatario e inviare un SMS manuale di prova prima di creare le regole.

Aprire Services > Input/Output > Status. Con K1 alimentato verificare Digital input = Shorted. Se resta Open, fermarsi e far controllare il circuito. Annotare la configurazione iniziale e salvare una copia di sicurezza prima delle modifiche.

### 2 Creare due regole distinte

Aprire Services > Input/Output > Input. In Input Configuration impostare ciascuna colonna della tabella come regola separata. Dopo ogni selezione premere Add e aprire Edit sulla nuova riga in Input Rules.

<div data-static-scroll role="group" tabindex="0" aria-label="Regole SMS. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Regole SMS</caption>
<thead>
<tr><th scope="col">Campo</th><th scope="col">A / Blackout</th><th scope="col">B / Ripristino</th></tr>
</thead><tbody>
<tr><th scope="row">Enable</th><td>Yes</td><td>Yes</td></tr>
<tr><th scope="row">Input type</th><td>Digital</td><td>Digital</td></tr>
<tr><th scope="row">Trigger</th><td>Input open</td><td>Input shorted</td></tr>
<tr><th scope="row">Action</th><td>Send SMS</td><td>Send SMS</td></tr>
<tr><th scope="row">Destinatario</th><td>+39 e numero scelto</td><td>Stesso numero</td></tr>
</tbody></table>
</div>

**A / TESTO SMS**

DSG MANCIANO - Rete assente o circuito di segnalazione aperto. Verificare alimentazione di emergenza e stato cupola.

**B / TESTO SMS**

DSG MANCIANO - Segnale rete ripristinato. Verificare UPS e stato cupola.

### 3 Salvare e ricontrollare

Salvare le due regole con Save e applicare se richiesto. Riaprire Input Rules e controllare abilitazione, trigger e numero. Evitare Both per mantenere distinti i due testi.

[Teltonika / RUT955 Input/Output • manuale del firmware legacy](https://wiki.teltonika-networks.com/view/RUT955_Input/Output_%28legacy_WebUI%29){ .dsg-document-link tabindex="0" }

## 6. Verbale di collaudo SMS

Eseguire le prove di giorno, in presenza, con copertura chiusa e strumentazione in sicurezza. Le manovre di rete spettano al tecnico. Registrare orari, ritardi e anomalie. Interrompere se il router si riavvia o la sorgente di emergenza è instabile.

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
