# Collaudo PowerWalker e VEVOR a Manciano

Trascrizione del [documento originale in PDF, 5 pagine](../assets/DSG-Collaudo-PowerWalker-VEVOR.pdf){ .dsg-document-link tabindex="0" }, revisione 1.0 del 21 dicembre 2026. La procedura descrive prove da eseguire in presenza con personale qualificato. Il verbale è un modello, senza risultati registrati.

## 1. Collaudo PowerWalker e VEVOR

Obiettivo: mantenere attivi computer, montatura, rete e acquisizione nei due passaggi dell’ATS. Dimostrare anche che il PowerWalker utilizza il VEVOR durante il blackout. Stampare una copia di pagina 5 per ciascun ciclo.

### Sorgenti e utenze dello schema

- A. Rete 230 V
- B. VEVOR 6000 W • onda modificata. 2 AGM in parallelo • 12 V / 130 Ah

A + B → DEWIN G2R 2P → quadro → VFI 1000 AT • 10122180

1. EAGLE → CGX-L 12 V
2. Teltonika RUT955
3. Raspberry AllSky

Motori, Starlink e servizi generali restano sul quadro, fuori dall’UPS.

### Condizioni obbligatorie prima della prova

Di giorno, sito presidiato, meteo stabile, copertura chiusa e montatura in Park verificato. Tecnico qualificato alle manovre e operatore alla console locale. Nessuna sessione scientifica in corso. Lasciare attivi tutti gli interblocchi.

### 1 Verificare l’impianto con l’elettricista

Verificare protezioni, neutro, terra, assenza di ritorni, commutazione delle sorgenti e idoneità del VEVOR al carico elettronico. Il Bosch deve ricevere solo la rete ordinaria. Identificare il comando di prova che esclude la rete a monte dell’ATS mantenendo disponibile l’inverter. Non scollegare spine, terra o batterie per simulare il guasto.

### 2 Preparare il recupero

Concordare come tornare alla sorgente sicura e chi interrompe la prova. Tenere disponibili accesso locale, telefono e procedura di chiusura del sito. Rinviare se mancano supervisione, riserva energetica o un percorso di recupero verificato. Non intervenire su parti in tensione.

BlueWalker, ticket 670017: la combinazione con VEVOR non è stata provata dal produttore. I valori THD in uscita non stabiliscono la tolleranza in ingresso. Se il tecnico non può confermare un impiego sicuro, sospendere prima di alimentare l’UPS dal VEVOR.

## 2. Strumenti e stato iniziale

### 3 Preparare gli strumenti

Usare un portatile a batteria sulla LAN locale, orologi allineati e una ripresa continua del display UPS e degli indicatori ATS. Annotare l’ora dei due passaggi. Se disponibile, usare il registro UPS via USB e uno strumento idoneo alle forme d’onda non sinusoidali, gestito dal tecnico. I soli ping non misurano interruzioni di pochi millisecondi.

### 4 Leggere il PowerWalker

Verificare batterie cariche, assenza di allarmi, uscita 230 V / 50 Hz e Line Mode. Escludere ECO e bypass operativo. Nella guida, voce 003, ECO disabilitata corrisponde a 0%. Non cambiare impostazioni sotto carico durante il test. Scorrere le pagine LCD con pressioni brevi secondo il manuale.

<div data-static-scroll role="group" tabindex="0" aria-label="Letture del PowerWalker. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Letture del PowerWalker</caption>
<thead>
<tr><th scope="col">Indicazione</th><th scope="col">Interpretazione durante la prova</th></tr>
</thead><tbody>
<tr><th scope="row">Line Mode</th><td>Ingresso accettato. Verificare anche la sorgente sull’ATS.</td></tr>
<tr><th scope="row">Battery</th><td>Energia dalle batterie interne. Annotare inizio e fine.</td></tr>
<tr><th scope="row">ECO / Bypass / Fault</th><td>Sospendere. La prova in doppia conversione non è valida.</td></tr>
<tr><th scope="row">V e Hz IN / OUT</th><td>Annotare ingresso e uscita prima, durante e dopo.</td></tr>
<tr><th scope="row">Carico e batteria</th><td>Registrare %, kW, kVA, V batteria, carica % e minuti residui.</td></tr>
</tbody></table></div>

### 5 Fissare i limiti prima di iniziare

Registrare temperatura, carico e stato delle AGM. Verificare i limiti della versione installata, inclusa la riduzione di potenza con la temperatura. Non superare 900 W o 1.000 VA. I 280 W stimati sono un riferimento, non la misura del carico effettivo.

