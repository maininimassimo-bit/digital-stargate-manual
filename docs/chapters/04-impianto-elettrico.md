# Capitolo 4 – Impianto elettrico e distribuzione delle alimentazioni

**Codice documento:** DSG-TM-001-04  
**Revisione:** 0.2 Draft  
**Classificazione:** Engineering Documentation

## 4.1 Scopo

Il capitolo descrive i criteri di distribuzione dell’energia elettrica, le utenze dell’osservatorio, le verifiche operative e le misure di manutenzione necessarie a ridurre il rischio di guasti, surriscaldamenti e interruzioni non controllate.

Le attività sull’impianto a 230 V devono essere eseguite esclusivamente da personale qualificato e nel rispetto delle norme applicabili.

!!! danger "Rischio elettrico"
    Il manuale non autorizza interventi su circuiti in tensione. Prima di aprire quadri o modificare cablaggi è necessario isolare l’alimentazione, verificarne l’assenza e applicare le procedure di sicurezza previste.

## 4.2 Architettura generale

Acquistato il **BlueWalker PowerWalker VFI 1000 AT** (10122180, 1.000 VA / 900 W). Acquistato anche il relè K1 Phoenix Contact 2966294. Installazione e collaudo di entrambi da registrare. La distribuzione prevista mantiene il VEVOR 6000 W per il quadro generale, inclusa la motorizzazione. Il carico stimato sul ramo UPS è di 280 W con margine.

