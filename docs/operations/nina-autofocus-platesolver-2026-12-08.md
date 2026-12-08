# N.I.N.A. — autofocus e plate solver verificati l’8 dicembre 2026

| Campo | Valore |
|---|---|
| Identificativo | DSG-OPS-NINA-20261208 |
| Versione | 1.1 |
| Data | 08/12/2026, Europe/Rome |
| Stato | Analisi storica e configurazioni salvate; collaudo autofocus sul cielo non eseguito |
| Ambito | Celestron C8 + Riduttore; Skywatcher 4-200P + Evoguide Copy |
| Software osservato | N.I.N.A. 3.2; Hocus Focus 3.0.0.25; ASTAP 2026.11.29 x64 e D80 |

## Scopo e limiti

L’Owner ha autorizzato analisi delle curve e delle sessioni già acquisite, configurazione autofocus, tempi personalizzati per filtro ed eventuali gain/offset dedicati, senza attivare cupola o strumentazione. Ha richiesto anche l’aggiornamento della documentazione del plate solver.

Questo intervento non esegue autofocus, acquisizioni, cambi filtro, movimenti, connessioni/disconnessioni o prove di safety. Non modifica driver/firmware, sequenze operative, librerie di calibrazione o parametri scientifici di acquisizione. Le elaborazioni sospese restano sospese; H: e K: esclusi. Il profilo TEST rimane attivo: i due profili modificati vengono letti al loro normale caricamento futuro.

Le configurazioni sono ricavate dallo storico e salvate, non certificate come ottimo globale o collaudate fisicamente. Backlash, verso finale del Pegasus, saturazione, temperatura/fuoco e offset differenziali dei filtri richiedono misure dedicate e non vengono inventati.

## Profili e provenienza

- **Celestron C8 + Riduttore**: riduttore 0,63×, focale salvata 1260 mm, QHY695A mono, Pegasus sullo specchio primario, OAG.
- **Skywatcher 4-200P + Evoguide Copy**: correttore/riduttore 0,95×, 760 mm, ATR294C, ESATTO, telescopio di guida Evoguide.
- **CGX-L TEST ALPHA12**: profilo distinto sul quale sono registrate le curve storiche del Quattro; nessuna modifica autofocus applicata a TEST in questo intervento. Il precedente collegamento ASTAP/D80 su TEST resta conservato.

Analizzati **163 report autofocus**: 103 C8 e 60 TEST. Nessun report con ID Copy: il trasferimento del modello Quattro al Copy è una scelta iniziale motivata dalla corrispondenza del setup, non una validazione diretta del Copy.

Fit comparabili su 156 report: 98 C8 e 58 TEST con almeno sette posizioni valide e distinte. Cinque C8 senza punti sufficienti/validi e due Extreme con sei punti validi restano nel conteggio delle evidenze, ma sono esclusi dal confronto a tre modelli. Un report con HFR finale non numerico è trattato come mancante, non zero. File originali e SHA-256 preservati; nessun dato sintetico sostituisce un’osservazione.

I gruppi filtro/binning vengono conservati separati. HFR in pixel a bin 1 e 2 non è direttamente confrontabile; le statistiche aggregate descrivono errori relativi per curva, non un’unica qualità ottica assoluta. I report non attestano tutti i tentativi o tutte le accettazioni delle sessioni.

## Metodo matematico offline

Posto `u = (x − x_c)/s`, con `s` passo autofocus della curva, si confrontano:

1. parabola: `H = h + a u²`;
2. iperbole simmetrica: `H = h + a (sqrt(1 + (u/b)²) − 1)`;
3. iperbole asimmetrica legacy Hocus Focus: stessa altezza al vertice, larghezze `bL/bR`, con peso `w = clamp(−u, 0, 1)` fra i due rami.

Per il terzo modello:

```text
H = h + a × [w × sqrt(1 + (u/bL)²)
          + (1 − w) × sqrt(1 + (u/bR)²) − 1]
```

Minimizzazione numerica dei residui pesati con inizializzazioni multiple, centro vincolato all’intervallo misurato e parametri positivi. Errori per punto mancanti o degeneri regolarizzati rispetto alla mediana della curva; non sono errori standard calibrati della mediana stellare.