Soglie operative proposte: se dopo 30 s di sorgente stabile manca Line Mode, tornare alla rete senza attendere la scarica. Fermarsi prima in presenza di allarme, autonomia insufficiente per il recupero, oscillazioni, calore od odore anomalo.

[PowerWalker / Guida LCD e modalità operative (PDF in inglese, pagina 7)](https://files.plytix.com/api/v1.1/file/public_files/pim/assets/18/55/4e/5e/5e4e551814d5697e060409a6/texts/cf/1b/21/60/60211bcf8b7735310dcf8599/PowerWalker_VFI_AT_(1-3KVA)_Quick-Guide_EN.pdf#page=7){ .dsg-document-link tabindex="0" }

La scheda del produttore rimanda alla guida qui collegata. Il PDF di collaudo conserva il riferimento originale, non raggiungibile nella verifica del 22 dicembre 2026.

<!-- URI originale del PDF: https://ua.powerwalker.com/manuals/VFI%201000-3000%20AT/PowerWalker%20VFI%20AT%20-%20Quick%20Guide%20EN.pdf -->

[PowerWalker / Specifiche del modello 10122180](https://powerwalker.com/de/produkt/10122180/){ .dsg-document-link tabindex="0" }

## 3. Sequenza delle commutazioni

I tempi seguenti sono criteri di prova proposti per Manciano. Eseguire ogni ciclo solo se il precedente è superato. Prima di ripetere attendere la ricarica e la stabilizzazione di entrambe le sorgenti. Non effettuare commutazioni rapide.

### A Prima prova con carico sostitutivo

Senza collegare le utenze critiche all’UPS, il tecnico predispone un carico di prova idoneo e rappresentativo, per esempio 100–150 W. Mantenere in sicurezza tutti i servizi che risentono della manovra generale. Eseguire i passi 1–4 sotto indicati. Un carico sostitutivo da solo non qualifica gli alimentatori reali.

### B e C Due cicli con le utenze reali

A impianto in sicurezza collegare i tre alimentatori come a pagina 1. In B mantenere CGX-L in Park, EAGLE e AllSky attivi. In C riprodurre il carico elettronico di sessione con acquisizioni di prova e periferiche consentite. Non avviare movimenti automatici. In entrambi i cicli applicare anche i controlli di pagina 4.

### 1 Rete • 5 minuti

Confermare ATS su A e UPS in Line Mode. Registrare valori iniziali e contatori. Avviare il monitoraggio prima della manovra.

### 2 Blackout • T0

Il tecnico esclude la sola sorgente ordinaria. Verificare il passaggio reale su B. Annotare eventuale Battery e il tempo fino a Line Mode. Applicare gli arresti di pagina 2.

### 3 VEVOR • 5 minuti stabili

Controllare a 30 s, 1 e 5 minuti che Line Mode persista senza scarica o cicli Battery. Cercare indicazione di carica se la batteria è scesa. Registrare i valori sul verbale.

### 4 Ripristino • T1 e successivi 5 minuti

Il tecnico ripristina la rete. Confermare ATS su A e Line Mode stabile. Ripetere le letture a 30 s, 1 e 5 minuti, compreso il rientro del Bosch. Controllare i registri e fermare la ripresa.

## 4. Continuità dei quattro dispositivi

Ripetere ogni verifica prima di T0, su VEVOR e dopo T1. Conservare log locali, schermate e orari. Una riconnessione automatica può nascondere la perdita di una sessione.

### EAGLE3 / Windows e N.I.N.A.

In PowerShell leggere (Get-CimInstance Win32_OperatingSystem).LastBootUpTime e Get-Process -Name NINA | Select-Object Id,StartTime. Confrontare i valori. Esaminare i log N.I.N.A. e Windows per disconnessioni USB, riavvii o errori delle periferiche. Verificare dati aggiornati da CloudWatcher e disponibilità del Safety Monitor.

### CGX-L / alimentazione da EAGLE

Controllare uscita 12 V attiva, CPWI connesso, driver ASCOM raggiungibile, Park e posizione coerenti. Nessuna richiesta di riallineamento o riconnessione. Il Park statico non dimostra la capacità di movimento. Provare il Park dinamico separatamente, solo con ingombri sicuri, presidio e procedura autorizzata del sito.

### Teltonika RUT955 / LAN e accesso remoto

Leggere uptime nella WebUI e verificare che cresca in modo coerente. Dal portatile usare ping -t verso l’IP LAN di ciascun dispositivo che risponde già in condizioni normali. Registrare perdite e durata. Controllare VPN da rete esterna. Distinguere un’interruzione WAN da un riavvio del router.

### Raspberry Pi / AllSky

Confrontare cat /proc/sys/kernel/random/boot_id e uptime -s. Verificare processo di acquisizione e orari dei file locali. Abilitare in anticipo una sessione di prova diurna consentita. Misurare la cadenza normale su almeno tre immagini e verificare che non manchino fotogrammi attesi nei passaggi.

### Esito negativo o incerto

Se si perde la posizione della montatura non comandare la chiusura. Seguire la procedura locale di sicurezza. Se manca un riscontro o un vuoto nei log resta inspiegato, segnare NV e ripetere dopo la diagnosi. Non autorizzare il servizio remoto.

## 5. Verbale per singolo ciclo

[Scarica il verbale in testo semplice da compilare in locale](../assets/DSG-Verbale-PowerWalker-VEVOR.txt){ .dsg-document-link tabindex="0" download="DSG-Verbale-PowerWalker-VEVOR.txt" }. Conservare una copia per ciascun ciclo. Le celle vuote nelle tabelle indicano dati da registrare.

**Ciclo**

- A sostitutivo
- B reale in Park
- C carico di sessione

Data, tecnico, operatore, S/N UPS, temperatura (°C) e carico iniziale (W).

<div data-static-scroll role="group" tabindex="0" aria-label="Misure UPS e sorgente effettiva. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Misure UPS e sorgente effettiva</caption>
<thead>
<tr><th scope="col">Fase</th><th scope="col">Ora</th><th scope="col">ATS / UPS</th><th scope="col">V in / out</th><th scope="col">Hz in / out</th><th scope="col">% batt. / min</th></tr>
</thead><tbody>
<tr><th scope="row">Rete A</th><td></td><td></td><td></td><td></td><td></td></tr>
<tr><th scope="row">T0 → B</th><td></td><td></td><td></td><td></td><td></td></tr>
<tr><th scope="row">B + 30 s</th><td></td><td></td><td></td><td></td><td></td></tr>
<tr><th scope="row">B + 1 min</th><td></td><td></td><td></td><td></td><td></td></tr>
<tr><th scope="row">B + 5 min</th><td></td><td></td><td></td><td></td><td></td></tr>
<tr><th scope="row">T1 → A</th><td></td><td></td><td></td><td></td><td></td></tr>
<tr><th scope="row">A + 30 s</th><td></td><td></td><td></td><td></td><td></td></tr>
<tr><th scope="row">A + 1 min</th><td></td><td></td><td></td><td></td><td></td></tr>
<tr><th scope="row">A + 5 min</th><td></td><td></td><td></td><td></td><td></td></tr>
</tbody></table></div>

Campi aggiuntivi da registrare

- Tempo per tornare in Line Mode T0 e T1 in secondi
- Picchi in W e VA
- Ricarica su B
- Allarmi / passaggi Battery

<div data-static-scroll role="group" tabindex="0" aria-label="Esiti • OK / KO / NV / N.A.. Scorri con le frecce sinistra e destra" style="overflow-x:auto">
<table data-dsg-document>
<caption>Esiti • OK / KO / NV / N.A.</caption>
<thead>
<tr><th scope="col">Dispositivo</th><th scope="col">Blackout</th><th scope="col">Rientro</th><th scope="col">Note / log</th></tr>
</thead><tbody>
<tr><th scope="row">EAGLE e N.I.N.A.</th><td></td><td></td><td></td></tr>
<tr><th scope="row">CGX-L e CPWI / ASCOM</th><td></td><td></td><td></td></tr>
<tr><th scope="row">RUT955, LAN e VPN</th><td></td><td></td><td></td></tr>
<tr><th scope="row">AllSky e immagini</th><td></td><td></td><td></td></tr>
<tr><th scope="row">ATS e UPS</th><td></td><td></td><td></td></tr>
</tbody></table></div>

OK solo con sorgenti accertate, Line Mode stabile e continuità documentata. NV = non verificato. N.A. solo per controlli non applicabili al ciclo A. Se la batteria resta al 100%, indicare ricarica NV e pianificare una verifica dedicata. Non forzare la scarica.

Campi conclusivi

- Esito
- Anomalie / azioni
- Evidenze archiviate in
- Firma