[Distinta materiali, schema di progetto e verbale di collaudo SMS (PDF, rev. 3.1)](../assets/DSG-Notifiche-SMS.pdf){ tabindex="0" } · [Continuità UPS e avvisi SMS in HTML](../operations/continuita-ups-avvisi-sms.md){ tabindex="0" } · [Cablaggio del ramo UPS](35-schemi-elettrici-cablaggi.md#356-architettura-elettrica-di-alto-livello)

In modalità Online con ECO disabilitata il [produttore](https://powerwalker.com/de/produkt/10122180/) dichiara 0 ms da linea a batteria. BlueWalker (pratica 670017, 21 dicembre 2026) non ha provato l’ingresso da VEVOR a onda modificata. Verificare che dopo la commutazione l’UPS accetti la sorgente e riprenda la carica. Se resta a batteria, il ramo protetto può spegnersi anche con le AGM cariche.

## 4.3 Principi progettuali

### Selettività

Un guasto su un’utenza non dovrebbe disalimentare indiscriminatamente l’intero osservatorio. Le linee critiche devono essere identificabili e, ove possibile, isolate singolarmente.

### Separazione

Cavi di alimentazione e segnali dati devono seguire percorsi ordinati, evitando accoppiamenti e trazioni sui connettori.

### Identificazione

Ogni cavo, alimentatore, presa e uscita deve riportare un identificativo coerente con l’inventario.

### Margine elettrico

Gli alimentatori non devono essere utilizzati costantemente al limite nominale. L’assorbimento di picco dei dispositivi, in particolare montatura, raffreddamento delle camere e motori, deve essere considerato nel dimensionamento.

### Protezione ambientale

Connessioni e alimentatori devono essere protetti da umidità, condensa, polvere e contatto accidentale.

## 4.4 Inventario delle utenze

| ID | Utenza | Tensione nominale | Alimentatore/linea | Stato documentazione |
|---|---|---:|---|---|
| PWR-01 | PrimaLuceLab EAGLE3 | 12 V DC | da censire | Da validare |
| PWR-02 | Celestron CGX-L | 12 V DC | da censire | Da validare |
| PWR-03 | QHY695A | 12 V DC | EAGLE/alimentatore | Da validare |
| PWR-04 | ToupTek 294MC Pro | 12 V DC | EAGLE/alimentatore | Da validare |
| PWR-05 | Pegasus FocusCube | secondo configurazione | USB/12 V | Da validare |
| PWR-06 | ESATTO 2” | 12 V DC | EAGLE/alimentatore | Da validare |
| PWR-07 | Wanderer Cover V4 | 12 V DC | da censire | Da validare |
| PWR-08 | Starlink | alimentatore dedicato | 230 V AC | Parziale |
| PWR-09 | Teltonika RUT955 | DC dedicata | alimentatore dedicato | Parziale |
| PWR-10 | AllSky | 5/12 V secondo componenti | da censire | Da validare |
| PWR-11 | Motore copertura | da censire | linea dedicata | Da validare |
| PWR-12 | Illuminazione tecnica | 230 V AC | linea dedicata | Da validare |

## 4.5 Mappatura delle alimentazioni EAGLE3

Per ogni uscita dell’EAGLE3 devono essere documentati:

- numero della porta;
- tensione configurata;
- corrente massima ammessa;
- dispositivo collegato;
- assorbimento nominale e di picco;
- comportamento all’avvio;
- stato predefinito dopo un riavvio.

Tabella di censimento:

| Porta EAGLE | Tensione | Dispositivo | Corrente nominale | Corrente di picco | Auto-on | Note |
|---|---:|---|---:|---:|---|---|
| P1 | DA VALIDARE | DA VALIDARE |  |  |  |  |
| P2 | DA VALIDARE | DA VALIDARE |  |  |  |  |
| P3 | DA VALIDARE | DA VALIDARE |  |  |  |  |
| P4 | DA VALIDARE | DA VALIDARE |  |  |  |  |

## 4.6 Sequenza raccomandata di accensione

Una sequenza controllata riduce i picchi di corrente e i problemi di enumerazione USB.

1. apparati di rete e VPN;
2. EAGLE3 e sistema operativo;
3. montatura;
4. camere e sistemi di raffreddamento;
5. fuocheggiatori e ruota filtri;
6. accessori e flat panel;
7. motorizzazione della copertura solo quando necessaria.

La sequenza reale deve essere verificata con la configurazione dell’EAGLE3 e con il comportamento dei singoli dispositivi.

## 4.7 Sequenza raccomandata di spegnimento

1. terminare le esposizioni;
2. arrestare la guida;
3. parcheggiare la montatura;
4. chiudere la copertura;
5. portare gradualmente le camere verso la temperatura ambiente;
6. disconnettere i dispositivi dai software;
7. spegnere le utenze astronomiche;
8. lasciare operativi rete e sistemi necessari alla supervisione secondo la politica definita;
9. arrestare Windows solo se previsto.

!!! warning "Raffreddamento camere"
    Evitare lo spegnimento immediato del raffreddamento a piena potenza. Utilizzare, quando disponibile, una fase di warm-up controllato.

## 4.8 Verifiche prima della sessione

- assenza di odori, rumori o temperature anomale;
- alimentatori correttamente ventilati;
- cavi integri e non in trazione;
- connettori ben inseriti;
- tensioni coerenti;
- assenza di condensa;
- spazio libero intorno ai componenti dissipanti;
- stato delle protezioni;
- capacità di accendere singolarmente le utenze critiche.

## 4.9 Caduta di tensione e instabilità

Sintomi possibili:

- disconnessioni USB durante il raffreddamento;
- reset della montatura durante uno slew;
- camere non rilevate;
- errori casuali dei motori;
- riavvio del router o dell’EAGLE3.

Diagnosi:

1. verificare tensione a vuoto e sotto carico;
2. controllare i connettori e la sezione dei cavi;
3. verificare l’assorbimento simultaneo;
4. isolare una utenza alla volta;
5. controllare i log di Windows e delle applicazioni;
6. sostituire temporaneamente l’alimentatore con uno noto e idoneo, se disponibile.

## 4.10 Blackout

In caso di interruzione di rete:

1. determinare se apparati e copertura sono alimentati da una sorgente di continuità;
2. non assumere che la montatura abbia conservato la posizione logica;
3. al ripristino, verificare fisicamente lo stato della copertura;
4. controllare integrità del filesystem e avvio di Windows;
5. verificare CPWI e la posizione della CGX-L;
6. non comandare la chiusura finché non è nota la posizione della montatura;
7. eseguire la procedura di avvio controllato.

### 4.10.1 Collaudo PowerWalker e VEVOR

[Procedura e verbale di collaudo PowerWalker–VEVOR (PDF, 5 pagine)](../assets/DSG-Collaudo-PowerWalker-VEVOR.pdf){ tabindex="0" } · [Collaudo e verbale in HTML](../operations/collaudo-powerwalker-vevor.md){ tabindex="0" }

**Stato: prova da eseguire in presenza.** La risposta BlueWalker n. 670017 non conferma la compatibilità con l’onda modificata del VEVOR. Il tempo di trasferimento dichiarato di 0 ms riguarda il passaggio a batteria in modalità Online. Occorre dimostrare anche che l’UPS accetti l’inverter come sorgente e riprenda la carica.

**Preparazione.** Operare di giorno con meteo stabile, copertura chiusa, Park verificato, interblocchi attivi e accesso locale. Le manovre spettano a un tecnico qualificato. Verificare protezioni, idoneità della sorgente, carica delle batterie e procedura di rientro. Non scollegare spine, terra o batterie per simulare il blackout. Usare un portatile a batteria, sincronizzare gli orologi e registrare display, stato ATS e log locali.

| Ciclo | Carico e condizioni |
|---|---|
| A | Carico sostitutivo idoneo da 100–150 W. Tenere al sicuro anche le altre utenze interessate dall’ATS. |
| B | Alimentatori reali di EAGLE, RUT955 e AllSky. CGX-L in Park, alimentata da EAGLE. |
| C | Carico rappresentativo di sessione con acquisizioni di prova, senza movimenti automatici. |

**Sequenza per ciascun ciclo.** Compilare una copia della pagina 5. Le durate sono criteri di prova locali. Passare al ciclo successivo solo dopo esito positivo, stabilizzazione e ricarica.

1. Osservare per 5 minuti la rete A con UPS in **Line Mode**, ECO disattivata e nessun bypass. Registrare V e Hz in ingresso e uscita, W, VA, carica e autonomia.
2. A T0 il tecnico simula l’assenza di rete a monte dell’ATS. Confermare il passaggio effettivo su B (VEVOR) e cronometrare l’eventuale permanenza in **Battery**.
3. Su B rilevare i valori a 30 secondi, 1 minuto e 5 minuti. Verificare Line Mode stabile, assenza di scarica e ripresa della carica, se osservabile. Con batteria sempre al 100% registrare la ricarica come non verificata e pianificare una prova dedicata.
4. A T1 ripristinare la rete. Confermare il rientro su A e il funzionamento del Bosch. Ripetere le letture agli stessi intervalli per 5 minuti.

**Arresto della prova.** In caso di allarme, surriscaldamento, instabilità o riserva insufficiente, interrompere subito e applicare il piano di rientro. Se dopo 30 secondi di sorgente stabile manca Line Mode, tornare alla sorgente sicura senza attendere la scarica.

| Verifica nei cicli B e C | Evidenza richiesta a entrambi i passaggi |
|---|---|
| EAGLE e N.I.N.A. | Stessi avvii di Windows e processo, USB stabili e Safety Monitor aggiornato. |
| CGX-L | Alimentazione 12 V presente, CPWI e ASCOM connessi, posizione e Park coerenti. |
| Teltonika RUT955 | Uptime crescente, LAN e VPN verificate separatamente. |
| AllSky | Identificativo di avvio invariato e nessuna immagine mancante rispetto alla cadenza iniziale. |

Conservare registri, orari e anomalie. Un ping o una riconnessione automatica non dimostrano continuità. Un esito negativo o non verificato impedisce di dichiarare superata la prova. Il Park dinamico va verificato separatamente in condizioni meccaniche sicure. Restano valide le procedure di emergenza e gli interblocchi della copertura.

## 4.11 Protezione dalle sovratensioni e messa a terra

La protezione da sovratensioni, fulminazioni indirette e differenze di potenziale deve essere valutata da un tecnico qualificato. Il sito include apparati esterni e cavi di rete/alimentazione che possono aumentare l’esposizione ai disturbi.

> **DA VALIDARE:** presenza e tipologia di SPD, messa a terra, differenziale e protezioni magnetotermiche.

## 4.12 Manutenzione preventiva

### Mensile

- controllo visivo di prese, alimentatori e cavi;
- verifica delle temperature;
- rimozione controllata della polvere;
- verifica delle uscite EAGLE3;
- controllo delle segnalazioni di errore.

### Trimestrale

- verifica dei serraggi accessibili a impianto disalimentato e da personale qualificato;
- test di spegnimento e riavvio controllato;
- verifica dello stato di installazione e della modalità UPS;
- aggiornamento della mappa delle utenze.

### Annuale

- verifica delle protezioni elettriche da parte di tecnico qualificato;
- controllo della messa a terra;
- valutazione dello stato degli alimentatori;
- sostituzione preventiva di componenti degradati;
- test documentato di blackout e ripristino.

## 4.13 Checklist DSG-CHK-004 – Impianto elettrico

- [ ] quadro integro e chiuso;
- [ ] protezioni non intervenute;
- [ ] alimentatori senza surriscaldamenti;
- [ ] cavi identificati;
- [ ] nessuna condensa;
- [ ] tensioni nominali verificate;
- [ ] uscite EAGLE3 correttamente mappate;
- [ ] apparati di rete alimentati;
- [ ] procedura di blackout disponibile;
- [ ] esito registrato.

## 4.14 Dati da validare

> **DA VALIDARE:** schema unifilare reale dell’impianto.

> **DA VALIDARE:** potenza disponibile, protezioni e sezioni dei cavi.

> **DA VALIDARE:** inventario completo degli alimentatori con modello e serial number.

> **DA VALIDARE:** installazione UPS, autonomia a carico reale, picchi in W e VA durante il Park e continuità in entrambe le commutazioni.

> **DA VALIDARE:** mappatura delle uscite di alimentazione dell’EAGLE3.

## 4.15 Riferimenti interni

- [Capitolo 3 – Struttura della cupola](03-struttura-cupola.md)
- [Capitolo 6 – EAGLE](06-eagle.md)
- [Capitolo 18 – Emergenze e recovery](18-emergenze-recovery.md)
- [Capitolo 19 – Manutenzione preventiva](19-manutenzione-preventiva.md)
