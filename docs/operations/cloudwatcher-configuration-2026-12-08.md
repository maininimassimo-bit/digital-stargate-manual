# CloudWatcher — configurazione e verifica dell’8 dicembre 2026

| Campo | Valore |
|---|---|
| Identificativo | DSG-OPS-CW-20261208 |
| Revisione | 1.0 |
| Data | 08/12/2026 — Europe/Rome |
| Stato | Modifiche locali applicate; verifica osservativa completata; collaudi fisici pendenti |
| Ambito | Documentazione delle operazioni già autorizzate dall’Owner; nessuna distribuzione runtime da questo documento |

## 1. Perimetro e fonti

L’Owner ha autorizzato separatamente l’attivazione di **UNKNOWN generates UNSAFE** e, dopo la proposta, l’allineamento delle soglie pioggia al sensore C e della quota al riferimento SLM di N.I.N.A.

Rilevato AAG CloudWatcher MASTER **9.05.000**, firmware **5.86**. La fotografia della scheda commerciale indicata dall’Owner corrisponde al tipo C del produttore: identificazione del modello dichiarato, non ispezione fisica del componente montato. La generazione della centralina da sola non esclude sostituzioni del coperchio.

La quota e il riferimento sul livello medio del mare sono stati confermati dall’Owner usando N.I.N.A.; non è stato acquisito un nuovo fix GPS indipendente. L’anemometro **Black**, già selezionato, è stato confermato dall’Owner.

Seriali, indirizzi di rete, coordinate, quota esatta e file di configurazione esportati restano nel dossier privato. Non allegare export del Registro o screenshot con questi dati al repository pubblico.

## 2. Configurazione applicata

| Parametro | Prima | Dopo verificato |
|---|---:|---:|
| UNKNOWN generates UNSAFE | Non selezionato | Selezionato |
| Dry — limite superiore classe Wet | 3200 cicli | 3200 cicli, invariato |
| Wet — confine inferiore verso Rain | 2400 cicli | **2800 cicli** |
| Minimo Rain / limite UNKNOWN Rain | 0 cicli | **10 cicli** |
| Altitude ASL | Non allineata al riferimento Owner | Allineata alla quota N.I.N.A. confermata SLM |
| Anemometro | Black | Black, invariato |

Nel software Windows, i valori sono i limiti delle **classi**, non quantità di pioggia in millimetri: Dry sopra 3200, Wet approssimativamente fra 2800 e 3200, Rain fra il minimo 10 e 2800; sotto il minimo interviene la condizione UNKNOWN secondo le letture consecutive configurate. Non interpretare il valore 10 come soglia d’inizio pioggia. La corrispondenza fra minimo Rain nella scheda Limits e Rain nella sezione Alarm è stata verificata nell’interfaccia.

Rimasti invariati: ciclo **10 s**, timeout **5 s**, media vento **6 letture**, ritorno a SAFE **300 s**, Cloud Alarm Delay **0 s**, offset ambiente/IR **0**, controllo hardware switch **Disabled** e coefficienti K preesistenti. Riscaldamento conservato: Low 0 °C / Delta 6 °C, High 20 °C / Delta 4 °C, minimo 10%, impulso +10 °C per 60 s dopo 600 s.

Condizioni UNSAFE osservate: **Overcast, Rain, VeryWindy, VeryLight, Humid**. **Wet non è stato abilitato come UNSAFE**: tale scelta è separata dall’allineamento delle soglie. Non convertire queste impostazioni osservate in una raccomandazione universale per altri impianti.

## 3. Backup e applicazione

Prima di ciascuna fase è stata esportata l’intera chiave del Registro:

`HKEY_CURRENT_USER\Software\VB and VBA Program Settings\AAG_CloudWatcher`

I due backup privati sono identificati dai nomi:

- `CloudWatcher-before-UNKNOWN-UNSAFE-20261208-1347.reg`;
- `CloudWatcher-before-RainC-Altitude-20261208-1415.reg`, circa 16 KB, esportazione terminata alle 14:16.

Entrambi sono stati riaperti in Blocco note: intestazione Registry Editor Version 5.00, chiave principale e sottosezioni presenti. Non sono stati importati durante la verifica. Percorso completo e valori precedenti sono nel rapporto locale privato.

Le opzioni bloccate durante l’acquisizione hanno richiesto Stop/Start. La prima fase UNKNOWN ha avuto una pausa breve. Nella seconda fase l’acquisizione è rimasta ferma approssimativamente dalle 14:17 alla prima ripresa delle 14:22, con una seconda pausa fino alla ripresa definitiva intorno alle 14:24. Gli intervalli non costituiscono una misura continua di disponibilità.

**Anomalia di inserimento conservata:** il primo Start della seconda fase ha mostrato una cifra finale residua nel campo quota. È stato fermato il programma di acquisizione, rimossa la cifra e verificato il valore corretto dopo la ripresa. Il breve intervallo della prima ripresa non va usato per confronti barometrici; i valori esatti e i riscontri sono nel dossier privato.