Controlli:

- leave-one-out (LOO): refit togliendo ciascun punto, predizione del punto escluso e dispersione della posizione stimata;
- errore predittivo RMS normalizzato alla mediana HFR osservata della singola curva;
- sensibilità del centro a loss robusta soft-L1;
- segnalazione dei fit prossimi ai limiti dei parametri e delle curve senza sufficiente campionamento;
- confronto paired per data civile, con bootstrap di cluster come diagnostica di dipendenza;
- recupero del centro noto in tre curve sintetiche, una per modello, ed equivalenza asimmetrico/simmetrico a larghezze uguali;
- ricontrollo SHA-256 dei 163 report dopo l’analisi.

L’analisi usa SciPy, non il motore ALGLIB di NINA: formula legacy controllata sul sorgente Hocus Focus **release/v3.0.0.25**, ma non si dichiara equivalenza binaria del fitting. La regolarizzazione dei pesi e la loss robusta sono diagnostiche offline. Nessun rigetto di punti viene usato per migliorare artificialmente il confronto; il plugin conserva la sua logica esistente di massimo un outlier. Non viene installato un nuovo motore o codice runtime.

## Risultati e scelta del modello

| Setup storico | Report confrontabili | Parabola: errore LOO mediano | Iperbole simmetrica | Iperbole asimmetrica |
|---|---:|---:|---:|---:|
| C8 | 98 | 5,21% | 5,19% | 4,08% |
| Quattro TEST | 58 | 12,81% | 5,79% | 8,40% |

Percentuali riferite alla scala HFR della curva, **non** errori percentuali del fuoco, tassi di fallimento o miglioramenti fotografici misurati.

La dispersione mediana LOO del centro è circa 0,180 passi AF per l’asimmetrico C8 e 0,0174 passi per il simmetrico Quattro. Il fit C8 più flessibile predice meglio i punti in aggregato ma ha maggiore sensibilità del centro: non si dichiara migliore precisione fisica dal solo residuo.

Nel bootstrap per data civile l’intervallo diagnostico 95% della mediana log(errore asimmetrico/simmetrico) è circa −0,234…+0,007 per C8 e +0,162…+0,494 per Quattro. Il primo comprende zero: si conserva la famiglia C8 già operativa; sul Quattro il modello simmetrico è favorito anche per parsimonia. Date civili non equivalgono a notti indipendenti; selezione e valutazione avvengono sullo stesso archivio, quindi non sono un collaudo prospettico.

**Configurazione scelta:** iperbole pesata asimmetrica sul C8; iperbole pesata simmetrica sul Copy. Nella versione installata questo è espresso da `UnevenHyperbolicFitEnabled=true/false` e `WeightedHyperbolicFitEnabled=true`. La documentazione corrente descrive anche Hybrid e altre funzioni successive: non vengono attribuite alla 3.0.0.25 né installate.

## Configurazione autofocus salvata

| Parametro | C8 | Skywatcher Copy |
|---|---|---|
| Metodo | Star HFR / Hocus Focus | Star HFR / Hocus Focus |
| Fit | Iperbolico asimmetrico pesato | Iperbolico simmetrico pesato |
| Passo AF | 200, conservato | 5000, conservato |
| Offset iniziale | 4, conservato | 3, conservato |
| Frame per punto | 1 | 1 |
| Attesa dopo movimento | 2 s | 1 s |
| Tentativi totali AF | 2 | 2 |
| Timeout AF | 600 s | 600 s |
| Soglia R² | 0,85, conservata | 0,85, conservata |
| Pausa guida durante AF | Sì, OAG/specchio mobile | No, guida separata |
| Backlash NINA | ABSOLUTE, 0/0 invariati | ABSOLUTE, 0/0 invariati |
| Offset fra filtri | Disabilitati, non calibrati | Disabilitati, non calibrati |
| Fast Focus | Non attivato | Non attivato |

