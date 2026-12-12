# NGC 288 con maschera DQ d’archivio

Lo studio integra il [confronto FLT/FLC](NGC288-FLC-FLT.md) di BKL‑046 su due esposizioni ACS/WFC F606W da 10 s. Il campione precedente partiva da 24 coppie sorgente-esposizione con il flag 4096 al centro. Qui è stato selezionato un picco per ciascuna regione di 512 × 512 pixel sui soli FLT MAST, prima di misurare gli FLC corrispondenti. L’analisi usa le posizioni sul rivelatore, le mappe di area dei pixel e la maschera DQ d’archivio con i soli valori 0 e 64 ammessi.

| Esposizione | Picchi | Misure con entrambi gli anelli al raggio di 12 px | Scarto massimo FLT/FLC |
|---|---:|---:|---:|
| `j9l9abyoq` | 64 | 52 | 2,401% |
| `j9l9ada9q` | 64 | 49 | 2,626% |

Tutte le 101 misure del raggio primario rientrano nella soglia del 5%. Lo scarto è calcolato sul flusso netto di coppie con copertura comune. I 27 picchi rimanenti restano nel denominatore e non hanno una misura valida con entrambi gli anelli.

Il WCS MAST originale e il WCS con rifinitura affine concordano su 126 associazioni Gaia univoche per esposizione, corrispondenti a 111 sorgenti distinte. La rifinitura ha escluso dagli ancoraggi le posizioni Gaia entro 8 pixel dai picchi esaminati. I quattro gruppi di ancoraggi esclusi dalla stima hanno residui P90 fra 0,361 e 0,406 pixel. Nessuno dei 512 controlli con posizioni traslate di 20 pixel ha dato una corrispondenza concordante. L’intersezione tra le associazioni e la misura fotometrica primaria comprende 100 coppie sorgente-esposizione e 90 sorgenti distinte.

La selezione da FLT favorisce picchi puliti e luminosi. Le misure riguardano il confronto relativo fra prodotti d’archivio della stessa esposizione. La validazione del flusso assoluto, il confronto con la calibrazione CALACS in corso e la prova scientifica con PixInsight restano aperti.

[Riscontro e impronte delle evidenze](NGC288-supporto-DQ-Gaia-riscontro.json)

## Ripetibilità e rumore nei pixel nativi

Per 10 sorgenti Gaia misurabili in entrambe le esposizioni, lo scarto massimo fra le pose è del 2,78% nei FLT e del 2,85% nei FLC. Entrambi gli anelli di fondo sono inclusi. Ogni posa conserva la propria maschera di supporto.

Su 64 riquadri del rivelatore ACS, il confronto usa coppie di pixel distanti 1 o 4 pixel, in entrambe le direzioni. I prodotti FLT e FLC condividono i pixel con DQ zero, errori finiti e positivi e una selezione di cielo definita sul FLT. Non si applica alcun ricampionamento. La mediana per riquadro della dispersione robusta, normalizzata con ERR, va da 1,005 a 1,022 nei FLT e da 1,013 a 1,041 nei FLC.

Le sorgenti e i riquadri appartengono alle stesse due esposizioni. I risultati riguardano il flusso relativo e il rumore nei pixel nativi per questo campo. Per il rumore ricampionato e la validazione del flusso assoluto restano necessari i rispettivi controlli scientifici.

[Misure e impronte del confronto](NGC288-ripetibilita-rumore-riscontro.json)

## Riproduzione CALACS e maschera AstroDrizzle per j9l9abyoq

Il replay CALACS 10.4.1 dell'esposizione ACS/WFC j9l9abyoq ha rigenerato i prodotti FLT e FLC. Per ciascun prodotto coincidono i 33.554.432 campioni SCI ed ERR dei due chip. Per tutte le 51 aperture Gaia per prodotto, lo scarto di flusso è zero con entrambi gli anelli di fondo e la selezione DQ stretta.