Nessun comando di apertura, chiusura, slew o park è stato inviato a cupola o montatura. N.I.N.A. e SafetyMonitor Hub non sono stati disconnessi o riconfigurati.

## 4. Catena SafetyMonitor e riscontri

Catena configurata osservata:

`CloudWatcher → file JSON meteo → driver ASCOM CloudWatcher → SafetyMonitor Hub → N.I.N.A.`

Il profilo Hub contiene CloudWatcher e TS Shelter come sorgenti selezionate; cinque slot non significano cinque sorgenti. Gli stati salvati nel profilo non certificano la disponibilità live di ciascun driver. Nel profilo TS Shelter i limiti meteo opzionali risultavano disabilitati: non attestare una seconda verifica meteo completa.

Il driver CloudWatcher usa il JSON locale attivo e **MaxSecsDiff = 60 s**. La scadenza del file e gli UNKNOWN di sensore sono protezioni distinte: un file aggiornato con un sensore UNKNOWN non viene reso scaduto dal solo errore del sensore.

Dopo la prima fase: checkbox UNKNOWN selezionato e JSON aggiornato alle **13:57:21**. Dopo la seconda fase:

- interfaccia: Limits **3200 / 2800 / 10**, Alarm Rain **< 10**, UNKNOWN → UNSAFE selezionato e quota corretta dopo Start;
- comunicazione seriale ON e indicazione di registrazione attiva; misure variabili su più cicli fino almeno alle 14:29;
- JSON delle **14:26:08** leggibile: `rain=3328`, `rainSafe=Safe`, `light=2`, `lightSafe=Unsafe`, `safe=0`;
- pressione assoluta/relativa compatibile con il nuovo riferimento SLM; verifica di coerenza, non calibrazione barometrica indipendente;
- N.I.N.A. alle **14:30**: SafetyMonitor Hub con **Sicuro = False**, coerente con VeryLight diurno.

Questi riscontri verificano applicazione e continuità dei dati nel periodo osservato. Non provano causalmente tutte le transizioni o la chiusura fisica.

## 5. Relè: anomalia aperta

L’indicazione **Switch state** è passata da **Opened** prima dell’intervento a **Closed** dopo Stop/Start, pur con Switch Control Disabled; nel JSON il campo `switch` è passato da 1 a 0. Non è stato inviato un comando manuale al relè.

**Non è lo stato della cupola.** L’assenza di comandi espliciti non certifica l’assenza di effetti fisici indiretti. Occorre chiarire cablaggio, ruolo e comportamento del relè in sola lettura prima di qualsiasi intervento. Non tentare di ripristinare il relè o abilitarne il controllo sulla base di questa nota. Il manuale avverte che lo switch disabilitato conserva il proprio stato e può divergere dallo stato SAFE/UNSAFE.

## 6. Limiti, residui e ripristino

Restano aperti:

1. collaudo asciutto/una goccia/più gocce in manutenzione isolata dalla catena attiva;
2. prova controllata UNKNOWN → UNSAFE, file scaduto/mancante/illeggibile e driver in errore; nessun guasto è stato indotto;
3. verifica della persistenza dopo riavvio completo, non eseguito;
4. verifica passiva del relè descritta sopra;
5. confronto nuvole/AllSky su serie temporali prima di modificare soglie stagionali o K;
6. eventuale proposta separata Wet → UNSAFE dopo il collaudo pioggia.

Ripristino locale: usare il backup della fase pertinente solo in manutenzione autorizzata, conservando quello precedente e valutando le dipendenze operative prima di fermare l’acquisizione. Importare un backup completo può ripristinare anche altre opzioni: il primo precede UNKNOWN → UNSAFE; il secondo precede soglie C e quota. Non eseguire un’importazione indiscriminata sulla catena attiva.

Rollback documentale: revert della PR; non ripristina automaticamente la configurazione sul dispositivo. Nessun test sintetico, CI o build del sito sostituisce un collaudo fisico.

## 7. Riferimenti

- [Taratura sensore pioggia — Lunatico](https://lunaticoastro.com/cloudwatcher-rain-sensor-calibration/)
- [Classificazione dei limiti Windows](https://lunaticoastro.com/aagcw/enhelp/topics/idh-topic150.htm)
- [Setup: quota, riscaldamento e switch](https://lunaticoastro.com/aagcw/enhelp/topics/idh-topic170.htm)
- [UNKNOWN e allarmi](https://lunaticoastro.com/aagcw/enhelp/topics/idh-topic200.htm)
- [Backup completo dal Registro](https://lunaticoastro.com/cw-save-settings/)
- [Note sulla rilevazione delle nuvole](https://lunaticoastro.com/docs/NotesOnCloudDetection.pdf)
- [SafetyMonitor Hub — documentazione autore](https://www.dehilster.info/astronomy/ascom-safetymonitor-hub.php)
- [Capitolo 26](../chapters/26-monitoraggio-meteo-sicurezza-ambientale.md)

## 8. Registro revisioni

| Revisione | Data | Contenuto |
|---|---|---|
| 1.0 | 08/12/2026 | Configurazione autorizzata, backup, verifiche e residui; nessuna nuova operazione fisica |