Gli offset C8 erano abilitati ma tutti nulli e senza riferimento AF. Ora sono disabilitati: si mantiene il rifocheggiamento previsto dalle sequenze al cambio filtro, senza simulare una calibrazione differenziale. Non si aggiungono compensazioni concorrenti in driver e NINA.

### Tempi, binning e gain/offset per filtro

| Setup | Filtro nel profilo | Esposizione AF | Binning AF | Gain AF | Offset AF |
|---|---|---:|---|---:|---:|
| C8 | L-Pro, Luminanza | 6 s | 2×2 | 15 | 132 |
| C8 | Red, Green, Blu | 10 s | 2×2 | 15 | 132 |
| C8 | HA 7nm | 15 s | 2×2 | 15 | 132 |
| C8 | SII 7nm, OIII 7nm | 15 s | 2×2 | 15 | 132 |
| Copy | LPRO, UHC | 5 s | 1×1 | 910 | 99 |
| Copy | Extreme | 10 s | 1×1 | 910 | 99 |

L-Pro/luminanza/RGB/Hα C8 conservano i tempi già configurati; SII/OIII passano da ereditarietà a 15 s espliciti, senza curve narrowband C8 sufficienti per ottimizzarli. Nel Copy i tempi diventano espliciti. Extreme passa dal default 5 s a un valore iniziale prudenziale di 10 s: due dei quattro report storici presentano un punto HFR zero alle estremità sfocate. Ciò indica una misura senza stelle utilizzabili, non prova da solo che la causa fosse esposizione insufficiente; non si promette che 10 s risolva ogni caso.

Gli override gain/offset sostituiscono −1 (ereditato) con gli stessi valori camera già salvati. Sono impostazioni AF deterministiche, non aumenti di guadagno o nuovi valori ottimizzati sperimentalmente. Il manuale QHY695A indica 15/132 come punto di partenza; per ToupTek non si convertono numeri del driver in scale ZWO e non si forza HCG. Nessuna modifica a gain/offset delle LIGHT o alle calibrazioni.

Gli slot vuoti/senza nome rimangono invariati e non ricevono tempi scientificamente inventati. Non vengono designati come filtro di autofocus.

### Velocità e criterio operativo

Si mantiene un frame per punto, senza raddoppiare tutte le esposizioni. Il maggior costo è acquisizione/lettura e movimento, non il solo fit numerico. Non si riducono a cinque i punti del Quattro per risparmiare: resterebbero troppo pochi gradi di libertà per controllo e rigetto.

Per pianificare, non come benchmark:

```text
T ≈ (N + 2) × esposizione_AF
  + N × settle
  + tempi di lettura, movimento e calcolo
```

Con 11 punti C8 e assestamento 2 s: quota esposizioni+settle circa 100 s a 6 s, 152 s a 10 s, 217 s a 15 s. Con sette punti Quattro e assestamento 1 s: circa 52 s a 5 s, 97 s a 10 s. Il numero di punti è un’ipotesi di pianificazione, non un vincolo fisso della routine; il risparmio teorico rispetto a 3 s è rispettivamente 11 s e 14 s in questi esempi. Le due esposizioni aggiuntive sono una stima del controllo iniziale/finale; estensioni della curva, driver e retry aumentano la durata reale. Non sono tempi misurati con la nuova configurazione.

Fast Focus, uso di L come riferimento per tutti i filtri e compensazione termica automatica potrebbero ridurre i tempi, ma richiedono prima offset ripetibili, temperatura affidabile e verifica sul cielo. Non si abilita una scorciatoia che trasferisca una posizione non calibrata a un altro filtro.

## Plate solver: configurazione precedente conservata

ASTAP x64 **2026.11.29** e **D80** sono installati affiancati su EAGLE, nella cartella utente Documents/ASTAP-2026.11.29-D80. Il vecchio programma e H17/H18 rimangono disponibili per rollback. Verificati 1480 file, avvio della versione corretta e persistenza D80 dopo chiusura/riapertura.

| Profilo | Catalogo | Downsample ASTAP | Tentativi solve totali | Intervallo retry |
|---|---|---:|---:|---|
| C8 | D80 | 1 | 2 | 1 minuto |
| Skywatcher Copy | D80 | 2 | 2 | 1 minuto |
| CGX-L TEST ALPHA12 | D80 | 2 | 2 | 1 minuto |