Le differenze DQ rispetto a MAST sono tutte sul bit 4096. Il totale è 53.760 pixel nei FLT e 102.874 nei FLC. Sul FLC, le due maschere prodotte dal replay AstroDrizzle, inizializzato con i cinque FLC e i WCS pubblicati, coincidono pixel per pixel con il bit 4096 pubblicato per j9l9abyoq. Applicandole al prodotto CALACS in memoria, coincidono tutti i campioni DQ FLC.

La prova riguarda una singola esposizione e i riferimenti archiviati. L'identità del binario storico resta da dimostrare. Il replay FLT dell'associazione è una prova separata. Il rendiconto mantiene aperte le chiusure scientifiche.

[Riscontro e impronte degli archivi](NGC288-CALACS-a03-riscontro.json)

## Diversità dei puntamenti e copertura dei mosaici pubblicati

Per l'associazione j9l9ab010, proiettiamo i cinque WCS pubblicati su una griglia fissa di 561 punti per chip del primo FLT. Includiamo le tabelle di distorsione e verifichiamo il ritorno alle coordinate del chip di origine. Tutte e cinque le pose coprono 928 punti su 1.122 della griglia. La coppia j9l9abyoq/j9l9abyqq resta sotto 0,1 pixel di differenza di fase subpixel su entrambi i chip. Nelle altre coppie sullo stesso chip, almeno il 94,6% dei punti comuni raggiunge la soglia descrittiva.

Per i mosaici di j9l9ab010 e j9l9ad010, confrontiamo SCI, WHT e CTX dei prodotti DRZ e DRC sulla stessa griglia di ciascuna associazione. La copertura valida coincide all'interno di ciascuna coppia, rispettivamente su 18.561.631 e 18.560.470 pixel. Il CTX differisce su 7.588 e 13.744 pixel, e il WHT positivo su 329.164 e 243.406 pixel. Per il conteggio delle pose, raggruppiamo i due bit CTX dei chip che le intestazioni attribuiscono alla stessa esposizione.

La griglia di puntamento e i mosaici misurano supporti diversi. I valori WHT descrivono i pesi pubblicati. La calibrazione delle incertezze e la covarianza del rumore ricampionato restano da verificare.

[Riscontri e impronte degli archivi](NGC288-geometria-copertura-riscontro.json)

## Covarianza del fondo nei mosaici ricampionati

Nei prodotti DRZ e DRC di due associazioni NGC 288, misuriamo la covarianza su 125 riquadri accettati di 128 × 128 pixel. Usiamo lo stesso supporto per i prodotti di ogni associazione, con WHT positivo, CTX uguale e maschera delle sorgenti. Sottraiamo un piano locale. La correlazione mediana fra pixel adiacenti è fra 0,465 e 0,522 secondo prodotto, asse e associazione. La correlazione nel controllo con permutazione spaziale rimane inferiore a 0,004 in valore assoluto. Nei blocchi completi 4 × 4, il rapporto mediano tra varianza della somma e previsione a pixel indipendenti va da 5,05 a 5,90.

Con una maschera del cielo più severa, la correlazione adiacente scende a 0,386–0,444 e il rapporto 4 × 4 a 4,04–4,52. Il controllo con rumore bianco sintetico restituisce una correlazione orizzontale di −0,006. La media mobile con correlazione orizzontale attesa 0,5 restituisce 0,490.