Raggio 30°, massimo 500 stelle, binning acquisizione solve 1 e tolleranze già presenti conservati. Downsample solver e binning autofocus sono parametri diversi.

Prove standalone su EAGLE, soltanto copie di immagini già acquisite:

- M27 C8: D80, downsample 1, soluzione in 4,3 s; campo GUI 0,45°;
- NGC281 Quattro: D80, downsample 2, soluzione in 0,2 s; campo GUI 0,98°.

Sono tempi del solver, escluso caricamento RDP, non prove di centratura o esposizione da 10 s. Le prove locali preliminari C8 con downsample 2 e 500 stelle non risolvevano quel campione; nessuna promessa di soluzione universale. Il fallback online e le differenze Sync/Slew dei profili non sono stati uniformati. Sul TEST il fallback salvato è ASTAP, distinto da quello online C8/Copy: non è un secondo motore indipendente.

Il pacchetto portatile è stato verificato localmente per CRC e SHA-256; non si dichiara un hash remoto di tutti i file dopo estrazione. L’aggiornamento autofocus preserva integralmente PlateSolveSettings.

## Backup, verifica e rollback

Backup privati datati dei 17 file dei profili prima dell’autofocus, successivi alla configurazione ASTAP. Dopo la copia dei soli due profili inattivi: rilettura completa, XML valido, whitelist delle modifiche, confronto byte per byte con i due file preparati e conservazione degli altri 15 file. Nessuna sovrascrittura del TEST attivo.

### Aggiornamento autorizzato dell’assestamento — 8 dicembre 2026

L’Owner ha autorizzato esclusivamente `FocuserSettleTime` da 3 a **2 s sul C8** e da 3 a **1 s sullo Skywatcher Copy**, lasciando invariate le esposizioni e senza azionare la strumentazione.

Prima della modifica è stata acquisita una nuova copia completa dei **17 file** dei profili e creato il backup privato `backup-before-settle.zip`, con controllo CRC superato, conservato su **J:** insieme a Before/Prepared/After, piano delle modifiche, SHA-256 e ricevuta. I percorsi personali e i profili integrali non vengono pubblicati.

Dopo la scrittura dei soli due `.profile` inattivi è stata eseguita una nuova rilettura da EAGLE: **PASS**, due file byte-identici ai preparati, altri **15 byte-identici al backup**; XML valido. Il confronto byte per byte ammette esclusivamente i due valori di assestamento: esposizioni per filtro, gain/offset, modelli, plate solver, sequenze e tutte le altre impostazioni restano invariati. TEST ALPHA12 rimane attivo e invariato.

Non sono stati caricati i profili modificati, riavviata NINA, connessi dispositivi o impartiti comandi hardware. I valori saranno letti al prossimo normale caricamento di C8/Copy. **Il collaudo sul cielo resta da effettuare**: precisione, vibrazioni e risparmio temporale effettivo non sono attestati dalla verifica dei file.

Rollback della sola riduzione: con C8/Copy non attivi, ripristinare soltanto i rispettivi `.profile` dal nuovo backup pre-assestamento e verificare la rilettura. Questo riporta entrambi a 3 s conservando la configurazione AF e ASTAP/D80 precedente; non usare il backup pre-autofocus per annullare soltanto l’assestamento.

I backup e i manifest individuali restano privati: i profili contengono credenziali e dati del sito. Non pubblicare XML integrali, RTSP autenticati, seriali, coordinate o path personali.

### Rollback dell’intera configurazione autofocus e del plate solver

Per annullare l’intera configurazione autofocus (non soltanto la riduzione dell’assestamento): ripristinare **soltanto C8 e Copy** dal backup immediatamente precedente all’autofocus quando non sono attivi, oppure annullare i campi registrati nel manifest privato; verificare il readback. Questo conserva ASTAP/D80 e il pacchetto A. Per annullare anche ASTAP usare il distinto backup pre-ASTAP, ripristinando percorso vecchio e downsample C8 precedente, con ASTAP chiuso e senza sovrascrivere il profilo attivo.