Le due associazioni usano pose distinte dello stesso campo. Il risultato misura la struttura correlata residua dopo la selezione del cielo e resta sensibile a quella selezione. Per quantificare la sola componente introdotta dal ricampionamento e calibrare le incertezze servono controlli ulteriori. [DrizzlePac Handbook, pesi e rumore correlato](https://hst-docs.stsci.edu/drizzpac/chapter-3-description-of-the-drizzle-algorithm/3-3-weight-maps-and-correlated-noise)

[Riscontri e impronte degli archivi](NGC288-covarianza-mosaici-riscontro.json)

### Struttura condivisa fra le due associazioni

Le due associazioni contengono dieci pose distinte dello stesso campo. Per confrontarle usiamo la coppia di pixel più vicina per ciascuna posizione celeste, senza interpolare i valori SCI. Manteniamo il supporto comune ai prodotti DRZ e DRC di entrambe le associazioni e sottraiamo un piano locale per prodotto.

Con distanza massima di 0,32 pixel, il controllo copre 209.505 corrispondenze in 58 riquadri. La correlazione mediana fra associazioni è 0,249 per DRZ e 0,238 per DRC. Riducendo la distanza a 0,20 pixel, con 76.291 corrispondenze in 51 riquadri, le mediane diventano 0,233 e 0,221. Il controllo con permutazione spaziale rimane sotto 0,003 in valore assoluto. Con la soglia di 0,32 pixel, la covarianza dei vicini misurata fra associazioni è compresa tra circa il 40% e il 52% di quella misurata all'interno delle associazioni, usando gli stessi campioni appaiati.

Il fondo residuo contiene una componente condivisa fra associazioni. Il confronto non separa struttura celeste, errori di calibrazione comuni e altre cause condivise. Il rapporto osservato non è una correzione universale da sottrarre alla varianza dei mosaici.

[Riscontro e impronte dell’archivio](NGC288-covarianza-incrociata-riscontro.json)

## Ripetibilità fotometrica fra i mosaici di NGC 288

Per 95 sorgenti Gaia isolate secondo il catalogo e misurabili in entrambe le associazioni, confrontiamo i flussi DRZ e DRC con raggi da 6 e 12 pixel e due anelli di fondo. I prodotti di ogni associazione condividono la maschera dell’apertura. Centriamo ciascuna apertura sulle coordinate Gaia all’epoca della posa e calcoliamo le aree frazionarie senza interpolare SCI. Per ciascuna combinazione, 93 sorgenti su 95 differiscono al massimo del 5% fra associazioni. Il 90° percentile dello scarto assoluto va da 1,56% a 1,77%. In ciascuna associazione, la differenza mediana DRC meno DRZ va da +0,20% a +0,33%.

Tre sorgenti superano il 5% in almeno una combinazione. Il riscontro sulle dieci singole pose FLC mantiene i criteri di qualità del rivelatore e documenta gli scarti per raggio e fondo. Per la sorgente con scarto intorno al −11,8% nei mosaici, passa tutti i criteri una sola posa per associazione. Questo campione è insufficiente per attribuire lo scarto a variabilità stellare o per usare il confronto come calibrazione assoluta.

[Riscontri e impronte degli archivi](NGC288-ripetibilita-fotometrica-mosaici-riscontro.json)

## Replay AstroDrizzle delle maschere FLT

Su DSG‑Shared, AstroDrizzle 3.11.0 ha rigenerato le dieci maschere dei cinque FLT dell’associazione j9l9ab010 a partire dai WCS pubblicati. Il confronto copre 83.886.080 pixel rivelatore. Tutti i 296.406 pixel marcati con il bit DQ 4096 e tutti i pixel non marcati coincidono con MAST. Gli altri bit DQ non sono cambiati nel replay. Per il FLT della posa breve j9l9abyoq, applicando le due maschere rigenerate al prodotto CALACS in memoria, coincidono tutti i campioni DQ.

Il replay riproduce le maschere di questa associazione a partire dai prodotti FLT e dai loro WCS d’archivio. L’intera pipeline storica e la provenienza del suo binario restano fuori da questo riscontro.

## Coppie a flusso noto su fondo reale

In 55 riquadri di fondo DRC delle due associazioni, iniettiamo coppie gaussiane e Moffat con centri e flussi noti. Per le coppie Moffat con rapporto 0,5 e intensità primaria pari a 150 volte la dispersione robusta locale del singolo pixel, a due pixel di separazione il fit con il profilo corretto recupera entrambi i flussi entro il 10% in 141 prove su 220. Il fit gaussiano fisso riesce in 0 su 220 e le piccole aperture in 2 su 220. A quattro pixel, i conteggi sono rispettivamente 139, 0 e 0 su 220.

Le stime usano centri forniti e il caso con profilo corretto conosce la forma iniettata. Le prove riusano lo stesso fondo a fasi e orientamenti diversi e non aggiungono rumore di conteggio al segnale sintetico. La misura verifica il recupero dei flussi nel banco controllato. I risultati restano aperti per coppie astronomiche osservate e individuazione automatica.

[Riscontri e impronte degli archivi](NGC288-maschere-flt-e-coppie-riscontro.json)

### Confronto del mosaico DRZ riprodotto

Abbiamo estratto il DRZ dal disco del replay completato, collegato in sola lettura. Il suo SHA‑256 è identico prima e dopo l’estrazione. Il mosaico riprodotto e il prodotto MAST hanno dimensioni 4.490 × 4.442 e la griglia coincide entro 1,4 × 10⁻⁹ pixel nei 25 punti verificati. Tutti i 19.944.580 campioni CTX coincidono, così come il supporto dei 18.561.631 pixel con WHT positivo.

SCI differisce in 458 campioni finiti, con scarto massimo di 1,91 × 10⁻⁶ elettroni/s. WHT differisce in 144 campioni, con scarto massimo di 6,10 × 10⁻⁵. Lo scarto WHT è di uno o due passi binary32. Su 103 sorgenti Gaia misurabili in questa associazione, la differenza di flusso non supera l’8,0 × 10⁻¹⁰% in 412 misure di apertura. Il confronto verifica la riproducibilità numerica su questa associazione usando i FLT e i WCS pubblicati.

[Riscontri e impronte degli archivi](NGC288-mosaico-flt-riprodotto-riscontro.json)

## Confronto della scala fotometrica F606W con Gaia

Per 43 delle 95 sorgenti della coorte appaiata, Gaia DR3 GSPC restituisce un flusso sintetico ACS/WFC F606W con flag di validazione 1. Per le altre 52 sorgenti, la query fissata non restituisce una riga. Convertiamo il flusso Gaia in tasso atteso tramite il PHOTFLAM SCI di ciascun mosaico a 0,05 arcsec/pixel. [Catalogo Gaia DR3 GSPC](https://gaia.aip.de/metadata/gaiadr3/synthetic_photometry_gspc/)

Per l’apertura di 6 pixel, la correzione tabulata di energia racchiusa è 0,883. Il rapporto mediano HST/Gaia corretto varia fra 0,961 e 0,967 secondo prodotto, associazione e annulus. Per ciascuna combinazione, fra 27 e 30 sorgenti su 43 rientrano nel 5%. A 12 pixel, il fattore nominale è delimitato dai valori tabulati a 10 e 20 pixel. Il rapporto mediano varia fra circa 0,947 e 0,985 lungo gli estremi di questo intervallo.

Gli anelli di fondo nei mosaici sono più vicini alla sorgente dell’annulus usato per la calibrazione ACS. La correzione nominale non isola l’effetto delle ali della PSF sottratte con il fondo locale. La selezione Gaia, la dipendenza dal colore e la differenza di epoca restano parte del confronto. Il risultato è un controllo fra cataloghi dello stesso filtro e non costituisce una calibrazione assoluta indipendente. [STScI ACS ISR 2020‑08, tabella 3](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/acs/documentation/instrument-science-reports-isrs/_documents/isr2008.pdf#page=10)

[Riscontro e impronte dell’archivio](NGC288-gaia-f606w-mosaici-riscontro.json)

### Sensibilità all’anello di fondo

Sulle stesse 43 sorgenti Gaia abbiamo mantenuto identiche le aperture, passando dall’annulus locale di 16–22 pixel a quello di 120–160 pixel. Nell’anello esterno escludiamo le zone attorno ai vicini Gaia noti e i valori anomali. Stimiamo il fondo sia come costante sia come piano.

Per il raggio di 6 pixel, il fondo lontano aumenta il flusso mediano di 0,17–0,19%, considerando i due modelli e i quattro mosaici. Per il raggio di 12 pixel, l’aumento è di 0,63–0,72%. Con il raggio di 6 pixel e la correzione nominale ACS, il rapporto mediano HST/Gaia resta fra 0,964 e 0,968. Il cambio di annulus spiega solo una parte dello scarto osservato. Rimane da calibrare la risposta d’apertura sul singolo mosaico e verificare la dipendenza dalla selezione delle sorgenti e dal colore. [STScI ACS ISR 2020‑08](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/acs/documentation/instrument-science-reports-isrs/_documents/isr2008.pdf#page=10)

[Riscontro e impronte dell’archivio](NGC288-gaia-f606w-fondo-ampio-riscontro.json)

### Curva di crescita nei mosaici F606W

Abbiamo misurato aperture di 6, 12, 20 e 40 pixel mantenendo il fondo dall’annulus esterno. Per ogni confronto usiamo le stesse sorgenti in tutti e quattro i mosaici e applichiamo una distanza minima dal vicino Gaia pari al raggio maggiore più 4 pixel.

Sulle 37 sorgenti del campione da 20 pixel, il rapporto di flusso mediano misurato fra 6 e 20 pixel è 0,920–0,924. Le frazioni di energia racchiusa tabulate prevedono 0,933. Dopo la correzione nominale a 20 pixel, il rapporto mediano HST/Gaia è 0,997–1,000. Sulle 19 sorgenti ammesse anche a 40 pixel, passando da 20 a 40 pixel il flusso corretto cresce del 3,16–3,31% come mediana delle differenze appaiate.

L’accordo mediano a 20 pixel dipende dalla selezione, dal raggio e dalla stima del fondo. La crescita a 40 pixel indica che la stima non ha raggiunto un plateau stabile in questo campo. L’origine dell’eccesso nell’apertura maggiore resta da verificare. [STScI ACS ISR 2020‑08](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/acs/documentation/instrument-science-reports-isrs/_documents/isr2008.pdf#page=10)

[Riscontro e impronte dell’archivio](NGC288-gaia-f606w-curva-crescita-riscontro.json)

### Sensibilità a colore e magnitudine Gaia

Usiamo un solo residuo per sorgente, pari alla mediana dei quattro mosaici, e stimiamo insieme le dipendenze da BP−RP e G. Il campione copre BP−RP da −0,14 a 0,99 mag e G da 16,54 a 17,65 mag. Gli intervalli bootstrap al 95% includono zero per entrambi i coefficienti, sia a 6 pixel (43 sorgenti) sia a 20 pixel (37 sorgenti). Per esempio, a 6 pixel l’intervallo per il colore è da −4,20 a +9,51 punti percentuali per magnitudine e quello per G va da −5,48 a +5,09.

Il residuo mediano per sorgente resta −3,49% a 6 pixel e −0,40% a 20 pixel. L’ampiezza degli intervalli lascia indeterminata una correzione di colore o magnitudine. Tutte le 43 sorgenti hanno flag Gaia di variabilità `NOT_AVAILABLE`, che lascia aperta la variabilità individuale. [Documentazione Gaia DR3 sulla variabilità](https://gea.esac.esa.int/archive/documentation/GDR3/Data_analysis/chap_cu7var/sec_cu7var_intro/ssec_cu7var_dataproducts.html)

[Riscontro e impronte dell’archivio](NGC288-gaia-f606w-colore-riscontro.json)

### Seconda associazione FLT di NGC 288

La replica offline dell’associazione `j9l9ad010` con AstroDrizzle 3.11.0 riproduce le dieci maschere del bit 4096 su cinque esposizioni ACS e due chip per esposizione. Coincidono tutti gli 83.886.080 pixel confrontati, inclusi i 434.847 marcati. L’applicazione delle maschere conserva gli altri bit DQ. Il disco della replica e il pacchetto di verifica sono conservati con SHA‑256 verificato su due volumi fisici. Il confronto del mosaico DRZ per questa seconda associazione è ancora aperto.

[Riscontro delle maschere e impronte degli archivi](NGC288-replica-flt-j9l9ad010-riscontro.json)

### Ricorrenza del bit 4096 nelle coordinate del rivelatore

Nelle due associazioni NGC 288, 1.797 posizioni dei due chip sono marcate in almeno tre delle cinque esposizioni di ciascuna visita. Fra queste posizioni, 1.706 (94,94%) portano anche il bit ACS 16 in almeno una delle dieci esposizioni. In 1.716 posizioni è presente almeno uno stesso bit diverso da 4096 in tutte e dieci le esposizioni.

Il controllo confronta i flag conservati nei FLT pubblici in coordinate del rivelatore. La marcatura ricorrente è fortemente associata ai pixel già classificati come caldi nelle immagini. La sovrapposizione non attribuisce una causa a ogni singolo flag e non costituisce un nuovo catalogo indipendente dei difetti.

[Riscontri e impronte degli archivi](NGC288-ricorrenza-flag-dq-riscontro.json) · [Definizioni dei flag DQ ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions)

### Confronto DRZ e fotometria sulla seconda associazione

Sul mosaico `j9l9ad010`, l’estrazione in sola lettura ha lasciato invariato il disco del replay. La griglia coincide entro 1,35 × 10⁻⁹ pixel nei 25 punti controllati. Coincidono tutti i 19.944.580 campioni CTX e il supporto dei 18.560.470 pixel con WHT positivo. SCI presenta 514 differenze con scarto massimo di 7,63 × 10⁻⁶ elettroni/s. WHT presenta 144 differenze, ciascuna di uno o due passi binary32.

Il controllo di 412 misure di apertura su 103 sorgenti Gaia non rileva differenze nei flussi calcolati. Il riscontro riguarda la riproducibilità numerica su questa seconda associazione e sulle aperture selezionate. La calibrazione assoluta del flusso resta aperta.

[Riscontri e impronte degli archivi](NGC288-replica-mosaico-j9l9ad010-riscontro.json)

### Controlli PSF sui pixel nativi ACS/WFC e DECam

Su 20 ritagli delle pose ACS/WFC F606W di NGC 288, due ritagli hanno larghezze sotto 2 pixel in tutti i fit analitici a profilo gaussiano e Moffat. Nessuna sorgente soddisfa il criterio in entrambe le pose. Il modello ePSF ufficiale ACS/WFC SM3, interpolato per posizione nel proprio chip, produce un residuo ponderato più basso di entrambi i modelli analitici in tutti i 40 confronti sui pixel esclusi dal fit. Il risultato riguarda i ritagli selezionati. La larghezza del modello empirico e la ripetibilità del criterio sotto 2 pixel restano da verificare separatamente.

Il controllo separato su 31 stelle DECam ricampiona per stella, tenendo fisse tre visite per ciascuno dei due campi. Per l’estensione ellittica rispetto al fit circolare, gli intervalli bootstrap al 95% includono zero sia sui ritagli interi sia sulle ali. Le larghezze circolari stimate sono tutte superiori a 2 pixel.

[Riscontri e impronte degli archivi](NGC288-DECam-PSF-riscontro.json) · [Libreria PSF ACS/WFC di STScI](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/psf)

### Larghezza ePSF sotto 2 pixel nelle due pose ACS

Nelle 20 posizioni campionate, le corde a metà altezza del modello ePSF SM3 fisso sono comprese fra 1,46 e 1,65 pixel. In seguito abbiamo stimato una sola dilatazione isotropa per ogni fit, usando separatamente i pixel di apprendimento di ciascuna posa e partendo dalla stessa forma empirica. Le corde massime così stimate sono comprese fra 1,50 e 1,66 pixel e restano sotto 2 pixel per tutte e dieci le stelle in entrambe le pose.

La dilatazione riduce il residuo in 12 verifiche su 40, con uno scarto mediano del residuo ponderato di +0,011 rispetto al modello empirico fisso. I risultati ripetono il criterio sotto 2 pixel entro questo modello. La forma ePSF è condivisa e i due fit non costituiscono calibrazioni indipendenti della forma strumentale.

[Riscontri e impronte degli archivi](NGC288-ePSF-larghezza-per-posa-riscontro.json)

### Sensibilità alla risposta F606W

Sulla curva pubblica SVO ACS/WFC F606W abbiamo applicato perturbazioni controllate. Con spettri sintetici e normalizzazione a un riferimento da 6.000 K, uno spostamento di ±30 Å produce variazioni relative fino all’1,29%. Ripetendo il calcolo su 43 spettri Gaia XP distribuiti da GAVO e normalizzando alla mediana del campione, la variazione massima è dell’1,27%. Un’inclinazione del 3% ogni 1.000 Å produce fino allo 0,57% sul campione osservato. Una variazione uniforme del 3% si annulla nella normalizzazione.

Nel confronto con i residui fotometrici dei mosaici, il 90° percentile dello scarto logaritmico a raggio 20 pixel scende al massimo di 0,34 punti percentuali, da 6,64 a 6,30, sulle 37 sorgenti misurabili a quel raggio. A raggio 6 pixel non si osserva un miglioramento sulle 43 sorgenti. Le perturbazioni sono ipotesi di stress del modello. Il calcolo lascia aperta la calibrazione del flusso assoluto e non stima una correzione della risposta per le due visite.

[Riscontri e impronte degli archivi](NGC288-F606W-passabanda-riscontro.json) · [Risposta SVO ACS/WFC F606W](https://svo2.cab.inta-csic.es/theory/fps/fps.php?ID=HST%2FACS_WFC.F606W) · [Spettri Gaia XP di GAVO](https://dc.zah.uni-heidelberg.de/tableinfo/gdr3spec.spectra)

### Rumore del fondo al variare della copertura

Le due associazioni NGC 288 includono ciascuna una posa da 10 s e quattro da 130 s. Abbiamo ricavato il tempo cumulativo dai contributi identificati nella mappa CTX e confrontato nella stessa finestra zone da 400 s e da 530 s. In 214–245 finestre per prodotto, il rapporto mediano della varianza robusta è 1,25–1,30 nei quattro mosaici DRZ e DRC. Il rapporto 530/400, atteso per una varianza inversamente proporzionale al tempo, è 1,325. Il rapporto mediano dei pesi WHT è circa 0,755.

La classe da 520 s, priva della sola posa breve, non ha finestre che soddisfano la soglia fissata di 128 pixel per ciascuna classe confrontata. Le zone misurate condividono finestre di cielo, ma occupano posizioni diverse. I tempi ricavati da CTX indicano la durata delle pose contribuenti. I pesi effettivi restano quelli del prodotto drizzle.

[Riscontro e impronte dell’archivio](NGC288-rumore-copertura-variabile-riscontro.json) · [Documentazione DrizzlePac su WHT e CTX](https://www.stsci.edu/scientific-community/software/drizzlepac/frequently-asked-questions)

Nel confronto sullo stesso supporto abbiamo tenuto soltanto i pixel validi in entrambi i mosaici, con lo stesso insieme di esposizioni contribuenti. Abbiamo escluso le sorgenti rilevate in almeno uno dei due prodotti e stimato il fondo sugli stessi pixel in ogni riquadro. A 400 s rispetto a 530 s, il rapporto mediano della varianza robusta è 1,300 in DRZ e 1,298 in DRC nella prima visita (214 riquadri). Nella seconda visita è 1,263 e 1,262 (233 riquadri). Nessun riquadro a 520 s soddisfa la stessa soglia. Il controllo riguarda due visite dello stesso campo e lascia aperta la calibrazione del rumore assoluto. [Riscontro con supporto comune](NGC288-rumore-copertura-supporto-comune-riscontro.json)

Sui riquadri appaiati, la mediana della variazione DRC rispetto a DRZ del rapporto di varianza 400 s/530 s è +0,28% in entrambe le visite. Il 90° percentile dello scarto assoluto dello stesso rapporto è 9,5% nella prima visita e 11,6% nella seconda. Per il corrispondente rapporto dei pesi WHT è inferiore a 0,005% in entrambe. Il risultato descrive la variabilità locale nei riquadri del campo e non è un intervallo d'incertezza su riquadri indipendenti. [Confronto locale DRZ/DRC](NGC288-rumore-copertura-confronto-locale-riscontro.json)

## Sorgente puntiforme sovrapposta a emissione estesa

Su 55 riquadri di fondo DRC di NGC 288, abbiamo iniettato una componente estesa gaussiana o esponenziale e una sorgente puntiforme Moffat a distanza di 0, 2 o 4 pixel. Su 1.320 combinazioni per metodo, il flusso puntiforme è recuperato entro il 10% in 103 casi con il solo fit puntiforme, in 345 con un profilo esteso errato e in 726 con quello noto dalla simulazione. Nei controlli con sorgente puntiforme assente, le stime superano la soglia diagnostica di 7,5 unità di dispersione del singolo pixel rispettivamente in 1.212, 674 e 336 casi su 1.320.

Le combinazioni riusano i medesimi fondi. I centri e le larghezze sono forniti al fit e il segnale iniettato è privo di rumore di conteggio aggiuntivo. La soglia diagnostica è espressa in unità di fondo, senza una calibrazione di significatività. Restano da verificare il recupero su sorgenti osservate e il comportamento nella prova nativa.

[Misure per riquadro e impronte](NGC288-sovrapposizione-estesa-riscontro.json)

## Pose brevi e lunghe con saturazione locale in NGC 288

Abbiamo confrontato i FLT F606W da 10 s e 130 s delle due visite. Per le aperture di raggio 14 pixel, i confronti con supporto comune di almeno il 95% producono 198 misure su 400 tentativi. Tra queste, 106 misure su 42 sorgenti Gaia distinte contengono pixel con bit DQ 256 nella posa lunga e hanno il nucleo pulito nella posa breve. Il rapporto di flusso, diviso per il rapporto delle durate, ha mediana 1,010 nella prima visita e 1,008 nella seconda. In 103 delle 106 misure lo scarto è entro il 5%. Gli estremi sono 0,839 e 1,073.

Il controllo più restrittivo, che richiede aperture intere senza altri flag, lascia cinque misure a 10 pixel e zero a 14 pixel. Nelle misure ammesse con supporto comune la posa lunga ha al massimo cinque pixel saturi nell'apertura e la scia identificata rimane già nel disco. Il confronto verifica la fotometria relativa in queste condizioni. Restano da verificare le scie estese, i casi scartati per flag o copertura e la prova PixInsight.

[Definizioni dei flag DQ ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions) · [Misure e cause di esclusione](NGC288-coppie-sature-riscontro.json)

## Effetto della posizione sul modello ePSF in NGC 288

Per le stesse dieci sorgenti Gaia in due pose F606W, abbiamo confrontato il modello ePSF alla posizione della sorgente con il modello al centro del medesimo chip e quello alla posizione riflessa. In ogni confronto abbiamo ristimato solo centro, ampiezza e fondo sui pixel di addestramento. L'errore è misurato sui pixel tenuti da parte.

Il modello alla posizione della sorgente ottiene un errore inferiore per tutte le dieci sorgenti in ciascuna visita, rispetto a entrambi i controlli. Rispetto al centro del chip, la riduzione mediana dell'RMS pesato per sorgente è 0,569 nella prima visita e 0,600 nella seconda. Il confronto riguarda un solo filtro, due pose e le stesse dieci sorgenti. La dipendenza cromatica, la trasferibilità ad altri campi e la prova PixInsight restano da verificare.

[Misure per sorgente e per posa](NGC288-ePSF-campo-riscontro.json)

## Filamenti deboli e componenti diffuse

Su 55 riquadri di fondo DRC di NGC 288 abbiamo iniettato segnali analitici a tre livelli e due orientamenti. A un picco di 0,75 volte la dispersione robusta locale del singolo pixel, la frazione mediana di flusso recuperato per i filamenti è pari al 70,9–71,5% dopo sottrazione di un piano e al 42,5–43,6% dopo sottrazione di una quadratica. La componente ampia conserva circa l'1% del flusso integrato con il piano e presenta un residuo integrato negativo con la quadratica.

Per la componente ampia, il punteggio calcolato sulla forma nota supera la soglia empirica ricavata dall'altra visita in 46 su 52 e 47 su 58 combinazioni con il piano. I corrispondenti controlli senza iniezione superano la soglia in 2 e 5 casi. Il punteggio può quindi superare la soglia anche quando quasi tutto il flusso integrato è stato sottratto. I due orientamenti riusano lo stesso fondo e i centri sono noti. Il risultato non stima la significatività di una rilevazione alla cieca né il comportamento del processo nativo MGC.

[Misure per riquadro, controlli senza iniezione e soglie trasferite](NGC288-filamenti-deboli-riscontro.json)