Il rollback documentale è il revert della PR; non modifica automaticamente EAGLE.

## Residui da verificare sul cielo, fuori da questo intervento

1. Collaudare sul cielo gli assestamenti 2 s C8/1 s Copy rispetto ai precedenti 3 s, verificando vibrazioni, ripetibilità e HFR finale in condizioni comparabili; nessuna equivalenza di precisione o durata misurata è già dichiarata.
2. Tre autofocus ripetuti per setup e filtro, con stessa configurazione; conservare frame e report per misurare stelle, saturazione, fuoco finale e ripetibilità.
3. Verificare Extreme a 10 s e C8 narrowband a 15 s ai due estremi della curva; regolare un parametro per volta solo dopo misura.
4. Misurare backlash/verso fisico Pegasus; scegliere un solo livello di compensazione e limiti sicuri.
5. Verificare ripresa guida OAG/Evoguide, cambio filtro e post-flip.
6. Ricostruire offset dei filtri con misure ravvicinate e controllo della deriva termica, prima di introdurre un filtro di riferimento.
7. Verificare recovery delle sequenze e trigger HFR; le sequenze non sono state modificate.
8. Il produttore PrimaLuceLab segnala il Device Hub come possibile rimedio a movimenti irregolari con connessione ASCOM diretta: qui non è stata dimostrata quell’anomalia e non si cambia driver o percorso di connessione.

Nessun collaudo hardware viene sostituito dalle prove sintetiche, dalle curve storiche o dalla rilettura dei file.

## Fonti primarie

- [NINA: metodo autofocus, parametri, override e backlash](https://nighttime-imaging.eu/docs/master/site/advanced/autofocus/).
- [NINA: impostazioni equipment e filtri](https://nighttime-imaging.eu/docs/master/site/tabs/options/equipment/).
- [Hocus Focus 3.0.0.25: opzioni effettivamente supportate](https://github.com/ghilios/hocus-focus/blob/7e89ccb612fbd1ad15d8b7cad72e0bbd392e27a4/Joko.NINA.Plugins/Joko.NINA.Plugins.HocusFocus/AutoFocus/AutoFocusOptions.cs).
- [Hocus Focus 3.0.0.25: modello asimmetrico](https://github.com/ghilios/hocus-focus/blob/7e89ccb612fbd1ad15d8b7cad72e0bbd392e27a4/Joko.NINA.Plugins/Joko.NINA.Plugins.HocusFocus/StarDetection/HyperbolicUnevenFittingAlglib.cs).
- [Hocus Focus: documentazione corrente dei modelli, con funzionalità successive](https://ghilios.github.io/hocus-focus/overview/hyperbola-fitting/).
- [PrimaLuceLab: ESATTO/SESTO SENSO con NINA](https://www.primalucelab.com/blog/support/how-to-use-sesto-senso-and-esatto-with-nina-astronomy-imaging-suite/).
- [Pegasus: autofocus e avvertenze per SCT](https://pegasusastro.com/wp-content/uploads/2022/05/autofocus_with_sgp.pdf), guida SGPro: principi meccanici applicabili, valori numerici non trasferiti automaticamente a NINA.
- [QHY695A: manuale e gain/offset iniziali](https://www.qhyccd.com/file/repository/PDF/CameraManual/QHY695A_Manual_EN.pdf).
- [ToupTek ATR294C: caratteristiche e compromesso gain/dinamica](https://www.touptekastro.com/collections/cooled-camera/products/atr294c).
- [Optolong L-eXtreme: due bande da 7 nm](https://optolong.com/cms/document/detail/id/100.html).
- [ASTAP: distribuzione, database e solving](https://www.hnsky.org/astap.htm).

## Registro revisioni

| Versione | Data | Modifica |
|---|---|---|
| 1.0 | 08/12/2026 | Analisi storica, modelli distinti, configurazione AF per filtro, evidenza plate solver, rollback e limiti |
| 1.1 | 08/12/2026 | Assestamento C8 2 s/Copy 1 s autorizzato, backup preventivo, readback PASS; esposizioni invariate e collaudo sul cielo aperto |
