# BKL-051 e BKL-046 · Risultati dal 18 dicembre 2026 al 2 gennaio 2027

**BKL-051 ha completato più cicli tecnici F06 con rilascio ordinario R4.** Entrambe le milestone restano in validazione. Il [file di conoscenza incrementale](evidence/BKL046-051-knowledge-20261218.json) contiene i risultati aggregati e i limiti di utilizzo. Il [rapporto precedente](BKL-046-051-RILASCIO-DSG-SHARED-2026-12-17.md) documenta le prove preliminari.

## 2 gennaio 2027 · Forma stellare e sensibilità su M27

**BKL-051.** Sul Celestron C8 con QHY695A il recupero dei segnali simulati dipende dalla forma stellare. Sulle stesse 1.350 posizioni il metodo originale recupera 1.281 sorgenti intense con la gaussiana e 245 con i profili empirici a flusso equivalente. Per costruire i profili abbiamo ricentrato e combinato ritagli di stelle delle due pose tarde. I livelli 200 e 800 indicano il picco gaussiano equivalente in DN normalizzati. Non abbiamo aggiunto rumore alle iniezioni.

Abbiamo verificato 64 LIGHT L-Pro monocromatiche da 600 s in due serie con istanti DATE-OBS, file e contenuti dei pixel distinti. Ogni quartetto confronta due pose tarde con due precedenti. La tabella riporta i riscontri celesti con profili empirici, punteggio sopra 3 e massimo entro un pixel nativo in ciascuna differenza e nella media.

| Serie | Quartetti utilizzabili | Posizioni per livello | Finestra e sigma in pixel | Livello 200 | Livello 800 |
|---|---:|---:|---|---:|---:|
| Prima | 6/8 | 1.350 | 29×29, 1,5 | 1 | 245 |
| Prima | 6/8 | 1.350 | 49×49, 1,5 | 0 | 529 |
| Prima | 6/8 | 1.350 | 49×49, 2,5 | 8 | 625 |
| Seconda | 3/8 | 675 | 29×29, 1,5 | 0 | 173 |
| Seconda | 3/8 | 675 | 49×49, 1,5 | 2 | 352 |
| Seconda | 3/8 | 675 | 49×49, 2,5 | 1 | 392 |

La finestra più ampia cambia anche il nucleo e il campionamento del fondo. Con i vincoli in tabella nessun controllo fisso o senza iniezione passa. Togliendo il vincolo geometrico, a sigma 2,5 passano 215 controlli fissi intensi nella seconda serie. **La sensibilità ai segnali deboli resta insufficiente.** Le posizioni sono imposte e la simulazione riusa le trasformazioni della misura. Non si può stimare il tasso di falsi positivi in una ricerca libera.

**BKL-046.** In sette quartetti ci sono meno di 20 ritagli idonei in una o entrambe le pose tarde. Nella seconda serie, su 1.897 ritagli dei cinque quartetti esclusi arrivati al controllo finale, 1.892 falliscono soltanto per eccesso di segnale esterno. Il [modulo dei momenti stellari](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/9c7db0754cbf4242c20147dc7f53ee45683b5e0d/tools/scientific_transients/stellar_moments.py) misura l’allungamento senza usare le trasformazioni tra pose. Il chiamante verifica isolamento e maschere. Occorrono dieci misure per quadrante. Nei gruppi esclusi le mediane del modulo del quadrupolo normalizzato vanno da 0,411 a 0,843 su 66/80 quadranti valutabili. Negli altri tre gruppi vanno da 0,173 a 0,358 su 48/48. Questa differenza descrive il campione e non identifica la causa fisica.

**Confronto sul Quattro con ATR294C.** Su altre 32 pose di NGC 281 il vincolo entro un pixel aggregato lascia passare 19 controlli fissi intensi su 1.578 con iniezioni gaussiane. Entro sei pixel di spostamento previsto, il confronto fra le due posizioni favorisce il sensore in tutti e 19. Con profili empirici, sulle 811 posizioni vicine, la preferenza stretta per il cielo conserva 259/270 riscontri deboli e 734/734 intensi già selezionati. Le due sottrazioni condividono l’ultima posa.

**Evidenze.** ATR1374–1376 riguardano il Quattro. M271377–1379 e M271381–1385 documentano registrazione e simulazioni sul C8. M271380 si è fermato per insufficienza di ritagli. M271381 ha registrato le esclusioni mantenendo il minimo di 20. M271386–1388 documentano forma e riproduzione di 10.532 misure. ARB e RQ favorevoli alla diagnostica offline. Restano aperti il confronto con un riferimento astrometrico indipendente, il pilota EAGLE e la validazione scientifica. Nessuna accettazione S1 o nuova ammissione R4.

## 2 gennaio 2027 · Quanto costa restringere la posizione del picco

**BKL-051.** Su NGC 281, richiedere un massimo entro un pixel aggregato ha escluso i tre riscontri osservati con sorgenti simulate fisse sul sensore al livello 800. Ha escluso anche 134 dei 582 riscontri celesti al livello 200. Per questo il modulo [forced_profile.py](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/bd3177ad290fb4c5e447c4650ce36dc774a8be2a/tools/scientific_transients/forced_profile.py) restituisce misure e segnala le parità. Non scarta automaticamente i candidati.

Otto quartetti disgiunti di pose grezze da 600 s condividono campo e riferimenti di registrazione. Dopo aggregazione 2×2 e normalizzazione abbiamo simulato una sorgente gaussiana per volta nelle due pose tarde, senza rumore aggiunto. I livelli indicano il picco in DN normalizzati. Su una griglia prestabilita abbiamo confrontato ciascuna posa tarda con entrambe le precedenti e misurato anche la media delle quattro differenze. Il punteggio centrale deve superare 3 in tutte e cinque le misure. La scala deriva dalla deviazione assoluta mediana locale. Il controllo aggiuntivo richiede che il massimo in una finestra 7×7 disti al più un pixel aggregato dal centro in ciascuna misura.

| Scenario | Extreme, su 800 | UHC, su 706 | Totale su 1.506 |
|---|---:|---:|---:|
| Senza iniezione | 0 → 0 | 1 → 0 | 1 → 0 |
| Cielo 200 | 400 → 323 | 182 → 125 | 582 → 448 |
| Sensore 200 | 0 → 0 | 1 → 0 | 1 → 0 |
| Cielo 800 | 800 → 791 | 702 → 664 | 1.502 → 1.455 |
| Sensore 800 | 0 → 0 | 3 → 0 | 3 → 0 |

La freccia indica il passaggio dal solo punteggio al controllo aggiuntivo. Uno dei tre siti UHC risponde già senza iniezione. Sono confronti correlati a posizioni note. La scelta del raggio è successiva all’esame dei dati. Serve una verifica indipendente prima di usarlo in una ricerca libera. Nessuna accettazione S1.

**BKL-046.** Nelle pose con separazione sufficiente abbiamo confrontato il contrasto alle coordinate della mappa del sensore con quello alle coordinate che seguono il cielo, conservando la parità CFA. La mediana per posa delle differenze è positiva nelle 35 pose Extreme valutabili (516–574 DN) e nelle 135 UHC (493–588 DN). Questo risultato orienta il controllo dei difetti prima della sottrazione. Non dimostra che la mappa sia trasferibile ad altri sensori o che una correzione migliori la fotometria.

**Tracciabilità.** ATR1357 documenta il confronto sensore-cielo, ATR1368 le iniezioni e ATR1371 gli scostamenti. Il replay ATR1372 ha riprodotto 37.650 misure con coordinate identiche e tolleranze assoluta e relativa di 10⁻¹⁰ sui punteggi. ARB e RQ favorevoli all’uso diagnostico offline. Le prove native richiedono l’ammissione R4.

## 2 gennaio 2027 · Persistenza sul sensore del Quattro

**BKL-051.** Una posizione ricorrente nelle coordinate del sensore merita un controllo prima di interpretare un candidato nel cielo. Il modulo offline [cfa_recurrence.py](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/3cc3f4a2addd5a69fbf846cc24ea8c5eaf552554/tools/scientific_transients/cfa_recurrence.py) richiede immagini grezze con lo stesso orientamento, sensore e binning. Chi lo usa verifica anche i filtri e la modalità di lettura. Non scarta candidati.

Su due LIGHT di LDN 1320 abbiamo ricostruito la sottrazione del dark e la divisione per il flat, stimando sulla prima posa un fattore per ciascuna delle quattro parità del mosaico. In entrambe le immagini calibrate 55.950 posizioni differiscono dalla previsione di oltre 1 DN in valore assoluto. Con traslazioni circolari orizzontali di ±16, ±32 e ±64 pixel ne coincidono 276–302. La cronologia registra la correzione cosmetica dei valori alti. La vicinanza alla mediana locale è compatibile con una sostituzione, senza identificarne la causa.

Abbiamo verificato altre 31 coppie originale-calibrata con gli stessi master di riferimento. Per posa ricorrono 55.888–55.921 posizioni della mappa e 81–82 scarti esterni. Le 12 pose LPRO restano distinte dalle 19 senza filtro dichiarato. Anche per queste ultime la cronologia indica il flat LPRO abilitato. Il percorso storico non dimostra né il filtro fisico né l'identità dei byte all'epoca. I 50 percorsi del master dark corrispondono ai dark con gain e offset discordanti descritti sotto.

Su NGC 281 abbiamo confrontato ogni pixel con la mediana degli otto vicini della stessa parità a passo due. Dopo aver escluso i bordi e i centri con controlli già segnalati restano 53.386 posizioni. Il criterio esplorativo richiede contrasto strettamente positivo in almeno 35 delle 38 pose Extreme e 124 delle 137 UHC.

| Posizione sulla riga | Ricorrenze |
| --- | ---: |
| Centro | 49.128 |
| Controllo a −64 pixel | 34 |
| Controllo a +64 pixel | 23 |

La rilettura delle 175 pose ha riprodotto tutti i 320.316 conteggi. Il confronto riguarda un altro campo sul medesimo sensore. Non misura la percentuale di falsi positivi astronomici e non vale come accettazione S1.

**BKL-046.** Nelle due pose iniziali abbiamo simulato sorgenti gaussiane senza rumore aggiunto e sostituzione locale sulla mappa fissa. Con σ di 0,85 pixel, fondo per parità e profilo esatto, omettere i pixel segnalati annulla per costruzione gli scarti oltre il 10% nei 2.045 casi mirati. Sulle immagini storiche la dispersione delle ampiezze senza iniezione, misurata come deviazione assoluta mediana, sale da 185,67 a 272,60 DN e da 131,02 a 202,70 DN. Con profilo più stretto del 15% restano 434 e 436 scarti oltre il 10% rispetto al modello senza sostituzione. Nessuna correzione automatica è qualificata.

### Primary2048 in replica

Per ciascuno dei due piani da 196 e 260 casi la replica Node ha respinto 11 anomalie iniziali, il riuso, 5 anomalie di avvio del calcolo e 11 modifiche tardive. Il caso positivo si arresta prima del calcolo. ARB e RQ hanno approvato la sola replica. I controlli sequenziali lasciano aperta la custodia continua della prenotazione. Servono ancora il passaggio autenticato al supervisore, la verifica nativa della compatibilità e una nuova ammissione R4 per ogni prova.

## 2 gennaio 2027 · Quattro 200P e ATR294C su LDN 1320

Le 183 intestazioni LIGHT storiche confermano focale 760 mm, pixel da 4,63 µm, binning 1×1 e matrice RGGB. Le pose da 600 s riportano gain 910 e offset 99 in Low Conversion Gain. Questi valori provengono dalle pose stesse. Per 164 immagini la scheda FITS FILTER e la proprietà XISF Instrument:Filter:Name concordano su LPRO. Entrambe mancano in 19 immagini, 9 del 14 luglio e 10 del 15 luglio 2026 in UTC. BKL-051 deve tenerle separate fino alla conferma del filtro. Il campione S1 resta distinto.

Tra le 97 intestazioni di calibrazione, i 50 dark da 600 s e i 27 bias riportano gain 100 e offset 121. BKL-046 deve escludere l'abbinamento automatico di questi dark alle LIGHT. Servono dark compatibili o una correzione alternativa validata. Nel primo controllo abbiamo verificato i file completi solo per i 10 flat e i 10 dark da 1,05316 s. La verifica delle intestazioni e delle impronte non misura la qualità della calibrazione.

## 2 gennaio 2027 · Difetti compatti e ingressi Primary2048

### BKL-051 · Quando la forma cambia la classificazione

La [PR #1462](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1462) introduce quattro margini diagnostici su ritagli originali 9×9. Un margine positivo favorisce la forma stellare. Il confronto semplice usa impulsi, quadrati, croci e blocchi. Le due varianti successive aggiungono profili troncati a 3×3 con sigma 0,65 e 0,90 pixel, cumulativamente. La quarta ammette anche stelle al 90% della larghezza di riferimento. Le somme usano unità del sensore al quadrato senza pesi per il rumore. Il chiamante deve verificare allineamento, maschere, saturazione e comparabilità dei flussi.

Sul campo ZTF 382 abbiamo fissato 549 posizioni con margine semplice iniziale non positivo in ciascuna coppia di pose verdi. Ogni cella indica quante posizioni favoriscono la forma stellare dopo l’iniezione, prima su due pose del 30 marzo 2018 e poi su tutte e quattro includendo il 3 aprile. Le due colonne temporali riutilizzano la prima notte.

| Segnale simulato | Semplice | + 0,65 | + 0,90 | + stelle strette |
| --- | ---: | ---: | ---: | ---: |
| Difetto compatto sigma 0,85, livello 20 | 548 / 0 | 514 / 0 | 0 / 0 | 57 / 0 |
| Stella gaussiana, livello 5 | 457 / 463 | 305 / 370 | 208 / 322 | 265 / 376 |
| Stella larga l’85% del riferimento, livello 5 | 477 / 489 | 194 / 346 | 104 / 303 | 172 / 381 |

Il flusso aggiunto equivale al livello moltiplicato per il rumore robusto dell’immagine e diviso per la norma L2 del profilo gaussiano di riferimento a flusso unitario. Solo la sorgente aggiunta riceve rumore di Poisson. I livelli sono diversi tra difetti e stelle. Questi conteggi a posizione imposta non misurano i tassi di rilevamento sul cielo. La variante 0,90 elimina i 514 casi della prima notte ma perde anche stelle deboli. Nessun veto automatico.

Sul campo 331, i quattro margini aggregati sono positivi per 213/213 e 217/217 posizioni valide in due gruppi di quattro pose successive. Sono picchi luminosi ripetuti selezionati nella prima notte, con posizioni riutilizzate. Il confronto numerico del modulo con il calcolo sperimentale copre 1.320 ritagli campionati sui due campi. S1 resta separato.

### BKL-051 · Cadenza F06

In 60 intervalli su 70 la creazione XISF risulta successiva all’inizio della posa seguente. Per prevedere la cadenza abbiamo escluso il bias e stimato il tempo aggiuntivo dalla mediana delle mediane delle altre otto serie, a turno. In tutte le nove serie la durata nominale produce un errore assoluto mediano inferiore rispetto alla durata software ricostruita. La verifica fisica e UTC su EAGLE3 resta aperta.

### BKL-046 · Ingressi dei banchi 00 e 01

Nella sessione VM i 1.089 percorsi via H:, U: e UNC identificano gli stessi file. Controllati 784 e 1.040 riferimenti XDRZ. La conversione offline dei piani immagine Float64 da 2048×2048 pixel riproduce byte per byte i 26 Float32 previsti per ciascun banco. Per il banco 00 coincidono anche i 26 file grezzi storici e le rispettive impronte delle ricevute. Per il banco 01 rimangono le 26 letture native. I 196+260 casi richiedono ancora un launcher qualificato nella VM e nuove ammissioni R4.

## 2 gennaio 2027 · Orari F06 e sorgenti Primary2048

**BKL-051.** Il modulo nina_timing della PR #1459 riproduce il calcolo di riferimento su 80 XISF del C8 con QHY695A. Se DATE-AVG segue il [calcolo del punto medio di N.I.N.A.](https://github.com/isbeorn/nina/blob/2393eae581145ed5b8114bf07c48ca2580540fd5/NINA.Image/ImageData/ImageMetaData.cs#L156-L161), il doppio della differenza da DATE-OBS stima la durata software con un possibile tick aggiuntivo di 100 ns.

| Immagini | Durata nominale (s) | Durata software ricostruita (s, arrotondata) |
| ---: | ---: | ---: |
| 10 | 0,001 | 0,031940–0,270469 |
| 45 | 1,66636–2,80102 | 0,031677–0,469407 |
| 25 | 11,24528–27,33291 | 11,080349–27,115649 |

Per tutte le 45 immagini del gruppo intermedio la durata ricostruita è inferiore a mezzo secondo. Il [percorso QHY di riferimento](https://github.com/isbeorn/nina/blob/2393eae581145ed5b8114bf07c48ca2580540fd5/NINA.Equipment/Equipment/MyCamera/QHYCamera.cs#L1090-L1130) registra la fine prima del recupero del fotogramma. Restano da verificare su EAGLE3 il driver effettivo e la corrispondenza con l’esposizione fisica e UTC. Nessuna rettifica automatica dei tempi o accettazione S1.

**BKL-046.** Verificati i piani dei 196 casi residui del banco 00 e dei 260 del banco 01. Le 547 impronte per piano coprono 1.089 percorsi distinti, tutti conformi. Serve ancora qualificare i percorsi e il launcher nella VM e ottenere una nuova ammissione R4 per le prove native. Nessun caso eseguito in questo controllo.

## 2 gennaio 2027 · Stabilità dei flat F06 del C8

Abbiamo riletto 80 XISF distinti di dieci gruppi F06 e verificato le impronte delle 20 mappe archiviate. Per ogni pixel abbiamo ricalcolato la media e la varianza campionaria dai codici interi. Per la varianza abbiamo sommato i quadrati delle differenze fra coppie e diviso per n(n−1) e per 65535². I massimi scarti delle due mappe per gruppo coincidono con i verbali su 118.886.400 valori complessivi. È una verifica numerica offline delle prove precedenti.

Le intestazioni riportano Celestron C8 a 1.260 mm, camera 695A-M, binning 1×1, gain 15, offset 132 e temperatura impostata a −10 °C. Il confronto usa 40 flat del 22 marzo e 20 del 16 settembre 2026 in L-Pro, verde, blu e rosso. Restano separati dieci flat Hα e dieci bias di ottobre. Nel rosso i due intervalli di temperatura registrata coincidono a due decimali, da −10,00 a −9,96 °C. Cambia la posa da 15 a 11,24528 secondi. I campi di posizione del focheggiatore presenti a marzo mancano a settembre. La causa delle differenze resta aperta.

Su riquadri 16×16 normalizzati alla media del fotogramma, rimosso un piano, stimiamo la componente spaziale ripetibile tramite prodotti fra fotogrammi distinti entro data e fra date. Nel rosso la radice della stima è 0,1793%, tra 0,1792% e 0,1795% omettendo un flat alla volta. Sottraendo per sensibilità il bias medio per pixel aggregato sui riquadri del 14 ottobre scende a 0,1574%. Il bias tardivo non qualifica la calibrazione delle due date.

Per prevedere la differenza tra date escludiamo dal fit un quadrante e una posa per data, normalizzando ogni posa sugli altri tre quadranti. Nel rosso la superficie quadratica riduce l’errore quadratico medio rispetto al piano in 150/200 confronti grezzi e 47/200 con il bias tardivo. I quattro quadranti e le 50 coppie riutilizzano gli stessi dati. Nessuna correzione automatica, accettazione scientifica o estensione al secondo profilo.

## 2 gennaio 2027 · Quanto pesa la distanza temporale

**BKL-051.** La PR #1454 aggiunge extend_with_variance. Per ogni asse il fattore è la somma dei quadrati dei pesi di previsione. Con moto lineare ed errori indipendenti di pari varianza, indica quante volte la varianza di una misura entra nella posizione prevista. Esclude il rumore della misura successiva e gli errori del modello.

Su due tracce DECam del CCD 19 abbiamo usato quattro rilevazioni alla volta per prevedere le posizioni successive. Le 2.359 proiezioni riproducono gli esiti precedenti, 231 senza posizione di confronto. Tra le altre, lo scarto supera 2 secondi d’arco in 24/1.173 casi con fattore sopra uno e in 0/955 negli altri. Scartare il primo gruppo eliminerebbe anche 1.149 confronti entro il raggio.

Sul CCD 20 le due riduzioni usano gli stessi sei indici di catalogo nelle stesse esposizioni. Per le 22 previsioni da tre, quattro o cinque posizioni abbiamo mantenuto fissa l’effemeride di confronto a metà posa. Dopo la nuova stima dei centri delle tracce, la mediana dello scarto scende da 0,736 a 0,298 secondi d’arco e il massimo da 2,661 a 0,629. Scambiando le riduzioni per esposizione, 5 delle 32 assegnazioni distinte eguagliano o superano il guadagno sulla mediana e 6 quello sul massimo. Solo le prime cinque esposizioni entrano nelle previsioni come dati iniziali. Le combinazioni condividono misure e sono retrospettive. Questi conteggi non sono probabilità di identificazione o criteri di esclusione.

**BKL-046.** Sul CCD 36 abbiamo separato i residui fotometrici rispetto a Gaia G per quadrante escluso dalla calibrazione. Restano 16, 16, 13 e 16 stelle in Orione e 99, 98, 85 e 47 in M20. Su queste 390 stelle, la calibrazione locale riduce mediana e 95° percentile dello scarto assoluto rispetto al trasferimento dall’altro campo in 192/192 confronti (otto quadranti, dodici metodi e due gradi). Le stelle si ripetono tra metodi e il percentile nei piccoli gruppi risente di poche misure. La prova riguarda questi due campi di sviluppo. Nessuna accettazione scientifica o modifica dei profili operativi.

## 2 gennaio 2027 · Misurare la variazione tra date diverse

Nel campo ZTF 331 abbiamo escluso le tre posizioni già studiate e usato altre 47 posizioni con un vicino Gaia a più di 1 e fino a 2 secondi d’arco secondo la selezione iniziale. Delle 1.081 combinazioni con le 23 esposizioni, 47 sono escluse per geometria e 4 per la maschera. Per ciascun filtro prendiamo la prima esposizione di ogni data UTC e abbiniamo le date consecutive senza riuso, lasciando fuori l’eventuale ultima data spaiata.

| Filtro | Coppie | Posizioni complete | Solo bersaglio | Due sorgenti | Scelta comune | Scelte separate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| g | 4 | 41 | 9,93% | 13,40% | 10,36% | 14,64% |
| r | 3 | 38 | 10,65% | 10,96% | 9,16% | 14,67% |

Ogni valore misura lo scarto assoluto rispetto all’incremento iniettato nel bersaglio della seconda immagine, diviso per l’incremento nominale. Calcoliamo la mediana su 128 simulazioni di rumore di Poisson della sorgente, poi sulle coppie e infine sulle posizioni complete. Normalizziamo con MAGZP a 26 senza correzione di colore. Lo scarto include la possibile variabilità della scena reale.

La regola esplorativa usa due sorgenti quando il valore assoluto del flusso stimato della vicina supera tre volte il rumore stimato dal bordo e propagato nel fit. La scelta comune applica a entrambe le immagini la decisione presa sulla seconda. Le scelte separate ripetono la decisione su ciascuna immagine. Le scelte separate danno la mediana più alta in entrambi i filtri. Il minimo cambia con il filtro. Le posizioni appartengono allo stesso campo di sviluppo e condividono esposizioni. Nessuna regola adottata in produzione o accettazione S1.

## 2 gennaio 2027 · Separare una sorgente dalla stella vicina

### BKL-051 · Campo ZTF 331

Il 5 luglio 2018, due immagini rosse definiscono 856 posizioni. Su altre due esposizioni, verde e rossa, 764 controlli spostati di 16 pixel coincidono tra bande entro mezzo pixel. Tutti i 764 riferimenti originari hanno almeno una controparte Gaia DR3 entro 1″. Dei 51 controlli con forma stellare nelle quattro immagini, 47 non hanno Gaia entro 1″. Fra questi, due hanno una corrispondenza Pan-STARRS DR2 entro 1″ (catalogo medio con almeno tre rilevamenti o catalogo delle immagini combinate con rilevamento primario). Otto spostamenti di confronto danno da 0 a 5 coincidenze ciascuno, con denominatori da 49 a 51. Nessuna identificazione certa.

Su 23 esposizioni di altre nove date, tre dei 47 controlli superano in almeno sei date la soglia esplorativa di apertura 3×3. Il flusso netto è diviso per tre volte la dispersione robusta dei 72 pixel esterni (1,4826 × MAD), poi si prende la mediana per data e si confronta con 3. Questa scala non esprime una significatività statistica.

Con larghezza nominale e quattro gruppi di pixel esclusi a turno per parità di riga e colonna, la sola vicina Gaia predice meglio del solo candidato in 63/69 confronti. In 14/69 la coppia migliora la previsione rispetto alla sola vicina. Sono tre posizioni riutilizzate, senza conferma di transienti.

La [PR #1450](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1450) introduce la misura offline su 9×9 con piano di fondo e due gaussiane integrate sui pixel. Il confronto con i minimi quadrati su 207 configurazioni verifica il calcolo. Aggiungendo separatamente profili stellari empirici con rumore di Poisson sul solo segnale aggiunto, si confronta la variazione di flusso sul candidato rispetto al valore atteso, in percentuale del flusso nominale dell’iniezione. Il ritaglio conserva dal 94,88% al 100% del profilo prima del rumore. La mediana dell’errore assoluto passa dal 64% all’8,8% quando varia la vicina, ma dal 5,6% all’8,5% quando varia il candidato. Nessun veto automatico. S1 resta separato.

### BKL-046 · Finestre estese su M20

Fra le 495 finestre 9×9 pulite, una sola coppia rientra nei limiti del modulo. Una prova separata considera la vicina Gaia più prossima entro una larghezza a metà altezza. Sul CCD 36 risultano 22 coppie per M20 e nessuna per Orione. Per i moti propri mancanti si assume spostamento nullo.

Sulle stesse 22 coppie con maschere pulite fino a 25×25, si confrontano finestre di lato 17, 21 e 25 pixel. Si misura l’errore sui pixel esclusi a turno nel quadrato centrale 17×17. A larghezza nominale la coppia batte sia il modello singolo sia quello con vicina in posizione speculare in tutte le finestre per 15 coppie. Variando anche la larghezza del ±15% rimangono 10 coppie su 22. A larghezza nominale la variazione assoluta mediana del flusso del bersaglio rispetto al modello singolo è rispettivamente 1,04%, 2,02% e 2,74%. La variazione non dimostra maggiore accuratezza fotometrica. Nessuna finestra selezionata per la produzione.

## 2 gennaio 2027 · Quando il contrasto centrale può ingannare

### BKL-051 · M31

Il contrasto locale descritto sotto, sopra 0,25 in almeno uno dei quattro picchi associati, segnalerebbe 181/224 casi stellari simulati e 142/207 casi con impulsi. Ai livelli 3, 5 e 10 le segnalazioni sono rispettivamente 12/14, 62/78, 107/132 e 10/22, 45/69, 87/116. Usiamo il centro misurato prima del filtro di forma. La previsione non supera il fondo in 19/896 picchi stellari e 305/828 picchi impulsivi. Questi picchi restano indeterminati e non generano una segnalazione. I siti sono riutilizzati. Nessuno scarto automatico e nessun impiego di S1.

### BKL-046 · Orione e M20

Sul CCD 36, pesi tutti positivi e finiti coesistono con difetti DQ in 5 finestre 9×9 e 10 finestre 25×25 su 505 per formato. Conservare la maschera DQ anche quando i pesi sono validi.

Sulle 495 stelle con finestra 9×9 pulita, prevediamo il centro con metà della somma dei quattro vicini ortogonali meno un quarto della somma delle diagonali. Dividiamo lo scarto osservato meno previsto per la previsione sopra la mediana degli altri 80 pixel. Aggiungendo al centro 0, 0,5, 1 e 2 volte il suo eccesso originale sulla mediana degli 81 pixel, senza nuovo rumore, il contrasto supera 0,25 in 0/495, 495/495, 489/489 e 461/461 casi sotto saturazione. Per questi quattro fattori fino a 2× il modello stellare prevale sempre su quello impulsivo per ciascuna larghezza provata (σ di 0,8, 1,2, 1,6 e 2 pixel). A 4× il risultato cambia e dipende dalla larghezza. Qui l’impulso si sovrappone a una stella reale. A M31 le due famiglie sono simulate separatamente. Le percentuali non misurano la stessa prestazione.

## 2 gennaio 2027 · Artefatti e calibrazione dopo il controllo delle maschere

### BKL-051 · Forma del segnale prima della convoluzione

Il controllo sui pixel vicini nelle mappe filtrate conserva tutti i 208 impulsi ripetuti associati nel test centrato. La [PR #1444](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1444) confronta invece profili stellari e impulsi sui ritagli di 9 × 9 pixel prima della convoluzione, sottraendo un piano locale.

Su M31 abbiamo riutilizzato 150 posizioni a tre intensità per ciascuna famiglia. La ricerca entro tre pixel usa i picchi osservati, senza conoscere gli spostamenti subpixel simulati. Delle 450 iniezioni per famiglia, 224 profili stellari e 207 impulsi raggiungono il criterio di associazione a due bande prima del controllo morfologico.

| Posizioni provate per stella e impulso | Stelle conservate su 224 | Impulsi conservati su 207 |
| --- | ---: | ---: |
| Una e una | 217 | 24 |
| Una e nove | 195 | 0 |
| Nove e nove | 215 | 0 |

Nell’ultima variante 207 delle 215 associazioni stellari hanno tutti i picchi selezionati entro 1,5 pixel dalla posizione simulata. I confronti sono correlati e le varianti sono state sviluppate sugli stessi dati. Abbiamo usato il guadagno nominale e aggiunto rumore di Poisson alla sola sorgente. Nessuno scarto automatico. S1 resta sospeso.

### BKL-046 · Maschere DECam e confronto Gaia G

Per Orione e M20 abbiamo associato le maschere DQ delle esposizioni 728257 e 1292120, CCD 36, verificando identificativo di elaborazione, orario, geometria e coordinate WCS. In entrambi i FITS la cronologia di maskcosmics segnala una difficoltà nella stima del fondo. Una maschera senza segnalazioni non garantisce l’assenza di contaminazione.

Dei 505 ritagli, 495 hanno DQ nullo su 9 × 9 pixel. Stimando il centro con un modello quadratico sugli otto vicini, il residuo supera il 25% del picco previsto sopra il fondo in 0, 368 e 495 casi aggiungendo rispettivamente 0, 0,25 e 0,5 volte l’eccesso centrale originale. Soglia esplorativa, senza rumore aggiunto.

Per la fotometria abbiamo escluso 27 ritagli con segnalazioni su 25 × 25 pixel prima di ricalcolare i modelli. Restano 478 stelle prima delle ulteriori selezioni di colore. Sul supporto comune del confronto fra campi (61 stelle in Orione e 329 in M20) il modello locale migliora mediana e 95° percentile dei residui assoluti in tutti i 48 confronti. Sul supporto del confronto fra aperture (62 e 387 stelle), il raggio di 4 pixel minimizza la mediana in 7 confronti su 16 e il 95° percentile in 10 su 16, rispetto a 16 su 16 per il percentile nella precedente analisi su 473 stelle. Cambiano sia la stima dei modelli sia il campione valutato. Nessun raggio selezionato per la produzione.

## 1 gennaio 2027 · Controlli fuori bersaglio e trasferimento della calibrazione

### BKL-051 · M31

La [PR #1441](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1441) introduce coherent_pairs.balanced_peaks. Date due bande registrate sulla stessa griglia, il modulo trova una soluzione con il massimo numero comune di coppie senza riutilizzare esposizioni. Tutti i picchi interi selezionati distano al massimo un pixel l’uno dall’altro. Verificati 1.024 casi sintetici e 1.710 confronti alla soglia di due coppie per banda.

Nei 31 ritagli utilizzabili sui due bersagli, nessuna delle 899 posizioni entro tre pixel dal centro presenta un minimo negativo stretto nel vicinato di 9 × 9 pixel. Fuori bersaglio abbiamo escluso le finestre che intersecano quelle dei bersagli o dei riferimenti fotometrici. Delle 150 finestre di 15 × 15 pixel valide sulle 14 mappe utilizzabili per la nova, 134 sono valide anche su tutte le 17 mappe. Nessuna raggiunge la soglia congiunta, per entrambi i segni e per raggi di 1, 2 e 3 pixel. Le finestre condividono esposizioni e mancano etichette indipendenti. Il tasso di falsi positivi resta da misurare. S1 resta sospeso.

### BKL-046 · Orione e M20

Abbiamo trasferito la relazione di colore BP−RP tra campi, ricalibrando lo zero locale sui tre quadranti esclusi dalla valutazione. A parità di stelle e intervallo di colore, il modello locale riduce la mediana dei residui assoluti rispetto a Gaia G in 48 confronti su 48 e il 95° percentile in 36 su 48. In Orione il modello quadratico trasferito riduce invece il 95° percentile di 3,10–36,51 millesimi di magnitudine.

I confronti riusano 63 stelle in Orione e 345 in M20 per due gradi del polinomio e dodici configurazioni. Il risultato suggerisce di verificare la calibrazione su ciascun campo. Non stabilisce una calibrazione assoluta né un profilo di produzione. ARB e RQ hanno approvato la pubblicazione esplorativa di entrambi i controlli.

## 1 gennaio 2027 · Tracciabilità S1 e confronto con Gaia G

### BKL-051

La ricostruzione delle distribuzioni del 15 ottobre collega quattro aggiornamenti a tre immagini software distinte. Rimangono scoperti 3.891.569 secondi (circa 45 giorni) nella cronologia delle operazioni sugli oggetti. Le versioni del software non documentano chi abbia letto o cancellato i dati. ARB e RQ confermano la sospensione. Per dimostrare il primo utilizzo servono registri indipendenti e continui, inclusi quelli degli archivi dismessi, riconciliati con la selezione fino alla decisione. Restano accettate 0 terne su 59.

### BKL-046

Per confrontare i residui rispetto a Gaia G abbiamo mantenuto le stesse stelle nelle 24 configurazioni, 64 in Orione e 409 in M20. Il modello di colore è stimato escludendo il quadrante da valutare. Per ogni campo, modello di colore (lineare o quadratico in BP−RP), stima del fondo e sottocampionamento, confrontiamo i raggi di 4, 6 e 8 pixel.

Il raggio di 4 pixel minimizza il 95° percentile dei residui assoluti in 16 confronti su 16 e la mediana in 8 su 16. Per le singole stelle prevale solo su 21–30 delle 64 in Orione e 165–184 delle 409 in M20. Il miglioramento riguarda soprattutto i residui grandi. Il confronto esplorativo non dimostra l’accuratezza assoluta e non fissa il raggio di produzione.

## 1 gennaio 2027 · BKL-051, confronto tra bande e controllo dei rilevatori

### M31 · dati di sviluppo

La [PR #1435](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1435) introduce `coherent_pairs.coherent_peaks` per una banda e un segno alla volta. Il chiamante seleziona i picchi su una griglia comune a coordinate intere. Il modulo cerca il massimo numero di coppie senza esposizioni condivise, con distanza reciproca fra picchi al massimo di un pixel. Abbiamo verificato 1.024 combinazioni sintetiche e riprodotto 4.704 conteggi archiviati.

Nel campo 695 abbiamo confrontato il 9–10 novembre 2018 in rosso e l’8–12 novembre in verde. Escluse le esposizioni di selezione, abbiamo enumerato le combinazioni di due coppie per banda imponendo anche la coerenza fra bande. A ciascun raggio di ricerca di 1, 2 e 3 pixel, la nova di riferimento ammette quattro alternative e la seconda posizione nessuna. Sei delle otto esposizioni sono comuni alle quattro alternative. Gli intervalli temporali differiscono e le alternative non sono prove indipendenti.

### S1 · verifica documentale e maschere di qualità

Rispetto a joint59, la proposta clock-seven-c conserva la geometria di 48 terne. Quattro terne cambiano nella prima revisione e altre sette nella seconda. Gli inventari collegano 177 immagini alle maschere di qualità (DQ) e alle mappe dei pesi, con 531 impronte storiche distinte. Per 24 esposizioni è cambiato il CCD selezionato. Le 48 intestazioni confrontate confermano i nomi di bias, flat e maschera dei pixel difettosi (BPM) per i due rilevatori di ogni confronto. L’identità della BPM originale resta da dimostrare.

Nelle 24 finestre DQ di 15 × 15 pixel centrate sulle coordinate arrotondate non compaiono segnalazioni. La distanza minima dalle coordinate non arrotondate al centro di un pixel segnalato è 32,14 pixel. Sul CCD 25 il rapporto tra conteggi DQ non nulli nella metà destra e sinistra dell’array è 4,06–4,20 nelle tre pose selezionate e al massimo 1,86 nelle altre 174. Sei file hanno generato avvisi FITS. Le schede verificate singolarmente per identificazione e geometria hanno superato il controllo.

Nelle tre pose, il CCD 25 ha il maggiore scarto firmato destra meno sinistra fra 61 rilevatori. I codici 3 e 4 contribuiscono insieme al 94,48–95,49% dello scarto netto. Per la versione V4.8.2a, la [convenzione DECam](https://legacypipe.readthedocs.io/en/latest/_modules/legacypipe/decam.html) e la [tabella legacypipe](https://legacypipe.readthedocs.io/en/latest/_modules/legacypipe/image.html) indicano saturazione e maschera di propagazione della carica. Resta da determinare la causa fisica.

ARB e RQ hanno approvato la pubblicazione esplorativa degli aggregati. Nessun pixel scientifico S1 analizzato in questi controlli. Il primo utilizzo resta da dimostrare e le terne accettate restano 0 su 59.

## 1 gennaio 2027 · Coerenza delle posizioni in M31 e sensibilità fotometrica

### BKL-051 · M31

Nel campo ZTF 695 in banda verde (8 e 12 novembre 2018), abbiamo cercato estremi entro 3 pixel da ciascuna posizione. Abbiamo poi richiesto che gli estremi dello stesso segno distassero al massimo un pixel l’uno dall’altro e che le coppie non riutilizzassero esposizioni.

La nova di riferimento ha due coppie disgiunte coerenti. La seconda posizione ne ha una e resta senza conferma. Escludendo a turno ciascuna delle sei esposizioni dal grafo dei confronti, la nova conserva due coppie in quattro casi e una negli altri due. Questa verifica riusa le misure già calcolate senza ripetere la calibrazione.

Su 183 punti della griglia, 166 hanno almeno sei confronti utilizzabili su nove. Con il requisito di almeno due coppie disgiunte, i cali passano da 15 a 4 e gli aumenti da 14 a 3 aggiungendo il vincolo di coerenza spaziale. La griglia può includere sorgenti variabili. Questi conteggi esplorativi non stimano i falsi positivi e non valgono per l’accettazione S1.

### BKL-046 · Orione e M20

Per ogni stella e raggio abbiamo calcolato la differenza tra magnitudine massima e minima con quattro configurazioni. Abbiamo incrociato due stime del fondo (mediana e piano con esclusione degli scarti) con due griglie di campionamento per pixel (4 × 4 e 8 × 8). La tabella riporta il 95° percentile delle differenze in millimagnitudini sulle stelle con flussi positivi in tutte le configurazioni.

| Campo | Stelle | Raggio 4 px | Raggio 6 px | Raggio 8 px |
| --- | ---: | ---: | ---: | ---: |
| Orione | 72 | 9,74 | 12,86 | 20,25 |
| M20 | 433 | 13,24 | 18,02 | 26,40 |

Il raggio di 4 pixel minimizza questo percentile in entrambi i campi. La misura riguarda la sensibilità alle configurazioni. Restano da verificare l’accuratezza assoluta e la scelta dell’apertura in produzione. ARB e RQ hanno approvato la pubblicazione esplorativa di entrambe le analisi.

## 1 gennaio 2027 · BKL-051 e capacità della coda storica

Nella build derivata del 15 ottobre 2026, il Dockerfile copia la versione di app.py che legge il profilo di capacità in una sottocartella. Con la directory di lavoro e il comando ereditati, Python esegue invece la copia precedente nella directory di lavoro. Questa chiama TransientQueue senza indicare il profilo. Il codice imposta quindi il limite predefinito di **32 elementi**. Il limite di **512** richiede il profilo di campagna esplicito.

ARB e RQ hanno confermato la ricostruzione statica. La capacità effettiva del processo storico resta sconosciuta. Il limite della coda non dimostra se il campione S1 sia già stato utilizzato. S1 resta sospeso in attesa di evidenze sul primo utilizzo.

Il Dockerfile completo del repository copia app.py nella posizione prevista dal comando. Prima del rilascio occorre verificare anche la revisione distribuita, il comando effettivo e il profilo passato alla coda.

## 1 gennaio 2027 · M31 e riuso delle esposizioni

### BKL-051

Sulle immagini ZTF di novembre 2018 abbiamo cercato massimi positivi stretti in finestre valide di 9 × 9 pixel. La mappa rossa del 9–10 novembre (campo 1735) e le tre verdi del 9–11 (campo 695, stessa esposizione finale) danno rispettivamente 0, 2 e 6 posizioni comuni a tutte le mappe con tolleranze di 2, 3 e 4 pixel. A 3 pixel, la nova di riferimento mostra il calo più forte nel rosso tra le due posizioni. Il risultato dipende dalla tolleranza.

Nel campo 695 abbiamo ricontrollato entrambe le posizioni. La tabella conta le coppie con un massimo positivo entro 3 pixel. L’ultima colonna conta il massimo numero di coppie della nova senza esposizioni comuni, escluse quelle della ricerca iniziale.

| Banda e giorni | Nova | Seconda posizione | Coppie disgiunte della nova |
| --- | --- | --- | --- |
| Verde 9–10 | 3/3 | 0/3 | 0 |
| Rosso 9–10 | 8/8 | 0/8 | 2 |
| Verde 8–12 | 6/6 | 3/9 | 2 |

Nel verde dell’8–12 una maschera sulla nova esclude tre coppie. Entro un pixel rimangono i sei massimi della nova e nessuno dei tre massimi deboli della seconda posizione. Il confronto copre quattro giorni, quindi misura una variazione su un intervallo diverso. La seconda posizione resta senza conferma.

La funzione `exposure_pairs.disjoint_pairs` (PR #1428) usa gli identificativi delle esposizioni. Abbiamo verificato il conteggio per enumerazione su 512 grafi di tre esposizioni per epoca e 24 scenari del 9–10. La separazione delle esposizioni non dimostra indipendenza statistica. Sono dati di sviluppo, senza stima del tasso di falsi positivi o accettazione S1.

### BKL-046 e BKL-051

Il lettore diagnostico dei risultati delle repliche SCM verifica anche la corrispondenza dei PID e le uscite dei processi per ruolo. ARB e RQ hanno approvato il solo uso offline dopo un caso sintetico valido e 48 rifiuti. Il lettore controlla la coerenza interna. Autenticazione e qualifica operativa richiedono verifiche separate.

## 1 gennaio 2027 · Ricevuta storica Primary2048

Le impronte dei 48 file della copia storica del registro coincidono con quelle rilevate sul PC principale. Per i primi 64 casi del banco 00, la ricevuta di rilascio del 15 novembre 2026 riporta codice di uscita del processo padre pari a zero. La sua impronta coincide con quella registrata nel verbale dell’operatore.

Il tentativo successivo sui 196 casi residui è terminato prima del primo caso scientifico. Il recupero straordinario documenta l’interruzione, senza convalidare casi né autorizzare un nuovo avvio. Rimangono da verificare i prerequisiti per i 196 casi del banco 00 e i 260 del banco 01. Serve una nuova ammissione R4.

## 1 gennaio 2027 · Geometria DECam e controlli su campi separati

### BKL-051 · Quale selezione confrontare

La proposta privata clock-seven-c condivide 129 esposizioni su 177 con la geometria storica 59c e 144 con joint59. Le due terne sui CCD 19 e 20 coincidono integralmente con quelle di joint59. Per le altre terne occorre verificare la corrispondenza prima di riutilizzare i risultati.

La [PR #1423](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1423) introduce `geometry_binding.compare_geometry` per confronti offline. Il chiamante fornisce impronte separate per il pacchetto geometrico, la selezione ordinata e la copia del registro. In memoria, con nove record di sviluppo e identità simulate, il confronto ha respinto entrambe le geometrie storiche e 295 alterazioni a impronta locale fissa. Il controllo presuppone che il chiamante verifichi la provenienza delle impronte.

Sulle 177 intestazioni delle maschere di qualità, Astropy riproduce le coordinate previste. Un secondo calcolo diretto della proiezione TPV dà uno scarto massimo inferiore a 0,000001 secondi d’arco sul piano tangente. La misura riguarda la coerenza numerica interna. L’accuratezza sul cielo richiede riferimenti esterni. Alcune intestazioni hanno generato avvisi FITS di formato. Il secondo calcolo verifica l’unicità dei coefficienti usati.

Nei dati di sviluppo dell’asteroide 404775, a parità di indici di matrice entro 12 pixel dai sei centri, compaiono segnalazioni in due pose su 14 sul CCD 19 e in zero su otto sul CCD 20. Il nome della maschera dei difetti è condiviso per ciascun CCD. La coincidenza dei nomi non dimostra l’identità fisica dei file. Restano da verificare indipendenza e storico degli accessi. S1 resta a 0 terne accettate su 59.

### BKL-051 · Controllo dell’allineamento su altre notti di M31

Escludendo il 9 e il 10 novembre 2018, su cinque coppie di notti consecutive in g e quattro in r, la traslazione applicata sempre riduce la dispersione in 36 confronti su 76 in g e 33 su 55 in r. I ritagli stellari sono separati per stima, scelta e verifica a rotazione. Le stesse stelle possono ricorrere in coppie diverse. Nessuna correzione automatica adottata.

### BKL-046 · Correzione locale dello zero fotometrico

Per ciascun quadrante abbiamo stimato lo scarto mediano sugli altri tre. Riunendo gli errori assoluti delle stelle escluse a turno, la mediana migliora in quattro configurazioni su quattro per M20 (347 stelle) e in tre su quattro per Orione (69 stelle). In Orione, con apertura e modello lineare, peggiora da 0,2981 a 0,3031 mag.

Abbiamo ripetuto il confronto con 3, 7 e 15 stelle locali, usando 500 estrazioni annidate per quadrante, campo e configurazione. Le 48.000 valutazioni condividono osservazioni. Nessuna numerosità minima è qualificata per la produzione.

## 1 gennaio 2027 · Allineamento di M31 e trasferimento fotometrico

### BKL-051 · Controlli attorno a M31N 2008-12a

Fra il 9 e il 10 novembre 2018 il flusso nella posizione di riferimento diminuisce in tutte le 3 coppie ZTF g e le 8 coppie r con raggi di apertura di 3, 4 e 5 pixel. A raggio 4 il segno si conserva anche nelle 125 varianti che escludono una stella alla volta dalla stima della traslazione. Le coppie condividono esposizioni.

Alla soglia fissata sul riferimento, entro 120 pixel, il minimo delle mediane delle due bande individua altri tre gruppi di pixel contigui. I picchi distano 4–5 pixel da stelle di confronto. Una traslazione stimata lontano dai quattro picchi riduce i residui in g, mentre in r i tre gruppi restano visibili.

Un filtro 5×5 a somma unitaria sulle mappe di flusso riduce la dispersione nei ritagli di stelle escluse dalla stima nella maggioranza dei confronti in g e solo in una minoranza in r.

| Penalità | Miglioramenti in g | Miglioramenti in r |
| --- | --- | --- |
| 0,01 | 27/30 | 24/88 |
| 0,1 | 26/30 | 23/88 |
| 1 | 27/30 | 24/88 |

Ogni confronto riguarda una stella e una coppia di pose, alternando due gruppi di stelle per stima e verifica. Il filtro resta sperimentale. Nessuna identificazione o accettazione S1.

### BKL-046 · Calibrazione tra campi diversi

Applicando direttamente la relazione di colore di Orione a M20, la mediana del residuo osservato meno previsto varia da +0,145 a +0,225 mag su 347 stelle. In senso inverso varia da −0,365 a −0,267 mag su 69 stelle. Il confronto usa G Gaia più 2,5 volte il logaritmo decimale del flusso, aperture e profili, modelli lineari e quadratici nel colore BP−RP. Si considerano i colori coperti da ciascun modello senza riadattare lo zero sul campo di arrivo. Gli intervalli riassumono quattro configurazioni per direzione. Servono verifiche locali prima di trasferire la calibrazione. Nessuna modifica in produzione.

## 1 gennaio 2027 · Tracce di GAMA15Q e archivio Primary2048

### BKL-051 · Due segnali ancora da classificare

Le intestazioni del CCD 22 nelle pose 848469 e 848471 riportano un errore nella stima del cielo durante Maskcosmics. Il codice di qualità zero lungo le due tracce non permette di escludere un raggio cosmico. Conserviamo entrambe le anomalie per la revisione, fuori dal campione di accettazione S1.

La [PR #1417](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1417) introduce `raw_strips.inspect_strips`. Il chiamante verifica provenienza, posa, CCD e allineamento al pixel tra grezzo e maschera. Per ciascun asse del ritaglio 97 × 97 il modulo sottrae a ogni pixel la media dei due vicini perpendicolari. Oltre 24 pixel dal centro usa le terne senza segnalazioni per stimare mediana e scala robusta (1,4826 × MAD). Misura il segmento continuo che contiene il centro e supera la mediana più il multiplo indicato della scala.

| Posa | Asse osservato | 2 × | 3 × | 4 × | 5 × |
| --- | --- | ---: | ---: | ---: | ---: |
| 848469 | orizzontale | 25 | 11 | 7 | 6 |
| 848471 | verticale | 4 | 4 | 4 | 4 |

Le lunghezze sono in pixel. Abbiamo riprodotto le otto misure e confrontato 120 profili sintetici con un calcolo indipendente. ARB e RQ hanno approvato il modulo per la diagnostica offline. Nessuna maschera viene riscritta.

Per verificare la sovrapposizione di stelle abbiamo aggiunto alle quattro pose di confronto i profili di tre stelle ricavati da ciascuna delle cinque pose, con 25 spostamenti interi. Per ogni combinazione abbiamo sottratto il fondo locale, pareggiato il flusso sui tre pixel centrali lungo la traccia e confrontato il contrasto trasversale diviso per il flusso centrale. I massimi simulati di 0,257 e 0,226 restano sotto i valori osservati di 0,615 e 0,772. Le 1.500 combinazioni per segnale riutilizzano gli stessi dati e non aggiungono rumore fotonico. Gli assi sono stati scelti dopo aver osservato le immagini. Il confronto non identifica la causa fisica.

### BKL-046 · Riscontro dei primi 64 casi

La rilettura della capsula Primary2048 conferma dimensioni e SHA-256 dei 2.675 file elencati nel manifest. Il record terminale distingue i 64 casi completati dai 196 ancora da eseguire nel primo banco. Il secondo banco conserva 260 casi in attesa.

L'impronta di rilascio del processo padre coincide con quella registrata nell'inventario di riscontro del PC principale. La capsula non contiene i byte della ricevuta. La ricerca mirata per nome e impronta in 553 archivi ZIP disponibili, senza esplorare archivi annidati, non ne ha recuperato una copia. La successiva verifica del registro storico ha recuperato la ricevuta. Nessuna esecuzione nativa o autorizzazione deriva da questo riscontro.

## 1 gennaio 2027 · Ripetibilità della fotometria

### BKL-051 · M31

Su 26 pose ZTF abbiamo confrontato la fotometria in apertura di raggio 4 pixel, dopo aver uniformato la risoluzione, con il flusso integrato del profilo gaussiano libero sulle immagini originali. Delle 320 misure stellari selezionate per posizione, stabilità e ampiezza, 316 hanno anche flusso in apertura positivo e finito. Per ogni coppia nello stesso filtro servono almeno sei stelle comuni. Alla variazione in magnitudini di ciascuna stella sottraiamo la mediana delle altre. La tabella mostra la mediana, tra le coppie, dello scarto assoluto mediano tra stelle.

| Filtro e date UTC | Coppie usate / possibili | Apertura (mag) | Profilo (mag) |
| --- | ---: | ---: | ---: |
| g, stessa data | 3/3 | 0,0088 | 0,0232 |
| g, date diverse | 55/63 | 0,0136 | 0,0269 |
| r, stessa data | 7/7 | 0,0147 | 0,0254 |
| r, date diverse | 83/84 | 0,0124 | 0,0304 |

L'apertura dà uno scarto inferiore in 128 coppie su 148. Il vantaggio aggregato in ciascuna riga resta togliendo una stella alla volta. Le tre coppie g della stessa data coprono un solo giorno. Aggiungendo due profili a larghezza fissata dai metadati o dalle altre stelle, restano 129 coppie confrontabili e l'apertura conserva la mediana più bassa nelle quattro righe ricalcolate.

Per il 9 e 10 novembre 2018 la differenza di flusso al centro del campo resta positiva in 33 varianti g e 80 r, usando tutte le stelle comuni selezionate o togliendone una. Sono 11 coppie con pose condivise. Il confronto non dimostra l'identità della sorgente né soddisfa l'accettazione S1.

### BKL-046 · Calibrazione relativa con Gaia

Su due immagini DECam in banda r abbiamo stimato la relazione tra il colore BP−RP e G + 2,5 log₁₀(flusso), escludendo a turno un quadrante dalla stima. Confrontiamo gli scarti assoluti mediani sulle stesse stelle del quadrante escluso, entro gli intervalli di colore comuni. L'apertura ha raggio 6 pixel.

| Campo | Stelle | Relazione | Apertura (mag) | Profilo libero (mag) |
| --- | ---: | --- | ---: | ---: |
| Orione | 67 | Lineare | 0,1180 | 0,1055 |
| Orione | 67 | Quadratica | 0,0994 | 0,1064 |
| M20 | 403 | Lineare | 0,0436 | 0,0432 |
| M20 | 403 | Quadratica | 0,0318 | 0,0324 |

In entrambi i campi il metodo con lo scarto minore cambia al variare della relazione di colore. Una posa per campo non basta per scegliere un metodo operativo. Queste analisi offline non qualificano MARS.

## 1 gennaio 2027 · Misura dei profili stellari e sensibilità

La [PR #1412](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1412) introduce **tools.scientific_transients.stellar_profile.fit_star**. Con NumPy, fornire un ritaglio quadrato float32 o float64 di lato dispari da 13 a 25 pixel, senza valori mancanti, centrato sul pixel già individuato. Il modello integra una gaussiana circolare su ciascun pixel e stima un fondo costante. Riduce il peso dei residui grandi.

La funzione restituisce due stime e un indicatore di concordanza numerica. Le larghezze iniziali sono 1,25 e 2,75 pixel. Ciascuna stima può mancare. Se presente, riporta ampiezza, fondo, spostamenti orizzontale e verticale dal pixel centrale, sigma in pixel, iterazioni e scala dei residui prima dell'ultimo aggiornamento. La tolleranza assoluta predefinita è 1e-7. Usare 1e-4 per riprodurre la diagnosi M31. ARB e RQ hanno approvato il componente per uso diagnostico. La concordanza da sola non certifica la fotometria.

### BKL-051 · Larghezza delle stelle in M31

La riproduzione ha confermato 468 misure su 18 posizioni in 26 pose ZTF, comprese le mancate convergenze. Le stime concordano in 383 casi. Ne restano 320 con scarto dalla posizione prevista inferiore a un pixel e rapporto tra ampiezza e scala dei residui almeno pari a 10. Per ogni stella abbiamo confrontato la sua larghezza stimata con il valore FITS convertito in sigma e con la mediana delle altre stelle selezionate nella posa.

| Banda | Misure | Scarto relativo assoluto mediano del valore FITS | Scarto della mediana locale |
| --- | ---: | ---: | ---: |
| Verde | 144 | 2,78% | 2,82% |
| Rossa | 176 | 3,38% | 2,77% |

Il riferimento è una stima sulla stella esclusa, senza misura indipendente della larghezza vera. Manteniamo il valore FITS come riferimento operativo del confronto.

In una prova separata abbiamo inserito una sorgente alla volta nelle mappe di apertura di M31, con il profilo mediano delle stelle di controllo. Le 48 combinazioni di posizione e terna di notti riutilizzano 19 posizioni. Il filtro sperimentale a due scale ha selezionato 4 segnali deboli e 43 forti su 48 per categoria. Ha selezionato anche 3 casi di stabilizzazione dopo il primo calo e nessuna sorgente costante. Il controllo sul contrasto lascia passare solo 9 dei 46 segnali deboli con un massimo vicino. Questi esiti riguardano mappe già elaborate, senza simulare il rumore dei fotoni aggiunti. S1 resta aperto.

### BKL-046 · Misure su 320 stelle sintetiche

Lo stesso campo contiene tre canali e posizioni iniziali note. Per ogni ritaglio contiamo le stelle con stime concordi ed errore relativo assoluto di ampiezza inferiore all'1% per entrambe le inizializzazioni in tutti e tre i canali. I fallimenti restano nel denominatore.

| Lato in pixel | Senza rumore aggiunto | Con rumore gaussiano |
| --- | ---: | ---: |
| 13 | 320/320 | 115/320 |
| 19 | 320/320 | 117/320 |
| 25 | 320/320 | 116/320 |

La deviazione standard aggiunta è pari all'ampiezza mediana di ciascun canale divisa per 30. Abbiamo riprodotto esattamente le 2.880 misure con rumore. I tre ritagli condividono la stessa realizzazione. Il limite dell'1% è esplorativo e non determina una scelta di produzione né una qualifica SPCC.

## 1 gennaio 2027 · Calo in due bande e posizione stellare

### BKL-051 · Confronto su tre notti

La [PR #1409](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1409) introduce **rank_decline(g, r, controls)** in tools/scientific_transients/decline.py. Per ogni banda servono tre mappe di riferimento seguite da due mappe di flusso in ordine temporale. Il chiamante verifica pose distinte, allineamento e PSF. Servono almeno nove stelle di controllo con flusso positivo su tutte le mappe. Le coordinate dei controlli sono (x, y). Il risultato ordina le triple (punteggio, y, x) in ordine decrescente. Il punteggio diretto può essere negativo e non rappresenta una probabilità.

Per M31 abbiamo scelto la posa con il miglior seeing di catalogo per notte e banda tra quelle idonee. Il filtro conserva i massimi con intorno 9 × 9 valido e contrasto mediano rispetto ai riferimenti positivo e in calo in entrambe le bande. ARB e RQ hanno approvato l'uso diagnostico. Il confronto con le classifiche archiviate ha riprodotto tutti i valori.

| Novembre 2018 | Massimi completi | Selezioni |
| --- | ---: | ---: |
| 7–8 | 210 | 26 |
| 8–9 | 244 | 7 |
| 9–10 | 248 | 16 |
| 12–13 | 212 | 15 |
| 13–14 | 251 | 21 |

Ripetendo i tre confronti possibili per ciascuna terna con una maschera comune e distanza massima di quattro pixel tra ogni coppia, troviamo 0 associazioni il 7–9, una l'8–10 e due il 12–14. Quella dell'8–10 coincide entro un pixel con la posizione attesa della nova. Il 12 la posizione è mascherata. Le finestre condividono pose e il campo era noto.

Su mappe simulate con rumore correlato, applicando anche una soglia esplorativa di 3 al confronto tra prima e ultima notte, il metodo conserva 97 segnali forti, 13 deboli e nessuna sorgente costante su 100 prove per categoria. Le ampiezze nelle tre notti erano rispettivamente (18, 10, 4), (6, 4, 2) e (12, 12, 12). La perdita di segnali deboli richiede una verifica su altri dati. S1 resta aperto.

### BKL-046 · Effetto della riduzione del rumore

Sul singolo caso sintetico structured_ripple abbiamo riletto gli XISF archiviati. Con apertura di raggio 12 pixel, lo scarto del centroide dalla posizione teorica passa da 0,01156 pixel a 0,02770 con MLDenoise e a 0,00393 con NoiseXTerminator. Lo scarto relativo del secondo momento radiale rispetto alla stella teorica nella stessa apertura passa da −3,271% a +6,192% e −0,646% rispettivamente. La scelta per la produzione resta aperta.

## 1 gennaio 2027 · Nova di M31 e correzione del colore

### BKL-051 · Due misure distinte sulla nova nota di M31

**Rilevamento nella stessa notte.** Alle quattro pose iniziali abbiamo aggiunto le sei pose ZTF rimanenti del 9 e 10 novembre 2018 con gli stessi criteri strumentali. Sul pixel fisso (127, 127) abbiamo confrontato ogni posa con tre riferimenti precedenti della stessa banda. Una coppia supera il controllo quando entrambi i punteggi raggiungono 5. La tabella separa le coppie con seeing di catalogo ≤ 4 in entrambe le pose dalle altre.

| Data | Entro il limite, esiti positivi / coppie | Oltre il limite, esiti positivi / coppie |
| --- | ---: | ---: |
| 9 novembre | 1/1 | 3/5 |
| 10 novembre | 0/4 | Nessuna coppia |

Gli esiti restano invariati ripetendo separatamente il calcolo sui 55.900 pixel comuni e usando per la larghezza della PSF i soli valori FITS in pixel. La soglia di selezione resta applicata ai valori del catalogo.

**Calo tra le due notti.** Sottraendo direttamente il flusso del 10 da quello del 9 nella stessa banda, dopo normalizzazione su 18 stelle, le differenze sono positive in tutte le 11 coppie (3 in g, 8 in r). Cinque rispettano il limite di seeing. Il segno resta stabile escludendo una stella alla volta e variando la larghezza della PSF. Nelle 11 coppie originali i punteggi diretti vanno da 2,35 a 4,51. Includendo le varianti con esclusione di una stella e modifica della PSF, il minimo scende a 2,34. Questi punteggi descrivono il contrasto rispetto alla dispersione del campo. Non sono probabilità e non sostituiscono il controllo di rilevamento a due bande. Le coppie condividono pose e riferimenti. S1 resta in attesa.

### BKL-046 · Trasferimento della correzione cromatica tra campi

Abbiamo confrontato il modello locale con quello ricavato dall'altro campo trasferendo solo la forma della relazione con il colore Gaia BP−RP. Per entrambi abbiamo stimato lo scarto costante sul campo di destinazione fuori dal quadrante di verifica. Il raggio di apertura è di 6 pixel.

Su 64 stelle di Orione e 342 di M20 comuni alle nove suddivisioni, il modello locale riduce la mediana dell'errore assoluto in ogni suddivisione, sia per il modello lineare sia per il quadratico. Il vantaggio riguarda la mediana del gruppo e varia da stella a stella. Le suddivisioni si sovrappongono. Restano aperte la calibrazione assoluta e la qualifica nativa di MARS.

## 1 gennaio 2027 · Sorgenti concorrenti e residui ai bordi

### BKL-051 · Controllo di una traccia già selezionata

La [PR #1403](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1403) introduce `motion_competition.inspect_path`. Per ogni posa il modulo esclude la misura corrente, ricalcola il moto lineare dalle altre misure e restituisce tutte le sorgenti entro 2″, limite incluso. Non assegna automaticamente una sorgente a una posa mancante.

Su 14 pose di sviluppo, le due tracce contano 14 e 9 misure. In tutti i 23 casi misurati il controllo ritrova solo la sorgente selezionata. Nelle cinque posizioni rimaste vuote manca un riscontro entro 2″. La sorgente alternativa più vicina tra quelle che superano il filtro dista 26,901″ dalla previsione. Il confronto sferico separato conferma gli abbinamenti. La selezione iniziale ha già utilizzato queste immagini, quindi il risultato non misura il tasso di falsi positivi e non basta per identificare gli oggetti o qualificare S1.

Su 250 casi sintetici il calcolo razionale indipendente concorda per 2.524 previsioni. In 1.491 casi manca un riscontro, in 741 ne compare uno e in 292 ne compaiono diversi.

### BKL-046 · Dove rimane l'errore dopo la riduzione del rumore

Per sei scene sintetiche monocromatiche senza rumore da 512 × 512 pixel, abbiamo confrontato MLDenoise e NoiseXTerminator con l'immagine ideale. Per ogni fascia abbiamo moltiplicato il quadrato dello scarto quadratico medio (RMS) archiviato per il numero di pixel. Escludendo 64 pixel per lato, il centro conserva il 56,25% dell'area e almeno il 58,03% della somma degli errori quadratici in tutte le 12 elaborazioni.

Il risultato indica che in queste scene occorre esaminare anche il centro. Il ricalcolo usa i riepiloghi archiviati, senza rileggere i pixel. Non stabilisce una regola di ritaglio per le camere reali.

## 1 gennaio 2027 · Tracciabilità delle prove e limiti del backup

**BKL-051.** Nel confronto manuale su Cloud Storage, 172 dei 173 nomi primari osservati corrispondono tramite SHA-256 ai 172 prefissi di recupero visibili. Le corrispondenze riguardano 168 oggetti scientifici e quattro di controllo. Per un altro oggetto di controllo manca il riscontro e resta da accertare se fosse prevista una copia. Il confronto riguarda i nomi. Non verifica il contenuto dei backup né esclude cancellazioni definitive o altri archivi. Resta aperta la ricostruzione del primo utilizzo del campione S1, che rimane in attesa.

**BKL-046.** Per due prove storiche, con 116 e 20 oggetti, i valori MD5 e CRC32C dei 136 file archiviati coincidono con i metadati delle versioni correnti osservate. La corrispondenza documenta la coerenza dei file, senza attribuire le singole richieste di scrittura né dimostrare l'efficacia scientifica del trattamento.

## 1 gennaio 2027 · Misure successive e rumore nelle aperture

**BKL-051.** Sul CCD 19 abbiamo usato sette pose iniziali e cinque successive, escludendo le due precedenti dal confronto in avanti. Le [associazioni](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1396) precedono il confronto con le effemeridi. Le due tracce mantengono rispettivamente 12 e 8 misure. I sei confronti con i tre riferimenti riproducono gli scarti archiviati anche dopo 25 riordinamenti.

Abbiamo simulato tutte le 32 combinazioni di presenza e assenza delle rilevazioni nelle cinque pose successive. Su 192 confronti correlati, 64 rispettano il limite di due secondi d’arco nelle pose misurate. **Nove dei 64 dipendono solo dalle pose iniziali**, uno per 404775 e otto per 642423. Per questo il [resoconto delle misure successive](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1397) separa il numero di pose, le misure disponibili e quelle entro soglia. Zero misure successive significa che il recupero resta da dimostrare. Le simulazioni non identificano gli oggetti e non valgono per S1.

**BKL-046.** Abbiamo ricalcolato gli errori su dati sintetici archiviati dei profili C8 a 1260 mm e Quattro a 760 mm. Per ciascuna delle 18 condizioni abbiamo sommato i residui in quadrati disgiunti di lato 1, 2, 4, 8 e 16 pixel su 32 realizzazioni del rumore. Due metodi di somma concordano per i lati superiori a un pixel. La tabella riporta gli estremi del rapporto tra errore quadratico medio dopo il trattamento e prima del trattamento. Valori inferiori a uno indicano un errore minore nella regione simulata.

| Processo | Singolo pixel | Quadrato di 16 × 16 pixel |
| --- | --- | --- |
| MLDenoise | 0,0093–0,0097 | 0,0520–0,0756 |
| NoiseXTerminator | 0,4875–0,4907 | 0,4975–0,5492 |

I 180 confronti riutilizzano gli stessi campi. Il vantaggio misurato sul singolo pixel si riduce sulle aperture grandi. Prima di scegliere il trattamento occorre verificare la conservazione del flusso su immagini reali di entrambe le camere.

## 1 gennaio 2027 · Copertura del CCD 19 e confronto con tre effemeridi

**BKL-051.** Abbiamo riunito le sette pose iniziali, le cinque successive e le due precedenti del 15 aprile 2019. Il totale di 14 pose include le prove descritte sotto. Le 14 pose appartengono allo sviluppo e non costituiscono un nuovo campione indipendente.

| Traccia | Posizioni misurate | Riferimento compatibile | Scarto massimo sulle misure |
| --- | ---: | --- | ---: |
| Prima | 14/14 | 404775 | 0,919″ |
| Seconda | 9/14 | 642423 | 1,113″ |

La [PR #1392](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1392) introduce `motion_coverage.inspect_trail`. Il controllo su tutto il sensore precisa la causa delle cinque assenze della seconda traccia. In 848454 e 848462 nessun centro di pixel cade entro 2″. In 848472 tutti i 32 centri nel raggio ricadono nei 24 pixel esclusi al bordo. In 848468 e 848470 ogni finestra di 25 × 25 pixel contiene almeno un pixel mascherato. La ripetizione con le immagini originali e la maschera completa, compresi saturi e valori non finiti, conferma i conteggi della sola maschera di qualità in queste pose. Le cinque assenze restano nel denominatore.

La [PR #1393](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1393) introduce `motion_ephemeris.compare_sky`. Confronta ogni traccia con ogni riferimento agli stessi tempi centrali, conserva le assenze e segnala le compatibilità multiple. Abbiamo usato le effemeridi [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) per la stazione W84. Solo le due coppie in tabella restano entro 2″ su tutte le rispettive misure. Il terzo riferimento, 2025 NZ400, non soddisfa il criterio per nessuna traccia. Astropy ha confermato le 69 distanze sferiche e la classificazione su altre 10.000 coppie simulate. Il confronto a posteriori su tre riferimenti non stabilisce un’identificazione definitiva. Restano fallite le prove di unicità e proiezione inversa. S1 resta aperta.

### Recupero delle sorgenti di collaudo per entrambe le milestone

Abbiamo ricostruito da copie temporanee i piani offline per quattro ruoli S1 e tre ruoli MARS. La verifica dei 30 file ha respinto 30 omissioni, 30 alterazioni e sette corruzioni dello ZIP. Per il ripristino servono anche Windows, gli ambienti di esecuzione esterni e i percorsi previsti. Il prossimo collaudo richiede il consenso Windows e la verifica delle ricevute e della rimozione dei servizi temporanei. In caso di interruzione, controllare i residui prima di qualsiasi nuovo tentativo.

ARB e RQ hanno approvato i risultati offline. Il recupero dei sorgenti non qualifica i servizi di produzione e non concede l’ammissione R4.

## 1 gennaio 2027 · Previsioni multiple e conservazione del flusso

### BKL-051 · Rilevazioni condivise

La [PR #1389](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1389) introduce `motion_extension.extend_night`. Per ogni traccia massimale proietta il moto su una posa successiva e conserva tutte le corrispondenze entro 2″, segnalando le rilevazioni condivise sia iniziali sia successive. Il chiamante verifica tempi, copertura e maschere. Ripetendo il calcolo sulle cinque pose già studiate, senza riadattamento, si ritrovano cinque riscontri per la prima traccia e due per la seconda. Un calcolo razionale indipendente ha confermato proiezioni e conflitti delle 1.897 tracce restituite su 300 simulazioni. La completezza della ricerca iniziale resta fuori da questo confronto.

**Prova retrospettiva separata, non superata.** Prima di leggere due ulteriori immagini N964 abbiamo fissato le previsioni all’indietro dalle pose 848461–848467. Questa modalità è sperimentale ed esterna all’API pubblica. Il criterio richiedeva una sola rilevazione distinta per ciascuna traccia entro 2″ in entrambe le immagini. In 848457 gli scarti sono 1,062″ e 1,286″. In 848454 la prima traccia dista 0,303″ dalla previsione e la seconda è prevista oltre il bordo del CCD 19. Restano tre riscontri su quattro e una sola posa conforme su due. Nessuna accettazione S1.

### BKL-046 · Scelta fra elaborazioni

Le 32 richieste OpenAI archiviate ripetono otto casi testuali. I punti di controllo formano sempre una catena. Nessuna richiesta permette di verificare la scelta fra due elaborazioni figlie dello stesso punto.

Separatamente, abbiamo riletto i pixel XISF di quattro prove native archiviate su campi sintetici. Sul campo strutturato con ondulazione deterministica, il confronto con il riferimento analitico dà questi risultati.

| Variante | Errore quadratico medio | Scarto del flusso stellare a raggio 12 px | Scarto della struttura estesa |
| --- | ---: | ---: | ---: |
| Ingresso | 2,253 × 10⁻⁶ | −0,496% | −0,00009% |
| MLDenoise | 3,248 × 10⁻⁸ | +1,208% | +0,485% |
| NoiseXTerminator | 1,143 × 10⁻⁶ | −0,222% | −0,266% |

Per la stella sottraiamo il fondo mediano nell’anello oltre 16 e fino a 22 pixel. Per la struttura estesa usiamo il fondo noto di 0,04 e i pixel a distanza verticale inferiore a 8 pixel dalla curva. In questo esempio scegliere il minimo errore medio aumenta lo scarto assoluto del flusso stellare. Il confronto richiede quindi metriche distinte. I nomi indicano le prove archiviate, senza attestare il modello effettivamente caricato. Restano da confrontare alternative su dati reali con criteri prestabiliti.

ARB e RQ hanno approvato la pubblicazione diagnostica. Nessuna nuova esecuzione nativa o qualifica di produzione.

## 1 gennaio 2027 · Due tracce sul CCD 19 di DECam

**BKL-051. Il criterio di unicità è fallito.** Prima di acquisire le sette pose N964 del 15 aprile 2019 (848461–848467) abbiamo richiesto una sola traccia massimale su almeno sei pose, con scarti entro 2″ dalle effemeridi. Il campo era stato scelto in base a 404775. Su 6.778 picchi, 445 hanno superato il filtro morfologico. Due implementazioni hanno trovato le stesse nove associazioni filtrate, di cui due massimali.

| Traccia | Pose iniziali | Riscontri nelle cinque pose successive già studiate |
| --- | --- | --- |
| Compatibile con 404775 | 7/7 | 5/5 |
| Seconda traccia | 6/7 | 2/5 |

Abbiamo proiettato i moti sulle pose 848468–848472 senza riadattare le traiettorie. Per la seconda traccia, in 848462 e 848472 tutti i centri entro 2″ dalla previsione sono esclusi dal bordo del CCD 19. In 848468 e 848470 tutti i centri esaminati hanno almeno un pixel segnalato nella finestra di qualità 25 × 25. Conserviamo il denominatore di dodici pose e le quattro assenze.

La ricerca successiva con [JPL Small-Body Identification](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) era limitata alla fascia principale, nel campo di 10′ × 10′ centrato a 14h27m12s, −00°21′, alle 05:26:14 UTC dalla stazione W84. Abbiamo confrontato i due candidati con le otto posizioni della seconda traccia usando [Horizons](https://ssd.jpl.nasa.gov/horizons/) al centro di ogni posa. Gli scarti sferici sono 0,075–1,113″ per 642423 (2005 RT46) e 159,433–170,524″ per 2025 NZ400.

ARB e RQ hanno approvato la divulgazione esplorativa. Il confronto a posteriori suggerisce di valutare separatamente ogni traccia in un campo affollato. Servirà una prova indipendente con criteri fissati in anticipo. Nessuna identificazione definitiva o accettazione S1.

## 31 dicembre · Verso del moto e consumo della guida

**BKL-051.** La [PR #1382](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1382) integra motion_night.link_night. Riceve da cinque a otto cataloghi sullo stesso piano tangente, coordinate in microsecondi d’arco e tempi centrali crescenti in microsecondi. Cerca tracce con tutte le pose o una in meno. Limita la distanza tra estremi a 8–90″ e gli scarti a 2″. Una traccia massimale può sovrapporsi a un’altra. Se il calcolo supera i limiti, la funzione interrompe la ricerca senza restituire risultati parziali.

Abbiamo permutato i cataloghi filtrati mantenendo fissi gli orari. Il 14 aprile solo l’ordine originale tra 40.320 ha prodotto una traccia (7/8). Il 15 aprile, su 120 ordini, sei hanno raggiunto solo quattro pose e due tutte e cinque. Con intervalli di 927,3–929,4 secondi anche la sequenza inversa conserva l’allineamento. Confrontando dopo la ricerca le posizioni con le effemeridi di 404775 agli orari assegnati, lo scarto massimo passa da 0,663″ a 31,304″ invertendo la sequenza. Verificare sempre l’abbinamento tra posa e orario prima di attribuire il verso del moto. I campi di sviluppo erano già selezionati con le effemeridi. Le permutazioni condividono le misure e non stimano il tasso di falsi positivi. Identificazione e accettazione S1 restano aperte.

**BKL-046.** Nelle stesse risposte archiviate, a parità di numero di invii per variante, i token in ingresso passano da 71.026 a 89.184 nei sette casi sintetici e da 12.308 a 14.902 nel singolo caso RGBL con la guida aggiuntiva. Le decisioni restano identiche entro ciascun confronto. Questi conteggi includono i token in cache e non misurano il costo fatturato. Per valutare il vantaggio della guida servono casi con alternative scientifiche distinguibili. Nessuna nuova chiamata API.

## 31 dicembre · Associazione su due notti e verifica delle decisioni archiviate

### BKL-051 · Rilevamento senza posizione iniziale

La [PR 1378](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1378) integra il rilevatore offline con [istruzioni e criteri](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/c6fe36be81a5de1d95d9f604a468a6c28e411851/tools/scientific_transients/MOTION_TRAILS.txt). Sulle 13 pose DECam di sviluppo le coordinate e gli assi coincidono con il prototipo per tutti gli 11.431 picchi. Il filtro conserva 738 candidati, esclude 10.587 per segnale laterale insufficiente e 106 per pixel mascherati.

Abbiamo confrontato tracce simulate lunghe 28 pixel e sorgenti puntiformi di pari flusso nelle stesse posizioni, senza rumore fotonico aggiuntivo. Ogni cella indica **tracce allineate / riscontri puntiformi** dopo il filtro. Entrambi richiedono un candidato entro 4 pixel. Solo per le tracce si richiede anche un asse entro 15° dalla direzione simulata.

| Aprile 2019 | Posizioni per livello | 1.000 | 2.000 | 4.000 | 8.000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 14 · CCD 20 | 896 | 14 / 0 | 577 / 3 | 740 / 1 | 769 / 1 |
| 15 · CCD 19 | 560 | 23 / 3 | 397 / 1 | 471 / 0 | 479 / 0 |

La seconda notte riusa le soglie della prima. Il recupero a basso flusso resta limitato. Le pose erano già note nello sviluppo. I riscontri sui punti non stimano il tasso di falsi positivi in produzione.

Sulle immagini senza iniezioni abbiamo cercato tracce lineari separatamente per notte, ammettendo una posa mancante, spostamento tra estremi da 8″ a 90″, un unico riscontro intermedio entro 2″ per posa inclusa e residui del fit entro 2″. Nessun vincolo angolare in questa associazione. Dopo aver escluso dal conteggio i sottoinsiemi di una stessa traccia, sul CCD 20 si passa da una traiettoria su otto pose a una su sette. Sul CCD 19 si passa da 62 traiettorie massimali a una su cinque pose.

Il confronto successivo con Horizons per 404775, alle epoche centrali da W84, dà scarti massimi di 1,308″ e 0,663″ sulle tracce filtrate. In 848272 i due lati misurano 10,43 e 16,02 contro una soglia di 30,88. Nessuno dei 255 pixel usati è mascherato. La selezione dei campi era guidata dalle effemeridi. Restano aperte identificazione, verifica indipendente e riconciliazione S1.

### BKL-046 · Risposte OpenAI del 12 e 13 novembre

I due archivi distinguono 136 nomi di oggetti. La verifica offline collega 32 risposte distinte alle rispettive richieste, prenotazioni e ricevute. Per ciascun caso le ripetizioni nello stesso gruppo sono identiche in ingresso e fra gruppi cambiano solo le istruzioni. Sette casi con due o tre checkpoint producono 28 STOP. Nel caso RGBL le quattro SELECT indicano l’unico checkpoint disponibile. Motivazioni e limitazioni testuali variano anche quando la decisione coincide.

Questi dati non dimostrano un beneficio della guida né consentono di attribuire i campioni delle metriche di storage a scritture specifiche. Nessuna nuova chiamata al fornitore. ARB e RQ hanno approvato la divulgazione dei soli aggregati diagnostici.

## 31 dicembre · Recupero delle tracce simulate e custodia MARS

### BKL-051 · Effetto delle esclusioni

Abbiamo inserito tracce simulate in immagini DECam di sviluppo vicino a stelle reali. Su 39 stelle e due geometrie fisse, 73 combinazioni su 78 erano valutabili, distribuite su 37 stelle. Tre gruppi separano le stelle di calibrazione da quelle di prova in ciascun confronto. Il criterio originale richiede che entrambi i lati superino ciascuno dei sette controlli temporali.

| Criterio | Casi valutabili | Senza iniezione | 500 | 1.000 | 2.000 | 4.000 | 8.000 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Originale | 73 | 1 | 15 | 46 | 71 | 71 | 71 |
| Un confronto discordante ammesso | 73 | 3 | 33 | 68 | 73 | 73 | 73 |
| Maschera aggiuntiva | 69 | 1 | 15 | 44 | 69 | 69 | 69 |

Le colonne indicano quanti casi superano il criterio per ciascun flusso aggiunto in unità normalizzate. Le due mancate rilevazioni alle intensità maggiori riguardano la stessa stella e lo stesso confronto con 848279. Solo in quella posa il controllo di contrasto locale segnala quattro pixel sia nella zona del sensore sia in quella celeste esaminate. Sul sensore in 848271 erano valutabili 81 pixel su 121. L’origine della struttura resta incerta.

La maschera aggiuntiva esclude quattro casi, inclusi entrambi gli insuccessi. Il criterio più permissivo aumenta anche i passaggi senza iniezione. Manteniamo il criterio originale. Le prove sono correlate e non aggiungono rumore fotonico alla traccia. Non stimano la completezza o il tasso di falsi positivi in produzione e non qualificano S1.

### BKL-046 · Trasferimento della custodia prima della ripresa

La replica ha combinato i dodici blocchi di lettura con un testimone cmd.exe creato sospeso in un Job Object Windows. Dopo il trasferimento degli handle e l’uscita simulata per guasto del custode primario con codice 74, il secondo custode ha verificato i blocchi durante tre attese. Il marcatore è comparso solo dopo la ripresa del testimone, uscito con codice zero. Le impostazioni controllate sono rimaste invariate. R4 e il permesso erano simulati. La qualifica del servizio e la prova nativa restano aperte.

ARB e RQ hanno approvato la pubblicazione diagnostica dei due risultati.

## 31 dicembre · Due pose DECam escluse dal fit iniziale

Per 404775 sul CCD 20 del 14 aprile 2019, abbiamo fissato le previsioni della traccia a sei pose prima di scaricare le altre due immagini N964. La ricerca sull’intero sensore ha restituito un candidato entro 2″ per posa con entrambe le soluzioni. Sul fotogramma 848275 lo scarto passa da 0,272″ a 0,084″ dopo il nuovo fit. Su 848272 peggiora da 0,885″ a 1,037″. Qui il fit della lunghezza raggiunge il limite inferiore di 10 pixel e viene scartato. Il centro originale resta invariato e lo scarto aumenta perché cambia la previsione. Un picco resta entro un pixel nelle otto esposizioni. La posizione potrebbe risentire di una sorgente fissa.

Abbiamo quindi confrontato le immagini su una griglia celeste comune, stimato la scala fotometrica e il profilo stellare con 39 stelle e convoluto ciascuna immagine con il profilo dell’altra prima della sottrazione. Per ogni pixel abbiamo preso la mediana di almeno quattro differenze valide con altre pose. A oltre sei pixel dal centro del candidato, abbiamo confrontato separatamente i due lati lungo la direzione prevista, sottraendo il fondo laterale.

- **848275** · Entrambi i lati superano i sette controlli temporali anche usando gli stessi pixel in tutte le pose.
- **848272** · Sul supporto comune il lato negativo supera i sette controlli. Sul lato positivo non resta alcun pixel della fascia centrale. Limitando il confronto ai pixel comuni a ciascuna coppia, entrambi i lati superano il controllo in cinque coppie. Le altre due non sono valutabili su entrambi i lati.

Ripetendo la calibrazione su due gruppi disgiunti di 20 e 19 stelle si ottiene lo stesso esito. È un controllo di sensibilità post hoc sulle stesse immagini. I confronti sono correlati e la contaminazione di 848272 resta aperta. Nessuna identificazione definitiva o accettazione S1.

## 31 dicembre · Traccia su sei pose DECam e controlli di esecuzione

### BKL-051 · Il confronto con 404775

Il 14 aprile 2019, sul CCD 20, una sola traccia collega tutte e sei le esposizioni N964 da 900 s selezionate per lo sviluppo. Copre 155 minuti. La velocità stimata sul piano locale dopo il ricalcolo dei centri è 29,65″/h. La ricerca ha usato tutto il sensore, senza fornire le coordinate previste al rilevatore o all’algoritmo di associazione. La scelta delle pose era invece guidata dalle effemeridi. Delle otto pose con centro previsto sul sensore, sei avevano un’area di 49 × 49 pixel senza segnalazioni nella maschera di qualità.

Il confronto successivo con [JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html) per W84 dà uno scarto massimo di 1,308″ prima e 0,519″ dopo il ricalcolo. La fotometria sulla traiettoria prevista dà un flusso positivo in entrambe le metà di ogni posa. Nove delle 339 zone di controllo raggiungono o superano il rispettivo bersaglio.

| Posizioni | Residuo massimo del moto lineare | Riordini con tracce | Tracce nei riordini | Sestine distinte | Riordini con residuo massimo uguale o inferiore |
| --- | --- | --- | --- | --- | --- |
| Iniziali | 1,240″ | 319 | 347 | 282 | 12 |
| Ricalcolate | 0,364″ | 302 | 335 | 275 | 0 |

Ogni riga usa 718 riordini dei cataloghi sugli stessi tempi. I due ordini esclusi dal conteggio sono quello cronologico e il suo inverso. Si richiedono estremi separati da 8 a 90″, un solo punto per posa intermedia entro 2″ dalla posizione interpolata e residui del moto lineare entro 2″. Una sestina distinta è definita dagli indici dei sei punti nei cataloghi di origine. I riordini sono correlati e il confronto con il residuo osservato è retrospettivo. Il risultato non identifica l’oggetto e non misura la probabilità di falso positivo. S1 rimane in attesa di riconciliazione.

### BKL-051 · Calibrazione 01g4

La verifica offline più rigorosa dei tipi riproduce le 600 statistiche e i 200 conteggi. Su copie in memoria i moduli originali hanno respinto 2.250 alterazioni nella diagnostica e distinto il conteggio intero 10 dal decimale 10,0 nel confronto del risultato finale. Nessuna modifica al lettore operativo.

### BKL-046 · Chiusura e prova di esecuzione

Nel laboratorio Windows, un processo di prova creato sospeso ha restituito codice 0 in tutti e tre i casi. Solo il trasferimento completo seguito dalla ripresa ha prodotto il marcatore atteso. In assenza del trasferimento e con annullamento dopo il trasferimento, il marcatore è rimasto assente. Serve quindi una prova del lavoro svolto oltre al codice di uscita. Il test usa cmd.exe e non qualifica PixInsight o l’ammissione R4.

## 31 dicembre · Continuità del registro S1 e custodia MARS

### BKL-051 · Perché S1 resta in attesa

Tra il primo riferimento nel codice del 15 ottobre e l’inizio della copertura interrogata il 29 novembre restano circa 45 giorni senza una cronologia completa. Il riferimento nel codice non data la prima esecuzione. Gli 83 log di workflow esaminati e gli archivi disponibili non hanno fornito una prova di primo utilizzo del registro. L’assenza di riscontri non dimostra che il registro fosse inutilizzato.

I 107 test di regressione e le 20 ripetizioni mirate verificano il comportamento del software. Per sbloccare S1 serve ancora una fonte indipendente che consenta di riconciliare gli eventuali utilizzi precedenti. Nessuna nuova accettazione scientifica.

### BKL-046 · Perdita del custode dopo il passaggio

In laboratorio il secondo processo ha duplicato i 12 handle prima che il custode principale terminasse con codice 74. I blocchi sono rimasti efficaci durante tre attese scadute e dopo l’uscita ordinaria del processo testimone con codice 0.

La prova copre il passaggio già completato. Restano da verificare la perdita prima del passaggio, la perdita simultanea e il riavvio. Il testimone era Python. La prova non qualifica l’avvio di PixInsight e non concede l’ammissione R4.

## 31 dicembre · BKL-051, sensibilità al riferimento fotometrico

Nei due campi ZTF abbiamo escluso a turno una stella dal calcolo della scala relativa. Nessuna delle 18 stelle di M31 e delle 8 di AT 2022qpg mostra un calo in entrambi gli intervalli in entrambe le bande. Solo 5 e 3 rispettivamente hanno flusso iniziale compreso fra metà e il doppio di quello del bersaglio in entrambe le bande. Questo confronto retrospettivo non misura il tasso di falsi positivi.

Per ogni banda abbiamo riportato sei mappe alla scala della prima notte della sequenza di misura. Abbiamo sottratto una delle tre immagini precedenti oppure la loro mediana pixel per pixel, poi tolto la mediana della differenza sui pixel comuni. Il calo è uno meno il rapporto fra ultimo e primo flusso residuo. La tabella usa la mediana delle tre immagini precedenti. Gli intervalli descrivono la variazione con tutte le stelle e omettendone una alla volta.

| Bersaglio | Calo g | Calo r | Pixel comuni g / r |
| --- | --- | --- | --- |
| M31N 2018-11a | 84,71–84,73% | 82,49–82,54% | 56 053 / 54 219 |
| AT 2022qpg | 69,75–70,26% | 66,24–66,36% | 26 194 / 27 442 |

In tutte le 224 combinazioni di banda, riferimento e stelle il flusso residuo diminuisce a ogni epoca e rimane positivo. Le combinazioni riusano le stesse osservazioni. Il riferimento potrebbe includere luce del transiente. Per M31 in r il calo rispetto al flusso iniziale senza sottrazione era circa 88%. Cambiano anche la copertura e la centratura sul fondo. Il confronto non isola il contributo della galassia. Nessuna accettazione S1 o ammissione R4 deriva da questi risultati.

## 31 dicembre · BKL-051, confronto fotometrico su tre notti

La PR #1358 confronta il flusso di apertura nella stessa posizione, separatamente per banda. La scala relativa deriva dalla mediana dei rapporti delle sorgenti di confronto rispetto alla prima notte. Sottraiamo la mappa successiva dalla precedente, togliamo la mediana del campo e dividiamo per 1,4826 volte la deviazione assoluta mediana. Un valore positivo indica un calo relativo. Il punteggio non misura una probabilità.

| Riferimento | Notti UTC | Controlli | Pixel comuni | g, prima meno ultima | r, prima meno ultima |
| --- | --- | ---: | ---: | ---: | ---: |
| M31N 2008-12a | 8, 9 e 10 novembre 2018 | 18 | 57.673 | 14,76 | 13,04 |
| AT 2022qpg | 7, 12 e 15 agosto 2022 | 8 | 31.335 | 16,78 | 29,19 |

La tabella usa tutti i controlli e la stessa area valida nelle sei immagini di ciascun campo. Il segno resta positivo per tutte le coppie anche omettendo una sorgente di confronto alla volta. I risultati condividono immagini e controlli. Con copertura distinta per coppia il modulo ha riprodotto esattamente le 114 righe archiviate per M31.

Per M31 il confronto iniziale con le immagini del 9 e 10 novembre non raggiunge la soglia congiunta di 5 al centro. Il 9 entrambe le bande la superano, il 10 entrambe scendono sotto soglia. Il [catalogo delle nove di M31](https://ashafter.sdsu.edu/m31_nova_table.html) associa l’eruzione M31N 2018-11a al sistema ricorrente M31N 2008-12a. Le coordinate del catalogo distano 0,81″ dal riferimento usato nel primo recupero. Lo stesso pixel dista rispettivamente 0,96″ e 0,17″ dai due riferimenti. Cinque stime locali su sei sono interne al riquadro di calcolo. La sesta è esclusa. Sono riscontri retrospettivi su oggetti noti. S1 resta a 0/59 e la qualifica nativa rimane aperta.

## 31 dicembre · BKL-046, integrità della consegna locale

La rilettura ha confermato dimensioni e SHA-256 di tutti gli 81 file previsti dal manifest, per 27.582.310.714 byte. I collegamenti NTFS nelle cartelle di preparazione e ripristino riutilizzano file dello stesso volume. La verifica locale lascia aperte la consegna privata, la rilettura remota e l’accettazione scientifica.

## 31 dicembre · BKL-051, concentrazione dopo sottrazione

La PR #1355 introduce una verifica offline. Per ogni picco positivo confrontiamo quattro ritagli scientifici con la mediana delle tre esposizioni precedenti nella stessa banda. Una misura mancante richiede revisione. Conserviamo tutti i picchi, inclusi quelli compatti. NO_VETO indica solo che la forma non ha sollevato obiezioni.

Nel campo ZTF 331 abbiamo riutilizzato 32 posizioni alle magnitudini nominali 18, 19 e 20. I profili empirici provengono dalle stesse immagini. Le 384 iniezioni di questa prova sono distinte dal precedente controllo sul filtro morfologico. Le soglie sono state sviluppate anche su questo campo.

| Profilo | Iniezioni | Mancati | NO_VETO | REVIEW | COMPACT |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gaussiano | 96 | 15 | 18 | 63 | 0 |
| Empirico | 96 | 19 | 18 | 59 | 0 |
| Due pixel orizzontali | 96 | 11 | 0 | 64 | 21 |
| Due pixel verticali | 96 | 12 | 0 | 64 | 20 |

Senza iniezioni, il picco di M31 alle coordinate locali (127, 127) e quello di QPG a (179, 79) ottengono NO_VETO in base a quattro misure ciascuno. Gli altri 14 positivi di M31 richiedono revisione. Su 60 misure di M31, 51 non superano dieci volte il rumore stimato e altre due hanno somma non positiva nel ritaglio centrale. Restano da verificare la selettività su campi indipendenti e il carico di revisione. S1 resta a 0/59.

## 31 dicembre · BKL-046, raggio fotometrico e colore

Abbiamo confrontato i raggi di 4, 6 e 8 pixel con tre gradi di correzione del colore, scegliendo il modello sui quadranti di addestramento. Confrontando le stesse stelle nell’intervallo di colore comune alle nove opzioni, scegliere anche il raggio riduce il residuo assoluto mediano rispetto al raggio fisso di 6 pixel in 0 delle 9 partizioni di M20 e in 3 delle 9 di Orione. Le partizioni si sovrappongono. Restano 398 stelle comuni su M20 e 40 su Orione. Il raggio di 6 pixel rimane il riferimento sperimentale. La calibrazione assoluta e la verifica nativa MARS restano aperte.

## 31 dicembre · BKL-051, recupero delle lacune e falsi positivi

La PR #1352 conserva i picchi primari e usa esposizioni della stessa notte e banda dove manca un valore valido. Su M31 la copertura passa da 52.012 a 56.896 pixel. In 27 posizioni con sorgenti persistenti, alle magnitudini nominali 18, 19 e 20, le stelle sintetiche rilevate passano da 46 a 54 su 81. Anche gli artefatti divisi su due pixel in rapporto 60/40 salgono da 44 a 52 su 81. Il recupero richiede quindi un controllo della classificazione.

Su 35 posizioni di M31 e QPG, prima del recupero, la ricerca ha rilevato 61 stelle e 59 artefatti su 105 iniezioni per tipo. Il filtro sperimentale sull’alone dopo sottrazione ha escluso 52 degli artefatti rilevati, ma anche 13 stelle. Non lo adottiamo.

Nel campo ZTF 331 abbiamo confrontato due esposizioni rosse alternative del 5 luglio 2018 nelle stesse 19 posizioni senza copertura primaria entro tre pixel. Le sorgenti gaussiane sono simulate prima del ricampionamento, senza rumore fotonico aggiuntivo, con punto zero nominale 25. Entrambe le esposizioni recuperano 18 sorgenti a magnitudine 18 e 18,5, tutte e 19 a 19, 15 a 19,5 e nessuna da 20 a 21 a passi di 0,5. A 18 e 18,5 cambia la posizione persa. Il controllo senza iniezioni dà zero recuperi in quelle posizioni. Prima di stimare la completezza occorre distinguere i picchi soppressi per vicinanza da quelli sotto soglia. Le prove sono di sviluppo e lasciano S1 a 0/59.

## 31 dicembre · BKL-046, scelta della correzione di colore

Su immagini DECam in banda r abbiamo confrontato correzioni costanti, lineari e quadratiche rispetto al colore Gaia BP−RP. Nove partizioni spaziali sovrapposte separano la selezione del modello dalla misura del residuo sul quadrante escluso. Su M20 prevale la quadratica in 36 confronti su 36, con residuo assoluto mediano tra 0,03189 e 0,03255 mag sulle 405 stelle comuni. Su Orione, 14 scelte lineari, 13 quadratiche e 9 astensioni per dati insufficienti danno tra 0,09697 e 0,12342 mag sulle 40 stelle comuni. Evitiamo di trasferire automaticamente la correzione di M20 a Orione. Restano da verificare la calibrazione assoluta e il comportamento nativo di MARS.

## 31 dicembre · BKL-051, primo utilizzo del registro S1

Il controllo introdotto con la PR #1347 verifica l’impronta delle evidenze prima di accedere agli oggetti. In memoria abbiamo simulato quattro esiti con otto terne di sviluppo. Quando si perde la conferma del giornale di registrazione, nessuna delle due copie è osservabile. Se manca la conferma della copia di sicurezza, solo quella copia risulta verificabile. Se manca la conferma della copia primaria, entrambe le copie corrispondono, come nella prova ordinaria. In tutti e quattro i casi due letture concordano e il sistema rifiuta la ripetizione della richiesta. L’autorizzazione era simulata.

Abbiamo verificato 157 riscontri locali con 44 impronte distinte. Dei primi, 140 provengono dalle prove di riavvio e 17 dagli archivi di sviluppo e metadati. Abbiamo esaminato anche otto file con estensione ZIP che il lettore respingeva. Quattro contenevano testo e per gli altri quattro abbiamo recuperato il contenuto in memoria verificando CRC e SHA-256.

Le interrogazioni dei log arrivano al 31 dicembre. Per il periodo dal 15 ottobre al 29 novembre manca ancora una cronologia indipendente e continua delle scritture, delle cancellazioni e delle identità abilitate, inclusi i servizi dismessi. Il primo utilizzo resta da dimostrare. Il campione confermativo rimane a 0 terne accettate su 59.

## 31 dicembre · BKL-051, cadenza e morfologia dei candidati

Nei ritagli ZTF del 2018 e del 2022 abbiamo inserito una sorgente gaussiana per volta senza aggiungere rumore fotonico. A magnitudine nominale 20 nelle due bande il rilevatore ha recuperato 28 posizioni su 32 nel primo campo e zero su 32 nel secondo. Nel secondo campo la misura più debole proveniva dal 12 agosto in 31 casi su 32.

Abbiamo mantenuto il 7 agosto e confrontato il 12 con il 15 sulle stesse 31 posizioni idonee. A magnitudine costante 19,5 i recuperi passano da 11 a 23, ma tre sorgenti si perdono. Con magnitudine iniziale 19 e affievolimento di 0,1 magnitudini al giorno i recuperi scendono da 12 a 7. Sui 651 confronti appaiati, 273 riescono con entrambe le cadenze, 52 solo con quella anticipata, 33 solo con quella successiva e 293 con nessuna. Sono 21 simulazioni per posizione. Il riuso delle immagini e dei punti limita l’indipendenza dei risultati.

Il [filtro della PR #1344](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1344) esamina quattro ritagli originali di 17 × 17 pixel. Due picchi isolati bastano per il veto. Un dato mancante o mascherato richiede revisione. Nel controllo su immagini precedenti alla nova, con date diverse per banda e 19.364 pixel comuni, non emergono picchi congiunti. Ecco cosa succede aggiungendo segnali persistenti nelle due bande a sei livelli di luminosità.

| Segnale | Inserimenti | Rilevati con almeno una cadenza | Conservati dopo il filtro |
| --- | ---: | ---: | ---: |
| Stella gaussiana | 192 | 121 | 121 |
| Impulso su un pixel | 192 | 124 | 0 |

Il filtro conserva anche le due nove note. La maschera ZTF esclude a monte otto pixel con bit 7. Esaminando separatamente i dati grezzi, tre dei sette ritagli valutabili segnalano un picco isolato. I pixel segnalati non sono impatti confermati. Manteniamo la maschera e lasciamo aperta la misura dei falsi positivi reali. Nessuna accettazione S1.

## 31 dicembre · BKL-046, selezione fotometrica per crescita del flusso

Su quattro quadranti a rotazione per campo abbiamo filtrato solo le stelle usate per stimare la relazione quadratica con il colore Gaia. La variante esclude valori oltre tre dispersioni robuste nelle differenze di magnitudine fra aperture di raggio 8 e 4 oppure 8 e 6 pixel. Il confronto usa il quadrante escluso e l’intervallo di colore comune ai due modelli.

Il residuo assoluto mediano passa da 0,11275 a 0,12636 mag per 64 stelle di Orione e da 0,03256 a 0,03212 mag per 428 stelle di M20. Un campionamento più grossolano conferma la direzione delle variazioni. Manteniamo la selezione precedente. Restano aperte la calibrazione assoluta e la verifica nativa MARS.

## 31 dicembre · BKL-051, ricerca retrospettiva di due nove in M31

Il [modulo della PR #1340](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1340) riproduce 24 graduatorie su dati [ZTF di IRSA](https://irsa.ipac.caltech.edu/Missions/ztf.html), campo 695, CCD 11, quadrante 1. Campi e date erano scelti conoscendo gli eventi. Le coordinate di catalogo entrano nel confronto entro 3 secondi d’arco dopo il salvataggio dei picchi.

Per banda g e r usiamo tre esposizioni precedenti e due successive, ciascuna di 30 secondi. Dopo l’allineamento e l’uniformazione gaussiana nominale della larghezza stellare, sottraiamo la mediana dei tre riferimenti. Richiediamo un punteggio robusto almeno pari a 5 in tutte e quattro le mappe successive. Il punteggio dipende dal campo e non esprime una probabilità.

| Riferimento | Date successive | Pixel validi congiunti | Posizione fra i picchi | Distanza angolare |
| --- | --- | ---: | ---: | ---: |
| [M31N 2008-12a](https://vsx.aavso.org/index.php?revid=669657&view=detail.top) | 7 e 8 novembre 2018 | 52.012 | 4 su 15 | 0,17″ |
| [AT 2022qpg](https://www.osservatoriomontebaldo.it/nostre-scoperte.html) | 7 e 12 agosto 2022 | 23.310 | 1 su 1 | 0,61″ |

Nel 2018, sugli stessi 52.012 pixel senza uniformazione, la nova era sesta su 25 a 1,08″. Nessun picco congiunto entro il raggio nei controlli precedenti o di segno inverso. I controlli precedenti usano un solo riferimento. Gli altri picchi restano da classificare. I due recuperi non stimano sensibilità o falsi positivi e non cambiano S1, ancora a 0 terne accettate su 59.

## 31 dicembre · BKL-046, controlli MARS prima della calibrazione

In Node con Gaia e SPFC simulati abbiamo verificato 15 scenari di configurazione e tre percorsi del produttore. Se Gaia manca prima di SPFC il flusso si ferma subito. Se manca dopo, il flusso si ferma alla seconda verifica. Solo il caso stabile raggiunge holdCalibration. Restano da verificare il servizio Windows e la calibrazione nativa dopo ammissione R4.

## 31 dicembre · BKL-051, replica sul CCD 16 di ZTF 331

Il modulo [motion_refinement della PR #1335](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1335) ha riprodotto i rapporti del CCD 5. Due altre zone del CCD 5 offrivano solo 3 e 14 posizioni idonee contro le 31 richieste. Sul CCD 16, quadrante 1, abbiamo usato esposizioni distinte della stessa notte del 30 luglio 2018 e riferimenti dell’8 maggio, 14 giugno e 2 luglio. I dati provengono dall’archivio ZTF di IRSA.

| Spostamento in pixel | Confrontabili | Stima intera | Stima corretta |
| --- | ---: | ---: | ---: |
| 1 | 175 | 77 | 93 |
| 2 | 283 | 203 | 253 |
| 4 | 296 | 227 | 287 |
| 7 | 286 | 245 | 283 |
| Totale | 1.040 | 752 | 916 |

Le 310 posizioni delle quattro griglie sono riutilizzate per ciascuno spostamento. Su 1.240 iniezioni mobili, 1.069 hanno superato la selezione iniziale con moto compatibile e 1.040 sono valutabili con entrambi i metodi. Le 916 conferme misurano il risultato sul sottoinsieme confrontabile. Nessuno dei 96 controlli fermi confrontabili selezionati per moto apparente supera il filtro.

Sulle immagini originali, fra 302 traiettorie iniziali, 273 sono valutabili dopo la correzione. L’unica segnalazione supera il filtro in una regione dove il massimo rimane sullo stesso pixel in tutte le 12 esposizioni. Il moto non è confermato. Occorre controllare le sorgenti fisse anche lungo il percorso previsto.

Sottrarre il fondo stellare anche nelle sei esposizioni successive porta le conferme simulate da 902 a 904 su 1.026 confronti comuni. Si guadagnano 19 conferme e se ne perdono 17. La segnalazione reale scompare, ma passa un controllo fermo su 96. I riferimenti condivisi possono correlare gli errori fra scoperta e verifica. Manteniamo il metodo precedente come confronto di sviluppo. Resta da verificare una notte indipendente.

Il client della [PR #1334](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1334) confronta due letture private sotto custodia esterna, incluse le generazioni delle copie. La concordanza richiede comunque revisione manuale. Restano aperte la ricostruzione del primo utilizzo del registro operativo e la validazione S1.

## 31 dicembre · BKL-046, vicinanza delle stelle Gaia

Nel confronto sul CCD 36 DECam abbiamo escluso una stella se una seconda sorgente del catalogo Gaia selezionato cadeva entro 16 pixel all’epoca osservata. Sulle stesse 339 stelle di M20 il residuo assoluto mediano del modello locale passa da 0,0361 a 0,0359 magnitudini. In Orione il filtro non esclude sorgenti e le 70 stelle confrontabili mantengono 0,0986 magnitudini. Il test non misura l’effetto di vicine assenti dal catalogo. Restano aperte la calibrazione assoluta e la qualifica nativa MARS.

## 31 dicembre · BKL-051, verifica del moto sul campo ZTF 331

Sul campo ZTF 331 (CCD 5, quadrante 1, banda g, 30 luglio 2018) nessuna delle 395 traiettorie iniziali con spostamento diverso da zero ha superato tutti i controlli sulle immagini originali. La stima corretta modifica 161 traiettorie. Si possono valutare tutti i controlli per 302 traiettorie dopo la correzione, 298 prima e 298 con entrambi i metodi. Le posizioni mascherate o prive di supporto completo restano indeterminate. Il risultato non esclude la presenza di asteroidi.

La ricerca usa tre esposizioni con riferimenti di marzo. Una stima quadratica locale delle posizioni iniziale e finale usa solo le tre immagini di scoperta e conserva la soluzione intera se il massimo è incerto o la correzione supera un pixel per coordinata. Su sei esposizioni successive si confronta la somma lungo la previsione con le 720 permutazioni delle posizioni. Il criterio esplorativo richiede un rango entro i primi sette e un segnale medio superiore a entrambe le alternative ferme agli estremi. Il rango non è una probabilità di scoperta.

Con sorgenti deboli simulate sulle immagini, quattro griglie di sviluppo per 61 posizioni complessive e quattro spostamenti, il confronto riguarda solo i recuperi iniziali compatibili col moto noto e valutabili con entrambi i metodi.

| Spostamento in pixel | Confrontabili | Stima intera | Stima corretta |
| --- | ---: | ---: | ---: |
| 1 | 32 | 13 | 16 |
| 2 | 49 | 34 | 38 |
| 4 | 52 | 41 | 49 |
| 7 | 50 | 41 | 46 |
| Totale | 183 | 129 | 149 |

La correzione recupera 30 conferme e ne perde 10. Nessuno dei 13 controlli fermi selezionati per moto apparente supera la verifica. Le posizioni sono riutilizzate fra spostamenti. Servono verifiche su campi indipendenti, soprattutto per il moto di un pixel. Nessuna accettazione S1 o qualifica di produzione.

## 30 dicembre · BKL-051, rilettura del registro S1

Con il client della [PR #1327](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1327) la rilettura ha confermato i 16 identificativi attesi nella copia del registro di laboratorio. Togliendo a turno un identificativo in copie separate, tutte le 16 verifiche hanno respinto il registro incompleto. La prova riguarda la coerenza dei record dopo il consumo. Rimane da dimostrare il primo utilizzo del registro operativo.

Per il periodo dal 15 ottobre al 28 novembre 2026 UTC abbiamo confrontato i percorsi selezionati nei rami, nelle pull request e nei tag raggiungibili con la storia del ramo principale. Fra 103 versioni di file distinte assenti dalla storia principale esaminata, cinque definiscono il percorso dello stato della campagna. Questa ricerca per percorso e parole chiave non documenta l’esecuzione né esclude accessi precedenti. Nessuna terna S1 accettata.

## 30 dicembre · BKL-046, trasferimento della calibrazione tra campi

Sulle immagini DECam in banda r abbiamo confrontato la relazione quadratica tra colore Gaia DR3 BP−RP e G + 2,5 log10 del flusso entro sei pixel con quella ricavata sull’altro campo e corretta per uno scarto mediano locale. A turno abbiamo escluso un quadrante dal calcolo dei parametri locali, scarto compreso. La valutazione include solo colori coperti da entrambi i modelli dopo il filtraggio dei residui.

| Campo valutato | Stelle incluse | Escluse | Errore assoluto mediano locale (mag) | Trasferito (mag) | Stelle con errore locale minore |
| --- | ---: | ---: | ---: | ---: | ---: |
| M20 | 346 | 87 | 0,036 | 0,140 | 294 |
| Orione | 70 | 2 | 0,099 | 0,270 | 49 |

Il modello locale riduce l’errore mediano in sette quadranti su otto. Nel quadrante di Orione con x ≥ 1023 e y < 2047, sulle 19 stelle incluse, il trasferimento ottiene 0,193 mag contro 0,203 mag del modello locale. Prima di riutilizzare i coefficienti su un altro campo occorre quindi verificare anche la distribuzione spaziale dei residui. Il confronto esplorativo non stabilisce una calibrazione assoluta e non qualifica MARS in PixInsight.

## 30 dicembre · BKL-051, terna isolata e motivi di arresto

Il client della [PR #1324](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1324) ha completato tre acquisizioni e tre rilasci in un registro R4 isolato. I processi testimone sono reali, i dati scientifici e i ruoli di servizio sono simulati. Il terzo avvio segue il consumo della ricevuta di 13,774 secondi in questa prova. Il valore non determina il margine di produzione. Verificate sette firme di laboratorio e dodici rifiuti per ruolo errato. Nessuna terna accettata in S1.

La [PR #1323](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1323) verifica il rollback per ciascuno dei 16 identificativi e sei scambi tra terne. In replica, interrompendo Node prima o dopo il commit, il registro contiene rispettivamente 0 o 16 identificativi. In entrambi i casi un nuovo processo Python rifiuta la riapertura. La mancanza di una risposta richiede riconciliazione.

Durante il dispatch il worker tenta di conservare il primo motivo temporale in `review-time-stop.json`. Se manca tempo prima della seconda ammissione, il primo rilascio resta valido. Se la validità scade dopo la seconda ammissione ma prima dell’avvio, la seconda prenotazione resta trattenuta. Il diagnostico non autorizza il rilascio.

**Residui ZTF a un pixel.** Delle 83 associazioni senza attribuzione, 51 ricorrono entro 0,25 pixel in entrambe le immagini rispetto a 19 coppie originali distinte. Altre 17 rispettano la tolleranza sulle posizioni ma superano quella sul vettore, 9 distano al massimo 3 pixel dalle posizioni simulate e 6 restano fuori da questi gruppi. Fra queste ultime, tre avevano una coppia compatibile entro un pixel prima del vincolo di unicità. Nessuna identificazione astronomica deriva da questo conteggio.

## 30 dicembre · BKL-046, raggio e larghezza delle sorgenti

Prima della prova nativa MARS abbiamo aggiunto profili gaussiani a posizioni note su due immagini DECam in banda r. Ogni campo usa 465 posizioni per due larghezze a metà altezza, senza rumore fotonico aggiuntivo. Il flusso inserito vale 500 volte la dispersione robusta locale del fondo. La tabella mostra il 90° percentile dell’errore assoluto percentuale sul flusso inserito con fondo mediano. Sono escluse le posizioni con un pixel oltre otto dispersioni sopra la mediana originale entro otto pixel dal centro.

| Campo | Posizioni | Larghezza (px) | Raggio 4 px | Raggio 6 px | Raggio 8 px |
| --- | ---: | ---: | ---: | ---: | ---: |
| Orione | 458 | 3 | 8,57% | 16,33% | 24,09% |
| Orione | 458 | 5 | 23,01% | 17,06% | 24,19% |
| M20 | 427 | 3 | 7,69% | 15,25% | 24,33% |
| M20 | 427 | 5 | 22,70% | 16,00% | 24,30% |

Tra i tre raggi provati, il minimo passa da 4 a 6 pixel per i profili più larghi in entrambi i campi. Restano da verificare la risposta su stelle reali e la calibrazione assoluta. Nessun parametro operativo è stato modificato.

## 30 dicembre · BKL-051, sensibilità al moto lento

**La soglia adattiva resta sperimentale.** Sul campo ZTF 382 (3 aprile 2018, filtro g, CCD 1, quadrante 1) abbiamo aggiunto a due immagini reali sorgenti con profilo di Moffat (beta 3, finestra di 13 per 13 pixel) e rumore di Poisson. Per rilevarle abbiamo usato un filtro gaussiano. Nella prima zona abbiamo scelto il fattore 2,5 massimizzando i recuperi a un pixel con al massimo l’1% di passaggi stazionari su 462 prove. Sulla porzione di controllo della stessa zona passano 5 casi stazionari su 390 (1,28%). Il criterio di sviluppo quindi non tiene ovunque.

Prima di scaricare la seconda zona delle stesse esposizioni abbiamo fissato il fattore. La tabella riporta quante sorgenti superano il filtro e rispettano il confronto con le posizioni simulate. A zero pixel ogni passaggio è indesiderato. Ogni riga riusa 261 posizioni a tre intensità, per 783 prove correlate.

| Spostamento (pixel) | Fissa 0,75 pixel | Adattiva 2,5 | Adattiva 3 |
| ---: | ---: | ---: | ---: |
| 0 | 43 | 5 | 0 |
| 1 | 439 | 392 | 335 |
| 2 | 506 | 499 | 489 |
| 4 | 503 | 503 | 503 |
| 7 | 487 | 487 | 487 |

A un pixel il passaggio dalla soglia fissa al fattore 2,5 perde 6 recuperi al livello debole e 52 a quello intermedio, guadagnandone 11 al livello forte. Proprio al livello forte compaiono 4 passaggi stazionari prima assenti. I livelli corrispondono a flussi integrati di 40, 100 e 300 volte la dispersione del fondo della prima immagine, con correzione fotometrica sulla seconda.

Il confronto usa le posizioni note per il punteggio. Restano da verificare altre condizioni di osservazione e le associazioni alla cieca. Nessuna modifica alla soglia operativa o all’accettazione S1.

**Associazione senza posizioni suggerite.** Sulla seconda zona già studiata abbiamo formato tutte le coppie entro 8 pixel dopo il filtro, conservando solo quelle con un unico abbinamento in entrambe le direzioni. A un pixel di moto simulato il fattore 2,5 conserva 469 coppie su 554, sommate sui tre livelli. Solo dopo la selezione abbiamo confrontato le posizioni entro 1,5 pixel e il vettore di moto entro un pixel. Corrispondono alle iniezioni 386 coppie, contro 392 recuperi prima del vincolo di unicità. Le altre 83 restano senza attribuzione. Anche le immagini originali senza aggiunte danno 22 coppie univoche. Il conteggio non misura la purezza su cielo nuovo.

## 30 dicembre · BKL-051, copertura e associazioni di Atami

**Correzione del conteggio preliminare di aprile.** Dei dieci controlli traslati, tre erano fuori dal sensore e uno era parziale. Il risultato preliminare di zero su dieci va scartato. Nella nuova griglia del campo ZTF 332, 18 aree su 215 (8,4%) contengono almeno una coppia compatibile. Le 19 coppie richiedono ulteriori verifiche. La frequenza riguarda aree della stessa coppia di esposizioni, senza classificazioni indipendenti.

La traiettoria quadratica usa sei rilevamenti di marzo in banda g. Sul campo noto, la sequenza di riferimento è prima tra 111 per scarto quadratico medio delle sei predizioni, ciascuna calcolata escludendo una posizione (0,843″). La selezione fotometrica esplorativa a rapporto 3 e soglia 5 conserva due sequenze. Le due esposizioni del 10 aprile in banda r erano escluse dal calcolo ma già note. La posizione prevista sbaglia di circa 49″. Lo spostamento misurato in 20,35 minuti è 6,96″ e differisce dal vettore previsto di 0,50″.

La ricerca entro 60″ dalla prima posizione prevista accetta uno scarto sul movimento fino a 1″ ed esclude sorgenti ricorrenti entro 1″ con segnale/rumore almeno 4 e flag nullo. Solo Atami rimane nel campo di riferimento. Per i controlli si usano passi di 200″. In entrambe le esposizioni si verifica il bordo di due cerchi di raggio 94″ con margine di almeno 5 pixel rispetto agli estremi del catalogo. Questa verifica geometrica non rileva tutti i pixel difettosi.

| Campione | Combinazioni prima del taglio sul moto | Coppie compatibili | Dopo esclusione delle controparti deboli | Dopo controllo del flusso |
| --- | ---: | ---: | ---: | ---: |
| 332, aprile, 215 controlli | 83 968 | 19 | 10 | 8 |
| 382, marzo, 210 aree | 2 857 | 1 | 1 | 0 |
| 382, aprile, stesse 210 aree | 1 352 | 0 | 0 | 0 |

Nove coppie del campo 332 hanno almeno una controparte debole entro 1″. Il controllo finale conserva scarti assoluti del logaritmo del rapporto di flusso fino a tre volte la dispersione combinata. Il centro è la mediana dei logaritmi su sorgenti isolate e la scala combina 1,4826 volte la deviazione assoluta mediana con gli errori relativi dei due flussi in quadratura. Il campo 382 usa lo stesso vettore di spostamento con intervalli e banda diversi. Le differenze di densità impediscono di interpretare i conteggi come misura diretta dell’efficacia. Nessuna soglia è qualificata per la produzione.

### Tempo residuo S1

La [PR #1317](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1317) controlla il tempo rimasto prima di ogni acquisizione e avvio. Il pacchetto di 28 file ha superato sei casi con timeout invertiti di 7 e 13 secondi. Una terna isolata con testimoni e margine sperimentale di 47,031 s ha completato tre rilasci. Il terzo controllo di avvio è avvenuto 13,829 s dopo il consumo. Il margine deriva dai tempi osservati in replica e resta da qualificare con i servizi Windows. Nessuna ammissione canonica. S1 resta a 0 terne accettate su 59.

## 30 dicembre · BKL-046, raggio di apertura in M20

Con raggi di 4, 6 e 8 pixel la differenza mediana percentuale fra i due fondi descritti sotto è rispettivamente 0,166%, 0,264% e 0,414% per le 488 stelle isolate e 0,903%, 1,231% e 1,670% per le 23 con picchi vicini. Abbinando ciascuna di queste ultime alla stella isolata più simile per flusso a 6 pixel, entro un fattore 1,10, si ottengono 23 coppie con 22 controlli distinti. A 6 pixel la differenza è maggiore per la sorgente con picchi vicini in 18 coppie. La mediana degli scarti appaiati è 0,678 punti percentuali. Campione di sviluppo con riuso di un controllo. Restano aperti il confronto con un riferimento indipendente e la prova nativa MARS.

## 30 dicembre · BKL-051, firme S1 e custodia

Il client ha riconosciuto quattro prove di possesso con chiavi effimere. Ha respinto 14 casi di prova mancante, scambiata, alterata o fuori tempo. In un secondo controllo ha respinto 14 casi relativi al piano, al registro e alla validità della richiesta. Un processo separato ha verificato le quattro firme archiviate e ricalcolato l’impronta che lega la richiesta al registro simulato.

Il [test di regressione #1313](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1313) scambia nei due sensi prove di possesso e approvazioni per ARB, RQ e Owner. Nessuno dei sei scambi consuma identificativi. La sequenza valida ne registra 16 una sola volta. ARB e RQ hanno approvato la pubblicazione del test. Restano da verificare i servizi Windows in replica e la catena operativa. Nessuna richiesta R4 in queste prove. S1 resta a 0 terne accettate su 59.

## 30 dicembre · BKL-046, effetto delle sorgenti vicine

Su immagini DECam in banda r, la scelta del fondo modifica il flusso misurato entro un raggio di 6 pixel. Il confronto usa la mediana in una corona da 9 a 11,5 pixel e un piano locale con esclusione iterativa degli scarti. La metrica è la mediana di 100 × |flusso con mediana / flusso con piano − 1|. Sulla sola griglia di 64 pixel a 8 sigma, la presenza di un altro picco nel quadrato di 19 × 19 pixel distingue i due gruppi.

| Campo | Senza altro picco | Con altro picco |
| --- | --- | --- |
| M20 | 488 stelle, 0,264% | 23 stelle, 1,231% |
| Orione | 78 stelle, 0,156% | Una sola stella, confronto insufficiente |

Tre sorgenti di M20 al bordo sono escluse. Le 505 stelle comuni alla precedente analisi su più griglie hanno conservato coordinate e rapporti di flusso tra aperture. Per M20 conviene riportare i risultati separando i due gruppi. La differenza osservata non dimostra quale fondo sia più accurato. La prova nativa MARS resta aperta.

## 30 dicembre · BKL-051, Atami e sorgenti sovrapposte

**Diagnostica di sviluppo.** Restano zero terne S1 accettate su 59. Questa analisi offline usa cataloghi e ritagli pubblici [ZTF](https://irsa.ipac.caltech.edu/Missions/ztf.html) e le effemeridi [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) per 1139 Atami da Palomar (I41). I campi erano già noti. Le effemeridi hanno guidato la scelta delle esposizioni supplementari e il confronto finale. Il calcolo delle associazioni ha usato le posizioni di catalogo e gli orari nominali. Rimane aperta la verifica dell’orologio.

Nella seconda esposizione della terna storica, la sorgente selezionata a circa 15″ dalla previsione ricompare nella stessa posizione. Il catalogo PSF contiene una sorgente distinta a 0,137″ dalla previsione, con rapporto segnale/rumore 4,16. La terna di riferimento è quarta su 25 per scarto dal moto lineare.

Estendendo la ricerca alle tre immagini del 28 e 29 marzo 2018, solo 7 delle 25 terne avevano candidati nella ricerca del 29 marzo. Il veto per vicinanza entro 1,5″ nella coppia del 28 marzo perde la sequenza di riferimento per una coincidenza a 0,53″. Rimane una sequenza errata. Senza veto restano 111 sequenze. Conservando anche le sorgenti vicine con un aumento significativo di flusso, restano due sequenze e quella di riferimento è prima per scarto quadratico complessivo. Le 12 combinazioni di rapporto minimo (2, 3, 5, 8) e significatività nominale (3, 5, 8) concordano. Nei dieci controlli con traslazioni restano 22 associazioni complessive, nessuna con scarto pari o inferiore a quello di riferimento. Questi controlli sullo stesso campo non stimano il tasso di falsi positivi in produzione.

Sul campo ZTF 382, in due immagini del 30 marzo, abbiamo simulato sorgenti a mezzo pixel da stelle presenti. Con flusso aggiunto triplo rispetto al flusso in apertura e confronto con la stessa immagine prima dell’aggiunta, il rilevatore sperimentale segnala 316 casi su 316. Confrontando i picchi con l’altra esposizione ne segnala 268. Sono 158 posizioni con corrispondenza reciproca, ciascuna provata con due profili. Delle altre 13 posizioni, 12 hanno pixel mascherati nell’apertura di riferimento e una ha un picco sotto soglia.

**Indicazione per lo sviluppo.** Prima di classificare una sorgente senza controparte, verificare copertura, maschera e flusso nella posizione attesa. Conservare i casi ambigui per il controllo. Restano da verificare su dati separati la selezione delle soglie e la catena nativa con ammissione R4.

## 30 dicembre · BKL-051, tempo disponibile per la terna S1

**Terne scientifiche accettate 0 su 59.** Il client Python e Node confronta la durata residua delle autorizzazioni con la somma dei timeout delle prime due esecuzioni e del margine approvato fino al terzo avvio. Il client verifica ordine e impronte di tutti e tre i piani. Prima di ogni acquisizione e avvio ricontrolla la scadenza dopo la lettura delle evidenze. I dettagli sono nelle PR #1304, #1305, #1306 e #1307.

Se il margine viene meno prima della conferma della transazione, il registro annulla le nuove scritture. Dopo la conferma, i 16 identificativi rimangono consumati. Se il mandato scade dopo la prenotazione e prima dell’avvio, il processo non parte. Nella replica R4 la prenotazione è rimasta trattenuta e ha impedito un’altra acquisizione. Il recupero richiede un’ispezione.

In quattro prove con processi testimone sono passati 14,468, 16,260, 16,985 e 65,938 secondi dal consumo al controllo del terzo avvio. Le configurazioni differivano. Nell’ultima, fuori dal checkout, i 28 secondi stimati sono stati insufficienti, anche se la validità residua iniziale era di 81,084 secondi. Il pacchetto di 25 file Python, due moduli Node e una libreria PJSR è rimasto invariato. Il simulatore ha usato 13 moduli di supporto separati. Questi tempi non determinano il margine di produzione.

Il supervisore 238 ha completato la replica locale in 30,4 secondi, separando la preparazione (massimo 25 secondi) dalla finestra di 20 secondi per le firme temporanee. Ha respinto il cambio di identità Owner. ARB e RQ hanno autorizzato una sola prova con servizi temporanei in sessione 0. Restano da verificare i token reali, la configurazione operativa e l’ammissione R4.

## 30 dicembre · BKL-046, fotometria prima di MARS

Per ogni campo abbiamo misurato le stelle Gaia comuni alle nove configurazioni sulle immagini originali DECam. Le aperture hanno raggi di 4, 6 e 8 pixel. Per stimare il fondo abbiamo confrontato la mediana e un piano locale con esclusione iterativa dei valori anomali nello stesso anello da 9 a 11,5 pixel.

| Campo | Stelle | Mediana dei rapporti di flusso 6/8 con piano locale | Scarto assoluto relativo tra stime del flusso a 6 pixel, 95° percentile |
| --- | --- | --- | --- |
| Orione | 72 | 92,20% | 1,15% |
| M20 | 433 | 88,35% | 1,58% |

Lo scarto relativo usa come denominatore il flusso misurato con il piano locale. Per il confronto dopo MARS occorre mantenere separati i campi e usare le stesse stelle e aperture. Questi rapporti non misurano il flusso totale e non convalidano l’elaborazione nativa.

## 30 dicembre · BKL-051, conferma congiunta dei quattro ruoli S1

Nella replica locale il supervisore ha seguito quattro processi Windows con identità di servizio simulate e chiavi temporanee. Con le quattro conferme valide il gruppo si è chiuso con quattro uscite a codice zero. Cambiando l’identità Owner prima della firma finale, tre risposte non sono bastate. Il gruppo è rimasto trattenuto e il processo Owner è uscito con codice 11. In entrambi i casi i gruppi di processi monitorati sono rimasti senza processi attivi.

Il passo successivo è ripetere la verifica con servizi temporanei e token ristretti in sessione 0. La replica locale non concede l’ammissione R4. Terne S1 accettate **0 su 59**.

## 30 dicembre · BKL-046, confronto astrometrico con Gaia DR3

Per le due immagini DECam in banda r del CCD 36 conviene conservare i coefficienti di distorsione TPV. Usando la sola proiezione TAN si perdono quasi tutte le associazioni con [Gaia DR3](https://gea.esac.esa.int/archive/). Abbiamo variato il lato dei blocchi per la stima del fondo (32, 64 e 128 pixel) e la soglia sul rumore locale (6, 8 e 10 volte la stima robusta).

| Campo | Associazioni TPV nelle 9 configurazioni | TAN | Stelle Gaia comuni alle 9 | Scarto mediano TPV |
| --- | --- | --- | --- | --- |
| Orione | 72–82 | 1 | 72 | 0,052–0,054″ |
| M20 | 463–500 | 14–15 | 433 | 0,045–0,046″ |

Con blocchi di 64 pixel e soglia 8, il 95° percentile dello scarto è più alto nella fascia esterna (un ottavo per lato). In Orione vale 0,109″ su 37 associazioni contro 0,084″ su 41 interne. In M20 vale 0,109″ su 249 contro 0,095″ su 239. Nel confronto nativo conviene quindi riportare separatamente bordi e centro. Le nove configurazioni riusano le stesse immagini. Gli scarti riguardano solo le stelle associate e non certificano la precisione assoluta o la validazione nativa di MARS.

## 30 dicembre · BKL-051, rilascio S1 e identità dei servizi

**Restano da accettare tutte le 59 terne S1.** Su DSG-Shared tre processi testimone hanno completato il ciclo in un registro isolato. Il client ha tenuto aperti i documenti di revisione e le evidenze di custodia durante il rilascio. Windows ha respinto 90 aperture concorrenti in scrittura o cancellazione su 8, 15 e 22 file nelle tre fasi. La nuova ricevuta viene riletta dopo la scrittura. Il coordinatore deve ancora garantire il blocco esclusivo del registro.

| Interruzione simulata | Riscontro sotto blocco nella replica | Decisione del client |
| --- | --- | --- |
| Comando perso prima della consegna | Prenotazione ancora presente | Stop senza ripetere |
| Risposta persa dopo il rilascio | Rilascio registrato con uscita zero | Stop senza avanzare |

La catena di prova ha verificato quattro ruoli con chiavi effimere e identità simulate. La transazione registra insieme 16 identificativi, applica la prima scadenza e respinge lo scambio di ricevute tra il percorso storico e quello di servizio. Sono passati 14 test Node e 14 Python. In una replica il client ha respinto la ricevuta prima dell’ammissione. In un controllo separato Node ha letto un orario precedente a Python in 28 casi su 400, con uno scarto massimo di 1 ms. Il test di sincronizzazione ha rispettato la soglia temporale in tutti i 400 casi e respinto un orario futuro. La causa del primo arresto resta da confermare.

La configurazione F06 installata esclude le nove operazioni S1 delle tre repliche esaminate. Prima delle prove native servono la verifica dei servizi Windows effettivi, l’impronta di attivazione attestata da una fonte indipendente, la continuità dello storico e una nuova ammissione R4. Le modifiche sono nelle PR [1296](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1296), [1297](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1297), [1298](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1298) e [1299](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1299).

## 30 dicembre · BKL-046, candidata MARS per Orione e M20

Il confronto con la VM ha confermato PixInsight e quattro librerie. La copia candidata aggiorna le impronte di CURRENT.json, MANIFEST-R4.json e coordinator.py. Il descrittore V2 conserva il riferimento alla libreria precedente e indica quale libreria Gaia/XSPD utilizzare per il profilo isolato 221.

Le 18 sorgenti hanno riprodotto la libreria prevista. Due assemblaggi con dati di prova hanno prodotto lo stesso script. Il controllo ha respinto piano precedente, manifest precedente, perdita di custodia, processo padre diverso e impostazioni alterate. ARB e RQ hanno approvato la bozza offline. Restano da verificare la configurazione effettiva del profilo e il servizio di autorizzazione, revisionare il piano operativo e ottenere l’ammissione R4. La prova non misura la qualità delle immagini.

## 30 dicembre · BKL-051, effetto del fondo sulle coppie in movimento

**Per le coppie 4:1 a 2″ migliora la stima della separazione, ma aumentano i falsi positivi sulle sorgenti singole.** Il confronto riguarda sorgenti simulate su due campi reali di sviluppo del CCD 19. Il campione S1 resta a 0 terne accettate su 59.

Su 120 posizioni, 46 nel primo campo e 40 nel secondo hanno almeno il 95% di pixel validi in ciascuno dei cinque ritagli da 45 × 45 pixel. Le coppie simulate si muovono in parallelo, con separazione trasversale e flusso totale fisso. Il ritaglio segue la posizione prevista con errori simulati agli estremi della traiettoria (0,3″ per asse). Le esposizioni 0, 2 e 4 selezionano il modello. Le esposizioni 1 e 3 ne controllano il punteggio, lasciando libere ampiezza e larghezza. Si richiedono incrementi di almeno 16 e 9 nei rispettivi gruppi.

| Modello | Coppie segnalate a 2″ e rapporto 4:1 | Separazione esatta sulla griglia | False coppie su sorgenti singole |
| --- | ---: | ---: | ---: |
| Luminosità uguali | 1/86 | 1/86 | 0/86 |
| Cinque rapporti di flusso | 39/86 | 10/86 | 2/86 |
| Cinque rapporti e cinque scostamenti trasversali | 47/86 | 47/86 | 4/86 |

Il terzo modello orienta la normale alla traiettoria usando la trasformazione delle coordinate celesti e ottimizza anche il centro della sorgente singola. Le modifiche sono state provate insieme. Con componenti di uguale luminosità il secondo e il terzo modello misurano entrambi la separazione esatta in 84 casi su 86 a 2″.

I quattro falsi positivi si concentrano nel secondo campo. Impostando il centro simulato esatto come riferimento iniziale, tre persistono. Mescolando quattro volte i pixel validi del fondo in ciascuna posizione si osservano due falsi positivi su 344 ripetizioni, uno per campo. Le ripetizioni riutilizzano gli stessi ritagli. La correlazione locale raggiunge picchi elevati anche in posizioni senza falsi positivi. Prima di scegliere una soglia occorre verificare il metodo su campi indipendenti. Nessuna soglia operativa è cambiata.

### Prove dei servizi Windows

Per S1, ARB e RQ hanno approvato il collaudo temporaneo di quattro servizi. Il piano locale ha respinto 40 configurazioni difformi. L’osservatore simulato ha accettato quattro casi e respinto venti anomalie. Le prove con chiavi temporanee in processi ordinari non dimostrano la custodia nei servizi Windows. Restano da eseguire sia la replica S1 sia la replica separata a tre servizi per MARS di BKL-046. Nessuna di queste verifiche concede l’ammissione R4.

## 30 dicembre · BKL-051, custodia delle tre esposizioni

**S1 resta a 0 terne accettate su 59.** Le modifiche #1288–#1293 collegano tre piani alle firme ARB, RQ e Owner e verificano separatamente il ruolo del supervisore. In replica, il coordinatore ha osservato tre processi testimone distinti e ha rilasciato ciascuna prenotazione dopo la relativa uscita con codice zero. Il secondo consumo della stessa richiesta è stato respinto prima di acquisire una nuova prenotazione.

La prova ha usato un registro isolato e chiavi temporanee. Quattro processi ordinari hanno dimostrato il possesso delle rispettive chiavi e il controllo ha respinto le firme della prima sfida dopo il cambio del nonce. Resta da verificare la custodia nei servizi Windows e autorizzare S1 su R4. La configurazione F06 serie 01g4 copre solo le operazioni F06. Non sono state elaborate immagini S1.

## 30 dicembre · BKL-051, coda e terne di immagini

**Le 59 terne simulate verificano la capacità del registro. Il campione S1 resta a 0 terne accettate su 59.** La prova in memoria ha registrato 177 lavori e 415 eventi, senza qualificare controlli scientifici.

| Modifica | Verifica | Limite |
|---|---|---|
| PR #1279–#1283, registro e coda | Il worker riceve la prenotazione una volta sola. Una lettura incoerente della generazione blocca la decisione. | Simulazioni locali, senza scritture cloud. |
| PR #1284–#1285, accessi HTTP | L’Owner prepara la richiesta e il worker prenota. Dopo una risposta persa, si conserva il tentativo senza reinviarlo. | Le rotte richiedono attivazione esplicita. Conservare la directory e gli identificativi. |
| PR #1286, terne | Sette identificativi distinti per la decisione iniziale, tre prenotazioni e tre chiusure. Il worker verifica le ricevute prima di avanzare e alla fine. | Supervisore simulato. Il comando autonomo di esecuzione rifiuta l’avvio anche con il flag esplicito. |

I test locali di riavvio hanno interrotto il processo durante la persistenza. Dopo la cancellazione verificata, i lavori mai avviati possono essere chiusi. I lavori già prenotati restano trattenuti. Un server HTTP locale ha simulato la perdita della risposta dopo la scrittura con SDK reale. Nessuna di queste prove dimostra la custodia storica dei dati.

Per la riproduzione consultare il contratto CAMPAIGN_INPUT_ARCHIVE.md e i test in tools/scientific_transients. ARB e RQ hanno approvato la pubblicazione offline dei componenti HTTP, di prenotazione e delle terne. Restano aperti la verifica della custodia storica, il collegamento al supervisore R4 e la validazione sui dati riservati. La PR #1278 integra il raggruppamento delle tracce descritto nella sezione sul CCD 19.

## 30 dicembre · BKL-046, controllo finale della replica MARS

Il verificatore v4 ha riconosciuto tre nomi di servizio assenti e respinto un servizio presente e quattro errori simulati. Per i permessi ha accettato il descrittore atteso e respinto sei varianti. Il controllo in sola lettura prepara la verifica della rimozione dei servizi temporanei. Resta da eseguire la replica con tre servizi in sessione 0 e osservatore v5. Nessuna qualifica di produzione deriva da questo controllo.

## 30 dicembre · BKL-051, tracce simulate sul CCD 19

Su due campi DECam di sviluppo abbiamo inserito 60 oggetti per campo in cinque pose da 900 secondi. Una seconda serie ha riusato i fondi con posizioni nuove e profili gaussiani di larghezza variabile. Nessun rumore di Poisson aggiunto alle sorgenti.

| Profilo | Iniezioni | Mediana iniziale | Stima sulle cinque pose | Duplicati rimossi | Tracce finali senza corrispondenza |
|---|---:|---:|---:|---:|---:|
| Uniforme | 120 | 50 | 55 | 16 | 4 |
| Variabile | 120 | 46 | 49 | 14 | 5 |

Per contare un recupero richiediamo uno scarto massimo di un secondo d’arco in tutte le pose. Il raggruppamento richiede lo stesso limite fra ogni coppia del gruppo e conserva la traccia con somma minima delle distanze massime dalle altre. Dei 164 candidati, 21 non hanno una stima valida. I 143 validi diventano 113, conservando i medesimi 104 oggetti. Ai flussi 20, 40, 80 e 160 volte la dispersione robusta del pixel i recuperi sono 1, 17, 44 e 42 su 60 rispettivamente.

Le sorgenti simulate distano oltre 22 secondi d’arco fra loro. In una prova separata sulle sole coordinate, con due traiettorie parallele distanti un secondo d’arco e dispersione gaussiana di 0,3 secondi d’arco per asse agli estremi, 59 prove su 250 mescolano i due oggetti e 139 frammentano almeno un oggetto in più gruppi. In 58 prove accadono entrambe le cose. Questi risultati esplorativi non misurano il tasso di falsi positivi e non qualificano S1.

## 30 dicembre · BKL-051, storico di sviluppo TC4 e DECam

Abbiamo confrontato i file TC4 con 230 documenti JSON in 26 archivi di sviluppo R08. I 54 elenchi di metadati corrispondono a 28 sequenze distinte da dieci pose. Le 280 immagini hanno identificativi e impronte concordi. Nessuna impronta di file coincide con quelle delle 177 immagini candidate S1. Una sola sequenza inizia con le tre immagini del manifest TC4 esaminato. Le altre pose restano nell’inventario di sviluppo senza attribuire loro registrazioni ipotetiche.

In memoria abbiamo inserito la terna TC4 prima delle otto terne DECam, per un totale di 23 immagini distinte. L’ordine è ipotetico. Nessuna corrispondenza con la proposta S1 per riferimento di esposizione, impronta del file o impronta dei metadati. Restano da dimostrare la completezza dello storico e l’indipendenza del campione.

Il test del worker simula identità e autorizzazioni. Prima del consumo ha respinto nove omissioni, nove duplicazioni e 36 scambi di posizione. Abbiamo ripetuto le stesse 54 varianti in quattro scenari, per 216 controlli. Con il lotto intatto abbiamo simulato il successo e la perdita della risposta dopo la scrittura del giornale, della copia di recupero o della copia primaria. Il tentativo ripetuto non ha aggiunto scritture. Nessuna richiesta al registro di produzione.

## 30 dicembre · BKL-046, diritti di lettura dei processi MARS

Quattro processi Windows temporanei hanno modificato solo i propri permessi. Nei tre casi con interrogazione limitata, la v4 ha ricevuto accesso negato mentre la v5 ha verificato identità, ricevuta e uscita con codice zero. Quando anche l’interrogazione limitata era negata, la v5 non ha emesso conferma e il testimone è uscito con codice 9.

Il test usa lo stesso account interattivo e simula lo stato del gestore dei servizi Windows (SCM). Riproduce un meccanismo compatibile con l’errore precedente. Per stabilirne la causa nel contesto reale resta da verificare la replica con tre servizi separati in sessione 0.

## 30 dicembre · BKL-051, ricerca da due rilevamenti sul CCD 19

Il confronto con lo stesso tratto di cielo nelle altre pose porta la traiettoria compatibile con **2010 ED134 dal terzo al primo posto** tra le stesse 60 ipotesi valutabili del 2019. Nel secondo campo i controlli peggiorano. Manteniamo il metodo in sviluppo.

Nelle cinque pose DECam 848051–848055 la posizione nominale prevista per W84 cade sempre sul sensore. Solo la seconda e la quinta hanno un rilevamento iniziale entro quattro pixel. La ricerca ordinaria richiede quattro posizioni per prevedere la quinta e non conferma alcuna traccia in questa sequenza.

La ricerca complementare parte da coppie di rilevamenti isolati con velocità tra 3 e 30″/ora. Nelle altre tre pose misura il contrasto della traccia rispetto a sei strisce parallele e lo normalizza per la dispersione robusta dell’immagine. Il punteggio è il minore dei tre contrasti. La variante sottrae a ciascun contrasto la mediana dei contrasti sullo stesso tratto di cielo in almeno due altre immagini.

| Sequenza | Ipotesi valutabili prima e dopo | Riordini con massimo almeno pari a quello cronologico, prima e dopo |
|---|---:|---:|
| 2019 · 848051–848055 | 60 e 60 su 750 | 82 e 25 su 118 |
| 2021 · 966214–966218 | 46 e 45 su 199 | 17 e 28 su 118 |

La variante assegna il primo posto nel 2019 a una traccia di 27,864″/ora. Il confronto successivo con le posizioni nominali [NASA/JPL](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) dà uno scarto massimo di 0,2771″. Le effemeridi erano già note nello studio del caso e non entrano nel calcolo della classifica.

ARB e RQ hanno approvato la pubblicazione esplorativa. Isolamento e confronto del fondo riutilizzano le pose. I riordini escludono l’ordine reale e quello inverso e sono correlati. Questi conteggi non misurano il tasso di falsi positivi. Restano aperte l’identificazione e la verifica su campi indipendenti. Nessuna modifica alla selezione S1.

## 30 dicembre · BKL-051, misura del centro delle tracce su sei CCD

Con il limite originale di 30″/ora, il nuovo metodo recupera una traccia sul CCD 19. Il metodo di partenza la perdeva perché la velocità stimata sulle prime quattro pose era 30,597″/ora. Il confronto usa le stesse cinque esposizioni DECam 848468–848472 da 900 secondi sui CCD 13, 14, 19, 20, 21 e 26.

Abbiamo adattato ai pixel un segmento luminoso uniforme convoluto con una gaussiana circolare su fondo piano. La finestra misura 49 × 49 pixel. La posizione e la direzione iniziali provengono dal catalogo dei rilevamenti. Il calcolo ha aggiornato 4.023 centri. Ha conservato il centro iniziale dove mancavano pixel validi, il calcolo non convergeva o un parametro raggiungeva un limite.

| Esito sulle stesse pose | Centri originali | Centri ricalcolati |
|---|---:|---:|
| Previsioni dalle prime quattro pose | 3 | 3 |
| Conferme nella quinta posa | 0 | 1 |
| Riordini con una conferma sul CCD 20 | 6 | 4 |

Le tre previsioni cambiano composizione. Il CCD 13 perde una previsione, il CCD 19 ne guadagna una e il CCD 20 ne conserva due come conteggio. Le quattro coincidenze nei controlli ricadono in un sottoinsieme dei sei riordini precedenti. Abbiamo escluso ordine reale e inverso dai 118 riordini comuni. I controlli sono correlati e non stimano il tasso di falsi positivi.

La traccia sul CCD 19 misura **29,716″/ora** e la previsione dista **0,116″** dal centro nella quinta posa. Solo dopo la selezione abbiamo confrontato le cinque posizioni con le effemeridi di 404775 (2014 JH46) per W84. Lo scarto massimo è 0,2571″. Il campo e il metodo sono stati studiati a posteriori. ARB e RQ hanno approvato la pubblicazione esplorativa. Restano da verificare su dati indipendenti sensibilità e falsi positivi prima di adottare il metodo. Nessuna identificazione definitiva o accettazione S1.

## 29 dicembre · BKL-051, custodia del campione S1

Prima di aprire il campione occorre escludere un uso precedente. La prima traccia del percorso di conferma nei sorgenti esaminati risale al 15 ottobre alle 21:47:31 UTC, dopo l’ultimo aggiornamento osservato del servizio pilota. La cronologia dei sorgenti da sola non identifica il codice distribuito.

La consultazione dei log di accesso del 29 novembre–29 dicembre ha trovato 48 eventi per il deposito primario, tutti di enumerazione. Restano circa 45 giorni senza copertura equivalente. Per chiudere la verifica servono evidenze indipendenti sull’intervallo mancante e sull’esclusività degli accessi. Restano accettati **0 gruppi su 59**.

In caso di risposta incerta, conservare il giornale e le due copie disponibili senza ripetere la richiesta. Le PR #1271 e #1272 consentono di raccogliere e confrontare le versioni in privato. Le letture sono separate. Una copia assente resta non osservata. Cinque prove locali con SDK e risposta HTTP 503 hanno verificato l’assenza di tentativi automatici. Nessun contenuto privato va pubblicato.

## 29 dicembre · BKL-046, osservazione dei servizi MARS

Il collaudo con tre servizi si è fermato per accesso negato durante l’apertura di un processo. L’osservatore v5 richiede solo i diritti di interrogazione limitata. Nei 12 test locali con stato del servizio simulato, il codice 259 resta ambiguo. Per confermare l’uscita servono due letture concordi del codice zero e il riscontro del servizio arrestato senza errori. Resta da ripetere il collaudo in replica con i tre servizi Windows prima della qualifica di produzione.

## 29 dicembre · BKL-051, verifica delle alternative sul CCD 31

La terna 66 resta nella proposta C. Il centro del gruppo 49 ricade sul CCD 31 di cinque pose di sviluppo. Nei risultati dei sei script esaminati non emerge un uso dei pixel del CCD 31 per quelle pose. Il controllo riguarda due serie di finestre, tre rapporti di sovrapposizione e un archivio di ritagli. Abbiamo ricalcolato quattro misure di apertura per ciascuno dei 30 ritagli. I 20 pertinenti corrispondono ai CCD 12, 18, 27 e 40 tramite il selettore comune e il rapporto diretto. Questa associazione indiretta non documenta tutte le esecuzioni storiche. I rapporti riutilizzano gli stessi dati.

Quattro alternative superano il confronto preliminare con gli altri 58 gruppi. Nessuno dei quattro centri ricade sui sensori dei 20 campi di sviluppo esaminati secondo il controllo geometrico su 1.220 intestazioni.

| Terna alternativa | Distanza minima dagli altri centri | OPENSHUT meno DATE-OBS (s) |
| --- | ---: | ---: |
| 5 | 27,07° | −1,539 a −1,485 |
| 19 | 7,97° | +1,009 a +1,012 |
| 31 | 14,65° | +0,158 a +0,163 |
| 68 | 12,89° | +0,046 a +0,051 |

In tutte le 12 coppie raw e instcal concordano OPENSHUT, DATE-OBS, EXPTIME, TIMESYS, FILTER e OBSID. Le differenze in tabella riguardano due campi della stessa intestazione. L’accuratezza assoluta dell’orologio resta da dimostrare.

Gli indici locali 2013–2025 risolvono univocamente **118 riferimenti su 118** ai master bias e flat della variante C. La stessa ricerca per nome esatto non risolve nessuno degli otto riferimenti alternativi. Potrebbero esistere altre fonti. Le quattro alternative restano escluse dalla proposta corrente. Nessuna sostituzione, nessun congelamento e nessuna accettazione S1 derivano da queste verifiche.

### CCD 19 · confronto temporale di sviluppo

Per 404775 abbiamo proiettato i cinque segmenti previsti da Horizons su ciascuna delle cinque immagini di sviluppo. Il contrasto mediano rispetto a sei strisce parallele è massimo sulla diagonale in tutte le righe e le colonne. Varia da 15,357 a 19,845 nelle unità native per le epoche corrispondenti e da −2,269 a 3,649 per gli altri abbinamenti. Tutte le 2.830 posizioni campionate superano i controlli di qualità, finitezza e saturazione anche nelle strisce di confronto.

Usare solo la versione 19b. La prima versione riutilizzava un indice e assegnava etichette temporali errate. La correzione verifica 75 combinazioni distinte di posa, epoca e regione. I campioni sono correlati e segmenti vicini possono sovrapporsi. Il controllo esplorativo non misura il flusso o la significatività e non identifica definitivamente la sorgente.

## 29 dicembre · BKL-051, limite di velocità sul CCD 19

Nelle pose di sviluppo DECam 848468–848472, per ciascuna delle cinque previsioni di metà posa di 404775 (2014 JH46) il centroide più vicino sul CCD 19 dista meno di 0,7″. La ricerca di tracce usa le posizioni rilevate senza consultare le effemeridi. Il campo e i sei CCD (13, 14, 19, 20, 21, 26) sono stati scelti retrospettivamente.

Il metodo base 4+1 collega le prime quattro pose e cerca conferma nella quinta. A 30″/ora genera tre previsioni sui sei CCD e zero conferme. I quattro centroidi del CCD 19 superano il filtro di isolamento, ma la velocità fra prima e quarta posa è 30,790″/ora. Anche la regressione sulle quattro pose dà 30,597″/ora. Entrambi i valori superano il limite. La posizione estrapolata dista 0,323″ dal quinto centroide.

| Limite (″/ora) | Previsioni | Conferme nella quinta posa | Riordini con una conferma su 118 |
| --- | ---: | ---: | ---: |
| 30, originale | 3 | 0 | 6 |
| 32, esplorativo | 4 | 1 | 6 |
| 35, esplorativo | 4 | 1 | 6 |
| 40, esplorativo | 4 | 1 | 6 |

Variando soltanto il limite nei due controlli di velocità si recuperano gli stessi cinque centroidi. I riordini usano una permutazione comune ai sei CCD, escludendo ordine originale e inverso. A ogni limite 112 riordini danno zero conferme. Questi controlli sono correlati. Non consentono di stimare il tasso di falsi positivi o di scegliere la soglia per S1.

### Confronto con le effemeridi

Nel rettangolo esteso attorno al CCD 20, [JPL SB-ID](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) restituisce cinque asteroidi su cinque epoche. La distanza minima dai 18 centroidi delle tracce permutate resta 344,005″ nelle interrogazioni di metà posa. Con [Horizons](https://ssd.jpl.nasa.gov/horizons/) per W84, 20 delle 25 posizioni di metà posa cadono su un sensore secondo la proiezione WCS delle 61 estensioni. Il conteggio riguarda i punti centrali, anche quando una traccia attraversa un bordo.

Sul CCD 20 gli scarti dal centroide più vicino sono 3,842″ per 538254, 29,183″ per 2023 OF16 e 0,125″ per 66363. Per il primo oggetto il segmento previsto entra nella fascia esclusa di 24 pixel. La mediana del contrasto rispetto alle strisce parallele resta positiva per 538254 e 66363 includendo il vincolo di bordo, su 108/234 e 143/143 pixel rispettivamente. Sono misure descrittive su singole pose. Restano aperte identificazione indipendente e accettazione scientifica S1. Nessuna soglia ufficiale è cambiata.

## 29 dicembre · BKL-051, sorgenti di fondo e tracce permutate

Sul CCD 20 le sei tracce supplementari non attribuite nelle permutazioni più restrittive contengono 18 centroidi distinti su 24 occorrenze. In tutte e sei, almeno una posizione ha un centroide entro 1″ in almeno due delle altre quattro pose. Sui quattro campi di sviluppo questo accade anche per una delle 45 tracce permutate compatibili con le iniezioni e per nessuna delle cinque supplementari nell’ordine originale.

Il confronto con [Gaia DR3 tramite IRSA](https://irsa.ipac.caltech.edu/TAP/) usa 604 sorgenti e il moto proprio lineare quando disponibile. Le distanze minime per centroide vanno da 6,697″ a 27,046″. Il controllo sferico alla prima epoca concorda entro 0,001″.

Nel catalogo medio [Pan-STARRS DR2](https://catalogs.mast.stsci.edu/panstarrs/), richiedendo almeno tre rilevamenti, cinque centroidi su 18 si trovano entro 1″ da due record distinti. Cinque tracce su sei hanno ciascuna una coincidenza. Nelle immagini senza iniezioni entrambe le posizioni hanno un centroide entro 0,34″ in ogni posa. Non sono state corrette le posizioni medie per moto proprio. In 32 traslazioni dello stesso campo a 30″ e 60″ si osservano fino a sei coincidenze. Le prove condividono dati e posizioni. Il risultato suggerisce una possibile contaminazione di fondo senza identificare oggetti o giustificare esclusioni automatiche.

## 29 dicembre · BKL-051, lettura delle maschere PLIO

Sui sei file con avvisi, un decodificatore diretto dei byte nel formato PLIO_1 osservato e Astropy concordano su 3.065.734.584 valori in 366 estensioni, inclusi 99.297.133 valori diversi da zero. Il controllo riguarda solo le maschere e non qualifica altri lettori o la calibrazione scientifica.

## 29 dicembre · BKL-051, controlli delle 177 pose Clock C

Per tutte le 177 maschere di qualità sono state verificate le impronte SHA-256 e confrontati dieci campi primari con le intestazioni scientifiche archiviate. Concordano numero di posa, data e ora, identificativo osservativo, sistema temporale, durata, filtro, programma, elaborazione, versione della pipeline e riferimento fotometrico. Le sei maschere associate alle terne dei CCD 5 e 38 hanno prodotto 366 avvisi durante la scansione delle estensioni. Le singole schede FITS selezionate hanno superato la verifica rigorosa. La verifica riguarda quei campi soltanto. Ogni avviso corrisponde a una scheda non standard che inizia con DEC e contiene noinherit, subito dopo ZVAL1. Rimangono da chiarire il processo che ha inserito le schede e gli effetti sugli altri lettori FITS. Per i file scientifici attuali sono stati confrontati volume, identificativo, dimensione e data di modifica, senza rileggere i pixel.

Il modulo delle PR #1265 e #1266 ha riprodotto otto scenari con ordine delle maschere invertito. Ha respinto 708 alterazioni, una per ciascuna posa e categoria (duplicato, CCD errato, cambio di star flat, filtro errato).

Tra le terne, 48 coppie condividono la famiglia dello star flat e 15 la combinazione di riferimento fotometrico, versione e filtro. Dieci coppie coincidono nei due conteggi, per un totale di 53 distinte. L’unico riferimento mancante è modellato come gruppo singolo.

**Sensibilità ipotetica a zero falsi allarmi.** Il modello assegna a ciascuna famiglia una causa comune indipendente con peso x e a ciascuna combinazione una con peso y. La componente individuale pesa 1 − x − y. I pesi ripartiscono il logaritmo negativo della probabilità di assenza di eventi. Con probabilità marginale p la probabilità di zero eventi è (1 − p) elevato a 59 − 24x − 13y. Il limite superiore unilaterale al 95% passa da 4,9508% con pesi nulli a 5,1069% con entrambi i pesi pari a 0,05. I pesi non sono correlazioni misurate. Nessun esito osservato, modifica del protocollo o accettazione S1.

## 29 dicembre · BKL-051, tracciabilità di Joint59 e Clock C

Le due selezioni condividono 48 terne con gli stessi identificativi, sensore e coordinate. Per le 11 terne specifiche di Clock C sono state controllate 33 intestazioni delle maschere di qualità tramite MD5 del prodotto, di cui 21 anche con SHA-256 già fissato. Le 48 terne comuni riutilizzano le verifiche di Joint59.

| Selezione | Terne con un solo riscontro per nome nell'indice 2013–2025 | Nome senza riscontro | STARFIL assente | Famiglie nominali | Coppie con famiglia comune |
| --- | ---: | ---: | ---: | ---: | ---: |
| Joint59 | 30 | 28 | 1 | 33 | 53 |
| Clock C | 32 | 26 | 1 | 34 | 48 |

In ciascuna selezione 17 famiglie hanno un riscontro univoco. Il CCD 31 senza STARFIL riguarda esposizioni diverse nelle due selezioni. In entrambe coincidono i riferimenti N964 dei CCD 14 e 54 con quelli dello sviluppo. Un nome coincidente non prova l’identità dei byte applicati. Il conteggio delle coppie non misura l’indipendenza statistica.

Per Joint59, la ricerca pubblica NOIRLab su DECam mastercal senza filtro temporale non ha restituito record per sei identificativi PLPROCID. Il controllo positivo ha recuperato otto record, incluso il master N964 atteso. Per i quattro nomi storici la ricerca per prefisso si limita all’indice locale. L’assenza di riscontri non dimostra l’inesistenza dei file. S1 resta aperto, senza modifiche alla selezione o letture dei pixel scientifici.

## 29 dicembre · BKL-051, risposta locale N964

Su sei maschere di qualità e 60 sensori comuni per maschera, lo scarto (+1,+1) dal pixel della maschera al master è l'unico entro mezzo pixel per asse fra nove ritagli interi senza ribaltamenti. Lo scarto residuo massimo di CRPIX è inferiore a 0,00334 pixel. Le coordinate dei sei centri ricalcolate dalla soluzione astrometrica delle maschere concordano entro 0,001 pixel con quelle archiviate.

| CCD | Finestre 49×49 | Contrasto fra mediane | Massima escursione interna | Massima variazione per spostamento |
| --- | ---: | ---: | ---: | ---: |
| 14 | 3 | 0,5670% | 0,0755% | 0,00160% |
| 54 | 3 | 0,3413% | 0,1202% | 0,00264% |

Il contrasto misura il rapporto fra mediana massima e minima meno uno. L’escursione è la differenza tra massimo e minimo divisa per la mediana della finestra. Per ciascuno degli otto spostamenti di un pixel si confrontano i valori del master con quelli nella posizione nominale, pixel per pixel. Le percentuali descrivono il master. Restano da dimostrare la registrazione fisica, la calibrazione effettivamente applicata e l’indipendenza di S1. Nessuna rilettura dei pixel scientifici candidati.

## 29 dicembre · BKL-046, consumo della ricevuta MARS R16

La replica v2 del custode verifica la ricevuta firmata, le identità dei tre ruoli e la prenotazione prima e dopo la registrazione. Il marcatore è unico per prenotazione. Il cambio di nonce non permette un secondo consumo. La verifica richiede il contenuto completo della ricevuta anche quando il verificatore termina senza eccezioni.

Nei 20 scenari con chiavi effimere, due thread concorrenti hanno ottenuto un solo successo. Dopo una risposta persa, il secondo tentativo ha trovato il marcatore già presente. In caso di errore successivo alla scrittura occorre riconciliare il marcatore sotto custodia. Il consumo da solo non autorizza il rilascio.

Tre prove aggiuntive su NTFS nella VM hanno usato processi distinti e l'orologio reale. Nella contesa ha vinto un solo processo. Un arresto subito dopo la creazione ha lasciato un file vuoto, mentre un arresto dopo la sincronizzazione ha lasciato 1.004 byte. In tutti e tre i casi un nuovo processo con un nonce diverso ha rifiutato il riuso e conservato il file invariato. Un file vuoto richiede ispezione e non prova un consumo riuscito. Le prove non coprono riavvio del sistema, cancellazione o perdita di alimentazione.

ARB e RQ hanno revisionato la replica offline. La firma e la creazione esclusiva del file sono reali in laboratorio. Identità SCM e prenotazione sono simulate. Solo la serie di 20 scenari usa un orologio simulato. Restano da verificare la separazione fra servizi in sessione 0, la custodia reale e la riconciliazione dei marcatori incompleti sotto blocco. Nessuna richiesta di ammissione R4.

## 29 dicembre · BKL-051, soluzione fotometrica N964

Il master [N964 di NOIRLab, FITS da 762 MB](https://astroarchive.noirlab.edu/api/retrieve/126ef705180a1801b6d21f684e74ff4d/) corrisponde al nome di famiglia citato sui CCD 14 e 54. Abbiamo verificato il digest di archivio, il filtro e il codice di elaborazione. Entrambe le estensioni riportano la soluzione STARFLAT_20210128_99bacc2.N964.photo. Le due mappe hanno contenuti distinti.

| Sensore | Estensione | P1 | Mediana | P99 | (P99 − P1) / mediana |
| --- | --- | ---: | ---: | ---: | ---: |
| CCD 14 | S15 | 0,99096 | 1,01993 | 1,09104 | 9,813% |
| CCD 54 | N23 | 1,02343 | 1,03264 | 1,11707 | 9,068% |

I percentili descrivono ciascuna mappa intera del master. Tutti gli 8.388.608 pixel per estensione sono positivi e finiti. Un secondo calcolo per ordinamento conferma i sei percentili. La variazione spaziale non misura l'errore fotometrico. Manca la prova dei byte effettivamente applicati alle singole esposizioni.

### Condivisione tra le 59 terne

Per Joint59, rimuovendo solo il suffisso del sensore dai riferimenti, bias e dome flat presentano ciascuno 59 nomi distinti. Tutte le 1.711 coppie di terne condividono il nome di famiglia della maschera BPM. Per gli star flat, 58 terne con riferimento presente formano 33 famiglie nominali e 53 coppie con nome condiviso. Il CCD 31 resta escluso da questo solo conteggio. L'indice locale 2013–2025 contiene una corrispondenza esatta per 17 delle 33 famiglie.

ARB e RQ hanno revisionato la diagnosi. Queste coincidenze non determinano il numero di controlli indipendenti. Il piano richiede ancora la revisione globale della separazione dallo sviluppo e delle dipendenze tra controlli prima del congelamento. Nessuna modifica alla selezione.

## 29 dicembre · BKL-051, riferimenti agli star flat

Abbiamo confrontato i nomi dei file di correzione della risposta stellare (STARFIL) nelle intestazioni delle maschere di qualità candidate e delle immagini di sviluppo. STARFIL e DESSTAR compaiono insieme in 174 delle 177 intestazioni candidate e in 540 delle 1.220 estensioni di sviluppo. Per la terna del CCD 31 mancano entrambi i riferimenti. Questo non dimostra l'assenza di una correzione.

Due terne in banda N964 richiamano lo stesso nome di star flat delle pose 966214–966218 a parità di sensore e filtro. Una riguarda il CCD 14 e una il CCD 54. I nomi coincidono, ma l'identità dei contenuti resta da verificare.

| Verifica sulle pose di sviluppo | Riscontro |
| --- | --- |
| 966214–966216 | I sette CCD elencati nel protocollo non includono il 14 o il 54. |
| 966217 e 966218 | Per ogni posa abbiamo proiettato sul CCD 14 e sul CCD 54 entrambe le posizioni celesti di ciascuno dei 30 casi. Nessuna delle 240 proiezioni ricade entro i bordi. |

Il controllo geometrico usa la soluzione astrometrica delle immagini di sviluppo. Riguarda solo le posizioni e i protocolli esaminati. Altri impieghi e dipendenze indirette restano possibili. ARB e RQ hanno revisionato la diagnosi. Campione invariato e indipendenza S1 ancora da dimostrare.

## 29 dicembre · BKL-051, controllo temporale delle tracce supplementari

Le permutazioni di cinque pose possono conservare quattro istanti in ordine crescente o decrescente quando si omette una delle prime quattro posizioni. Il riesame dei cataloghi di sviluppo separa questi casi a posteriori. In ciascuna delle quattro serie abbiamo esaminato 118 ordini, escludendo quello originale e il suo inverso.

| Possibilità di conservare quattro istanti ordinati | Ordini | Tracce associate a sorgenti simulate | Tracce senza associazione | Di cui riprodotte senza iniezioni |
| --- | ---: | ---: | ---: | ---: |
| Sì | 104 | 45 | 6 | 5 |
| No | 368 | 0 | 6 | 5 |

Le sei tracce della seconda riga provengono dal CCD 20 della serie che inizia con la posa 848468. Mantenendo fissi i quattro punti di ogni traccia, abbiamo stimato una velocità costante nel piano tangente con pesi uguali. Il massimo residuo per traccia varia da 0,500 a 0,685 secondi d'arco con i tempi permutati e da 8,613 a 17,501 con i tempi originali. Un secondo calcolo ai minimi quadrati conferma velocità e residui entro 10⁻⁸ nelle rispettive unità.

Il confronto è condizionato dalla selezione sui tempi permutati. La stima utilizza tutti e quattro i punti, mentre la ricerca originale ne usa tre per la previsione e uno per la conferma. Gli ordini condividono le stesse pose. Questi conteggi non stimano il tasso di falsi positivi in produzione. ARB e RQ hanno revisionato la diagnosi esplorativa. Restano invariati campione e soglie S1.

### Infrastruttura di sviluppo

La PR #1256 impone la rilettura dell'approvazione nel worker isolato. Superati 29 test e cinque scenari con il client di archiviazione su server locale. La PR #1257 separa approvazioni, registro monouso, dati e recupero in quattro bucket proposti. La configurazione prevede due account disabilitati e ha superato tre prove Terraform simulate. La qualifica richiede ancora verifica dei permessi effettivi, custodia e riconciliazione storica. Nessuna risorsa attivata da queste prove.

## 29 dicembre · BKL-051, CCD 54 e autorizzazione del registro S1

Quattro esposizioni di sviluppo citano il flat del CCD 54. Nei protocolli esaminati non emerge un uso diretto del sensore. Per la posa 848052, in ciascuna delle due serie esaminate, nessuno dei 160 centri cade nella zona interna verificata del CCD 54. Questo controllo riguarda i centri e lascia aperte le dipendenze indirette fra sensori.

La ricerca circoscritta su NOIRLab non ha restituito prodotti per 9d610e7. I prodotti 946b9f6 della stessa data appartengono a una diversa elaborazione. Per stabilire l'indipendenza del campione S1 occorrono ancora gli input originali dei flat. ARB e RQ hanno approvato la pubblicazione della diagnosi esplorativa. La selezione resta invariata.

### Autorizzazione per il solo registro di sviluppo

Le PR #1251–#1254 aggiungono verifica delle copie, scrittura condizionale, consumo singolo e controllo separato dell'approvazione Owner. Il worker deve rileggere la generazione e i byte approvati prima del consumo. Conservare la registrazione anche dopo una risposta persa e ispezionare entrambe le copie prima di decidere come procedere. Le scritture fra archivi sono distinte.

ARB e RQ hanno approvato i componenti isolati. Superati 24 test locali con identità e archivi simulati. Il client Google Cloud Storage 3.4.0 ha inoltre verificato sul server locale la creazione condizionale e il rifiuto del riuso. Prima dell'attivazione occorrono il percorso obbligatorio tramite approved_provider, la riconciliazione storica, la separazione dei permessi e la custodia esclusiva. Nessun registro reale creato da questi test.

## 29 dicembre · BKL-051, maschere e provenienza dei flat

Le 59 terne candidate richiamano nomi di maschere dei pixel difettosi (BPM) presenti anche nelle 20 pose di sviluppo. Per verificare quali posizioni siano effettivamente segnalate abbiamo confrontato le maschere di qualità (DQ) per indice di pixel, controllando numero, identificativo e posizione del sensore, dimensioni, offset LTV e nome BPM. Alcune intestazioni non riportano DETSEC. Il confronto non certifica la geometria fisica completa.

- Nelle 177 finestre di 49 × 49 pixel, nove contengono valori DQ diversi da zero. Le 254 occorrenze distano almeno 18 pixel dal centro arrotondato. Nessuna cade entro il raggio di 12 pixel.
- In quattro finestre, 52 occorrenze riportano codice 1 anche in tutte le 20 maschere di sviluppo alla stessa posizione. La ripetizione non identifica la causa e non misura la correlazione degli errori fotometrici.

Per quattro delle sei famiglie di flat di sviluppo, nessuno dei 44 orari distinti ricostruiti dalla cronologia FITS coincide al secondo con i 663 orari candidati. Per le due famiglie restanti la ricerca per nome esatto in NOIRLab entro 30 giorni dalla data nominale ha restituito solo il controllo positivo. Abbiamo quindi confrontato il filtro e la prima applicazione osservata del flat sul CCD 54 nelle finestre del catalogo. Il campo DESFLAT non indica la data di creazione del master e il fuso orario non è attestato.

| Prima applicazione osservata | Scatti candidati nello stesso filtro N964 | Compatibili aggiungendo 48 ore alla data di applicazione |
| --- | ---: | ---: |
| 16 febbraio 2024 | 22 | 11 |
| 22 febbraio 2021 | 22 | 0 |

Le due righe confrontano gli stessi 22 scatti. Gli 11 casi residui riguardano il CCD 54. Il risultato presuppone che nomi, filtri e date siano attendibili. Per stabilire se gli scatti siano stati usati servono le liste degli input originali. ARB e RQ hanno revisionato la diagnosi. La selezione resta invariata e la verifica di indipendenza S1 è aperta.

## 29 dicembre · BKL-051, copertura e uso del CCD 31

Abbiamo confrontato i centri dei 59 gruppi proposti per S1 con le intestazioni di 1.220 estensioni FITS di 20 pose di sviluppo DECam. Per ogni sensore abbiamo usato una griglia di 5 × 5 punti e riproiettato i centri entro 0,4 gradi da almeno un punto. Un centro ricade sul CCD 31 in cinque pose. La copertura geometrica da sola non stabilisce se i pixel siano stati usati.

| Verifica | Risultato | Limite |
| --- | --- | --- |
| Due elenchi di 190 finestre di 65 × 65 pixel | Nessun centro utile sul CCD 31 nelle otto proiezioni elenco-posa | Gli elenchi riutilizzano tre pose |
| Due protocolli su 14 sensori | 28 risultati coerenti con i sensori indicati, CCD 31 assente | Solo le diagnostiche censite |
| Tre rapporti di confronto con oggetti noti | Stesse 20 combinazioni di posa, sensore e traccia su quattro sensori diversi dal CCD 31 | I rapporti condividono le misure |

Quattro delle otto terne esaminate superano i controlli preliminari di distanza, intervallo temporale, programma osservativo, maschere e riferimenti di calibrazione. La ricerca per nome esatto in NOIRLab entro 30 giorni dalla data nominale ha restituito il master di controllo e nessuno degli otto master bias e flat cercati. La ricerca circoscritta non dimostra che i file siano assenti dall’archivio.

ARB e RQ hanno autorizzato la pubblicazione diagnostica. La selezione resta invariata. Per valutare la separazione servono ancora lo storico autenticato degli usi e la verifica delle dipendenze scientifiche. Il dossier privato non autorizza il congelamento del campione.

## 29 dicembre · BKL-051, tracce veloci con una posa mancante

Su quattro campi DECam di sviluppo (CCD 9 e 20), abbiamo aggiunto 36 sorgenti mobili per campo alle cinque pose reali. La simulazione integra 33 campioni per posa di 900 secondi, senza aggiungere rumore fotonico. Una traccia corrisponde a una sorgente se ogni punto cade entro un secondo d’arco dalla posizione simulata alla sua epoca.

| Metodo cumulativo | Sorgenti recuperate su 144 |
| --- | ---: |
| Centroidi delle scie su cinque pose | 86 |
| Con assi allineati per le tracce veloci | 89 |
| Con tre pose iniziali su quattro e conferma sulla quinta | 94 |

Il primo metodo recupera 36, 30 e 20 delle 48 sorgenti per velocità crescente (6, 12 e 24 secondi d’arco all’ora). Le ultime cinque aggiunte si muovono tutte a 24. Il [modulo diagnostico della PR 1247](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1247) respinge più corrispondenze intermedie anche quando il prototipo sceglieva la più vicina. In ordine cronologico coincidono le cinque sorgenti e le coordinate. Senza iniezioni la ricerca supplementare non aggiunge tracce, ma ne rimane una dai metodi precedenti.

Nelle 118 permutazioni per campo, escluse la sequenza originale e quella inversa, coincidono con il prototipo le sequenze di epoche e gli identificativi delle sorgenti associate. Delle 57 tracce supplementari, 45 passano vicino alle iniezioni. Dieci delle altre dodici ricompaiono entro un secondo d’arco nelle stesse permutazioni senza iniezioni.

Le permutazioni riutilizzano gli stessi punti. La vicinanza a una sorgente simulata non dimostra l’origine della traccia. La scelta del metodo sui dati di sviluppo e la dipendenza dei controlli impediscono di stimare il tasso di falsi positivi in produzione. S1 resta da validare. Il controllo dello storico della [PR 1246](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1246) è stato provato su un servizio locale simulato.

## 29 dicembre · BKL-046, verifica di uscita del processo MARS

Dopo il rifiuto di accesso nella replica SCM, la versione 5 dell’osservatore richiede al processo solo i diritti di interrogazione limitata. In 12 casi locali con processi Windows reali e stato del servizio simulato, il codice 259 resta ambiguo. Per confermare l’uscita servono due letture concordi del codice zero e il riscontro del servizio arrestato senza errori. Resta da verificare la replica con tre servizi Windows e privilegi distinti.

## 29 dicembre · BKL-051, calibrazione sul CCD 9 di DECam

Abbiamo confrontato sette stelle nelle pose 1150710, 1150711 e 1150714 del 16 novembre 2022. Le tre pose durano 300 secondi nella stessa banda r. Le intestazioni indicano una notte non fotometrica (PHOTFLAG 0) e non riportano MAGZERR. Il confronto autorizzato dall’Owner riguarda soltanto la calibrazione. La zona del bersaglio è rimasta esclusa.

Tutti i 21 ritagli fissi da 49 × 49 pixel hanno un picco sotto il limite di saturazione. Per ogni coppia la tabella mostra la mediana sulle sette stelle di 2,5 log10 del rapporto fra flusso successivo e precedente, meno la differenza dei punti zero MAGZPT, in magnitudini.

| Pose | Raggio 8 px | Raggio 10 px | Raggio 12 px |
| --- | ---: | ---: | ---: |
| 1150710 → 1150711 | −0,1468 | −0,1405 | −0,1416 |
| 1150711 → 1150714 | −0,0221 | −0,0170 | −0,0163 |
| 1150710 → 1150714 | −0,1672 | −0,1665 | −0,1535 |

Il ricalcolo dai flussi archiviati conferma che tutti i 63 residui sono negativi. Le aperture condividono pixel e le coppie condividono pose. I 63 confronti sono quindi correlati. Tra prima e ultima posa il rapporto mediano dei flussi è inferiore del 13,2–14,3% a quello atteso. Il confronto non identifica la causa e non dimostra la costanza delle stelle. Nessuna correzione, sostituzione o selezione del campione S1.

## 29 dicembre · BKL-051, separazione locale e storico S1

L’inventario comprende 975 file FITS, di cui 120 di calibrazione e 855 relativi alle osservazioni. I 534 prodotti della variante C, i 57 di sviluppo e gli altri 264 prodotti rappresentano rispettivamente 177, 20 e 126 esposizioni. Le tre copie aggiuntive delle mappe dei pesi hanno impronte coincidenti. Contare i file come osservazioni indipendenti gonfierebbe il campione.

Il confronto dei percorsi e delle impronte conservate non ha trovato esposizioni comuni fra variante C e sviluppo locale. Dodici programmi sono invece comuni alla variante C e al terzo gruppo. Per un’esposizione di sviluppo gli orari del grezzo e del prodotto calibrato differiscono di un microsecondo. L’orario da solo non basta per deduplicare.

Il percorso del registro confermativo non era visibile nell’elenco del bucket primario esaminato. La coda di analisi è distinta dal registro. Prima di inizializzarlo occorre riconciliare copie di recupero e registri ritirati, verificare la destinazione e dimostrare che la chiave sia nuova. Le PR #1241 e #1242 introducono il confronto con uno storico esistente. La #1243 aggiunge la creazione esclusiva da uno storico di sviluppo autorizzato, provata in memoria. Nessuna scrittura cloud effettuata. Rimangono **0 terne accettate su 59**.

## 29 dicembre · BKL-046, collaudo MARS R16

Nella replica Windows il servizio operatore ha prodotto il file testimone. Windows ha negato all’osservatore l’apertura del processo e il servizio si è arrestato con errore. I tre servizi temporanei sono stati rimossi. Manca la verifica indipendente dell’uscita del processo originale. La qualifica richiede ancora di osservare tutti e tre i ruoli fino all’uscita regolare.

## 29 dicembre · BKL-051, identità e dipendenze della variante C

Le 59 terne candidate contengono 177 esposizioni distinte. Abbiamo verificato le impronte dei file completi (57.517.747.200 byte) e l’identità richiesta dall’esportatore DECam. Per tutte le 177 immagini, numero di esposizione, nome del file di acquisizione, orario dichiarato e identificativo osservativo coincidono con le intestazioni grezze. La concordanza degli orari non certifica l’accuratezza dell’orologio. I pixel scientifici sono rimasti esclusi dall’analisi.

Le terne hanno 59 notti, programmi e identificativi di elaborazione distinti. Nessuno dei 108 nomi di bias ricavati dalle immagini e dai flat ricorre tra sensori diversi dopo la rimozione del suffisso del CCD. Le terne condividono però alcuni riferimenti fotometrici e versioni della pipeline.

### Quanto pesa una correlazione residua

**Zero falsi allarmi su 59 prove è un’ipotesi di calcolo.** Con prove indipendenti il limite superiore unilaterale al 95% sarebbe 4,95%. Per verificare la sensibilità del limite abbiamo ipotizzato una correlazione di 0,01 entro ciascun gruppo e indipendenza tra gruppi, usando il modello beta-binomiale. Ogni riga rappresenta uno scenario alternativo.

| Criterio di raggruppamento | Gruppi | Terne nel gruppo maggiore | Limite superiore |
| --- | ---: | ---: | ---: |
| Notte | 59 | 1 | 4,95% |
| Filtro | 10 | 14 | 5,16% |
| Versione della pipeline | 18 | 13 | 5,09% |
| Etichetta del catalogo fotometrico | 4 | 30 | 5,49% |
| Famiglia del catalogo, unendo le etichette Gaia | 2 | 30 | 5,63% |
| Stessi filtro, versione ed etichetta del catalogo | 46 | 3 | 4,96% |
| Famiglia della maschera senza suffisso del CCD | 1 | 59 | 6,28% |

La condivisione di un’etichetta non misura la correlazione. La famiglia della maschera accomuna file specifici di sensori diversi. Prima dell’accettazione occorre giustificare l’indipendenza dei controlli e verificare la separazione dai dati di sviluppo nel registro. Nessuna registrazione, approvazione del campione o prova S1 deriva da questi risultati.

## 29 dicembre · BKL-051, verifica dei cinque grezzi GAMA15Q

Nelle pose 848469 e 848471 il contrasto locale è già visibile nel grezzo del CCD 22. In nessuna delle altre quattro pose raggiunge un valore paragonabile nello stesso punto del sensore. Il confronto copre le acquisizioni 848468–848472, incluse le maschere di qualità delle immagini calibrate.

| Posa | Colonna e riga calibrate da zero | Contrasto grezzo | Contrasto calibrato | Massimo assoluto nelle altre pose grezze, sensore fisso | Massimo assoluto nelle altre pose grezze, posizione relativa alla stella |
| --- | --- | ---: | ---: | ---: | ---: |
| 848469 | 400, 2798 | 8,06 | 7,74 | 2,55 | 1,97 |
| 848471 | 629, 1195 | 44,28 | 45,34 | 0,84 | 2,62 |

Il contrasto parte dalla differenza fra un pixel e la media dei quattro vicini ortogonali. Sottraiamo la mediana delle differenze nell’anello di raggi 12–20 pixel e dividiamo per 1,4826 volte la deviazione assoluta mediana. Escludiamo dall’anello i pixel segnalati dalla maschera. Questi rapporti descrivono il contrasto locale e non misurano la significatività statistica.

La correlazione esterna al centro indica una traslazione del grezzo ritagliato di (−1, −1) in tutte le 20 verifiche, comprese le posizioni duplicate nelle pose degli eventi. Le maschere 7×7 dei due eventi sono pulite. Nella posa 848468 compare il codice 5 nell’intorno a sensore fisso della prima posizione.

Nel confronto su bande escluse, ogni posa ha 27 confronti per asse. Fra cinque modelli, per 848469 il profilo stellare prevale 43 volte e tre pixel orizzontali 11 volte. Per 848471 prevalgono tre pixel verticali 29 volte e il singolo pixel 25 volte. La preferenza dipende dall’asse di esclusione. I modelli sono esplorativi, le bande condividono la convoluzione e il grezzo e il calibrato derivano dalla stessa posa. Nessuna classificazione fisica o accettazione S1.

## 29 dicembre · BKL-051, posizione del residuo nella posa 848471

Il massimo dipende da come si descrive la forma della stella. Sul ritaglio ricentrato della posa 848471, la correlazione con una risposta stellare traslata raggiunge il massimo a **(+4, −1)** pixel in tutti i 27 confronti, anche lasciando libera la componente centrale. Nessuno dei 27 controlli per variante ha il massimo in quel punto. Le coordinate indicano variazioni di colonna e riga rispetto al centro del ritaglio.

Aggiungendo le cinque derivate di primo e secondo ordine della risposta stellare, il massimo passa a **(+3, 0)** in 26 confronti su 27. Il modello include anche un piano di fondo. La ricerca usa passi interi entro 10 pixel e un disco di misura di raggio 12 pixel.

Per ciascun asse abbiamo escluso a turno una delle cinque bande larghe cinque pixel. Abbiamo stimato i coefficienti sulle altre quattro e sommato gli errori quadratici sulle bande escluse. La tabella riporta la riduzione mediana dell’errore rispetto al modello centrale con derivate, aggiungendo una componente decentrata di ampiezza non negativa.

| Bande escluse | (+4, −1) | (+3, 0) | Posizione preferita |
| --- | ---: | ---: | --- |
| Colonne | 74,6% | 67,7% | (+4, −1) in 27/27 |
| Righe | 22,6% | 44,4% | (+3, 0) in 27/27 |

La preferenza si inverte cambiando asse. Le posizioni sono state scelte dopo aver visto i dati, i pixel sono correlati e le prove condividono la risposta stellare. Il risultato resta esplorativo e non determina una coordinata celeste, una classificazione o una probabilità di rilevazione. Nessuna accettazione S1.

## 29 dicembre · BKL-051, crescita del segnale in GAMA15Q

Sul CCD 22 del campo di sviluppo N964, entrambi gli eccessi aumentano allargando l’apertura. Per confrontare le epoche abbiamo convoluto il ritaglio della sorgente con quello della stella di confronto dell’altra epoca e viceversa. La tabella riporta la differenza tra gli eccessi misurati ai raggi di 8 e 2 pixel, in millimagnitudini. Un valore positivo indica un eccesso maggiore nell’apertura ampia.

| Posa | Minimo | Mediana | Massimo | Massimo assoluto fra i controlli |
| --- | ---: | ---: | ---: | ---: |
| 848469 | 28,66 | 40,65 | 47,16 | 12,94 |
| 848471 | 62,79 | 71,28 | 81,49 | 9,37 |

Per ciascuna posa, tutte le 27 combinazioni di tre altre epoche, tre stelle e tre supporti di convoluzione superano i rispettivi controlli. La convoluzione diretta riproduce le 324 misure ottenute via FFT entro 10⁻⁸ mmag. I confronti condividono immagini e stelle, quindi non sono prove indipendenti.

Moltiplicare l’intero ritaglio per 1,1 lascia invariata la differenza. Restano possibili una sorgente variabile con vicini costanti e variazioni locali della risposta a una sorgente puntiforme. In una prova separata con aperture frazionarie, sottraendo l’asimmetria di una zona scelta a posteriori rispetto alla zona opposta, l’eccesso della posa 848471 passa da 111,6–115,4 a 4,4–19,2 mmag. Per 848469 resta fra 35,8 e 46,0 mmag. Questa sensibilità impedisce di attribuire i due segnali alla stessa causa sulla sola base della crescita radiale.

Analisi esplorativa su dati di sviluppo. Nessuna classificazione e nessuna nuova accettazione S1.

## 29 dicembre · BKL-051, scala fotometrica tra epoche

Per quattro campi N964 abbiamo stimato quanto cambia la correzione fotometrica al variare delle stelle di confronto. Abbiamo ricampionato con reinserimento le stelle del CCD 21, mantenendo ciascuna stella abbinata fra epoche e aperture. Le misure del CCD 22 restano fisse. I sei confronti fra le epoche 0, 1, 3 e 4 usano raggi di 8, 10 e 12 pixel.

| Prima posa | Stelle CCD 21 | Stelle CCD 22 | RMS iniziale (mmag) | RMS con correzione puntuale (mmag) | Radice della MSE attesa (mmag) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 847657 | 6 | 9 | 39,876 | 16,362 | 17,719 |
| 848051 | 6 | 1 | 52,683 | 25,777 | 26,463 |
| 848468 | 11 | 5 | 46,983 | 45,381 | 45,791 |
| 966214 | 4 | 10 | 55,584 | 10,580 | 24,115 |

Ogni riga aggrega con peso uniforme 18 errori quadratici medi prima della radice. Il miglioramento rispetto ai dati iniziali riguarda 58 confronti su 72 con la correzione puntuale e 51 su 72 includendo la variabilità delle stelle di confronto. I confronti sono correlati. Nel campo 848051 una sola stella sul CCD 22 limita il confronto.

La funzione scale_moments in tools/scientific_transients/scale_covariance.py accetta da 3 a 11 stelle e da 1 a 15 colonne allineate. Ogni colonna contiene la differenza rispetto a una posa fissa di 2,5 log10(flusso) meno punto zero. Per ogni ricampionamento, la mediana d determina il fattore 10^(-0,4 d) da applicare al flusso già normalizzato per il punto zero. Il risultato contiene stima puntuale, scarto medio e covarianza congiunta, prima per tutti gli scarti in magnitudini e poi per i fattori.

L’enumerazione pesata riproduce le covarianze in magnitudini calcolate separatamente con le statistiche d’ordine. La componente misurata dipende dalle stelle disponibili e non copre il rumore della sorgente o le differenze spaziali tra sensori. Nessuna qualifica S1.

## 29 dicembre · BKL-051, sensibilità alle zone di fondo

Sui due campi di sviluppo abbiamo ripetuto i confronti omettendo una zona per volta, sia nella metà usata per la stima sia in quella usata per il confronto. Le 4.360 omissioni mantengono fisse le maschere e le larghezze stellari. Il limite del 10% serve a descrivere la sensibilità del risultato.

- In 16 dei 24 confronti inizialmente oltre il 10%, almeno una singola omissione riporta lo scostamento entro il 10%. In 37 dei 56 inizialmente entro il limite, almeno una omissione produce l’effetto opposto.
- Sugli otto casi sempre oltre il limite abbiamo provato 27 combinazioni delle larghezze ai quartili delle tre pose. Sette restano oltre il limite in tutte le combinazioni. Il sottoinsieme è stato scelto dopo aver osservato i residui.
- A parità di numero di zone, 4.096 ripartizioni casuali danno una mediana di 35 scostamenti sopra il 10% sugli 80 confronti, con percentili 2,5 e 97,5 pari a 23 e 47. Le ripartizioni condividono le pose e gli ordinamenti per campo e asse. Questi percentili non sono limiti di confidenza.

Nessuna posa è stata rimossa. Resta da verificare la trasferibilità della stima e da qualificare il modello completo prima di S1.

### BKL-046, controllo del processo MARS

La replica R16 verifica identità del servizio, PID, comando, sessione e token ristretto. I controlli hanno respinto 42 varianti simulate. Sulla VM sono stati verificati i rifiuti con sessione interattiva, impersonazione e due servizi fermi. La prova positiva con il servizio in esecuzione in Sessione 0 rimane aperta.

Il testimone v2 ha eseguito 24 scenari offline con la funzione di ciclo di vita del dispatcher installato, tre positivi e 21 negativi. I due runtime Python hanno prodotto lo stesso riscontro. Una cancellazione tardiva può lasciare witness.json anche in caso di errore. Prima di accettare la prova occorre verificare insieme lo stato finale del servizio, il codice di uscita, il processo originale, il contenuto della ricevuta e il ripristino della replica. Nessun avvio SCM o rilascio R4 in questi test.

## 29 dicembre · BKL-051, covarianza prima della convoluzione

**La griglia di misura conta.** Per confrontare tre epoche abbiamo sottratto alla posa centrale la previsione lineare delle due esterne, pesata per gli intervalli temporali. Su ciascuno dei due campi di sviluppo abbiamo usato le dieci terne di cinque pose e quattro suddivisioni spaziali per terna. Le due pose esterne alla terna forniscono il veto sulle sorgenti nel blocco 49×49. Le larghezze gaussiane stimate sull’intero campo e le pose condivise rendono correlati i confronti.

Il metodo operator_covariance del modulo local_covariance.py applica alla griglia registrata i pesi di apertura specifici di ogni epoca, incluse le convoluzioni con i profili delle altre due pose. L’apertura ha raggio 5 pixel e il fondo è stimato tra 9 e 12 pixel. La covarianza campionaria completa concorda con il calcolo sulle immagini già convolute. Limitare la covarianza ai vicini entro un pixel dà invece risultati diversi sulle due griglie.

| Campo per prima esposizione | Errore mediano dopo convoluzione | Errore mediano sulla griglia di ingresso | Scostamenti oltre 10% in ingresso |
| --- | ---: | ---: | ---: |
| 848051 | 48,87% | 6,91% | 13/40 |
| 966214 | 53,46% | 6,63% | 11/40 |

La metrica è l’errore relativo assoluto sulla dispersione nella metà opposta del campo. Sulla griglia di ingresso la stima migliora in tutti gli 80 confronti, con scostamento massimo del 28,8%. Includere o escludere la covarianza temporale nella matrice campionaria completa non dà un vantaggio uniforme tra campi. ARB e RQ hanno valutato il solo uso diagnostico. Resta aperta la validazione S1.

## 29 dicembre · BKL-051, covarianza locale del fondo

Su due campi di sviluppo con cinque pose ciascuno, abbiamo stimato la dispersione delle differenze su metà del campo e confrontato la previsione con l’altra metà. Per ogni coppia, le altre tre pose servono a escludere sorgenti. Tutte e cinque devono avere dati validi. Le aperture hanno raggio 4 o 8 pixel e usano un anello di fondo da 10 a 14 pixel. Il veto centrale 22×22 copre solo parte dell’anello. Quello 32×32 copre tutto il blocco.

L’errore riportato è la mediana di abs(sqrt(varianza prevista / varianza osservata) − 1). I 160 confronti per maschera condividono pose e suddivisioni spaziali.

| Veto | Soli termini diagonali spaziali | Vicini entro un pixel, diagonali incluse | Errori oltre il 10% con stima locale | Oltre il 10% con fattore dall’altro campo |
| --- | ---: | ---: | ---: | ---: |
| 22×22 | 32,28% | 3,86% | 27/160 | 44/160 |
| 32×32 | 31,40% | 4,41% | 33/160 | 47/160 |

Il confronto tra campi trasferisce solo il fattore mediano di correzione a parità di maschera, raggio e presenza della posa originale senza ricampionamento. Il 10% è una soglia descrittiva. Restano nei residui sorgenti, differenze di PSF e interpolazione.

Il modulo tools/scientific_transients/local_covariance.py riceve blocchi completi allineati e pesi comuni a somma nulla. Restituisce tre matrici tra epoche. La proiezione sulle differenze riproduce i 160 confronti 22×22 entro una tolleranza relativa di 1e-10. Il troncamento ai primi vicini può generare autovalori negativi. Il modulo ne espone il minimo. Uso esplorativo, senza significatività di rilevazione o accettazione S1.

## 29 dicembre · BKL-051, risposta dei filtri e registrazione del campione

**Nessuno dei 59 controlli è ancora accettato per S1.** Nella variante C la [raccolta DECam di LSST](https://github.com/lsst/obs_decam/tree/3ee8c4f4b3327a66b498a11f63933f36a28b2870/curated_calib_origin) permette di confrontare 47 terne (141 pose in g, r, i, z e Y) per filtro e sensore. A densità di flusso costante per unità di frequenza, la risposta integrata rispetto alla media della camera varia da −1,62% a +1,92%. Questi valori nominali non correggono le singole notti.

Per N540 e N964 le [curve candidate](https://github.com/MerianSurvey/caterpillar/tree/5969afa2172f5978e3cbca32dc5930469498395a/data/filters) coincidono solo per nome. Per N673 le tre pose sul CCD 4 indicano 673 nm e larghezza 10 nm. La [tabella ODIN a pagina 7](https://arxiv.org/pdf/2309.10191#page=7) indica 675 nm e 9,8 nm. Nella figura 1, pannello inferiore destro, la larghezza misurata varia da 9,997 a 10,017 nm cambiando la soglia del colore. Questo intervallo misura la sensibilità della lettura grafica e non l’incertezza del filtro. Resta da identificare la curva applicabile alle pose.

Le PR #1227–1231 introducono la preparazione offline e la registrazione condizionale del lotto in un registro esistente. La modalità dedicata usa una credenziale separata per POST /v1/transient-analysis/worker/campaigns/reserved-batch. Prima di procedere servono la verifica della configurazione distribuita e le ricevute operative. Nessuna registrazione è attestata da questi test.

### BKL-046, identità dei servizi MARS

La lettura incrociata di SCM e registro Windows ha rilevato due servizi con identità distinte, arrestati e disabilitati. La verifica in replica ha ammesso una configurazione e respinto 30 varianti. Resta da qualificare la custodia operativa R16.

## 29 dicembre · BKL-051, due segnali nel campo GAMA15Q

**Classificazione aperta.** Nelle esposizioni N964 del CCD 22 abbiamo confrontato il profilo di ogni sorgente con quello delle stelle vicine. La tabella riporta quanta parte della somma dei quadrati dei residui resta entro tre pixel dal picco dopo aver aggiunto al modello una seconda sorgente puntiforme. Ogni intervallo osservato comprende il modello con quattro stelle di confronto e quattro ripetizioni, ciascuna con una stella in meno.

| Esposizione | Cinque adattamenti del segnale osservato | Sedici iniezioni nelle altre quattro pose |
| --- | ---: | ---: |
| 848469 | 33,24–36,44% | 1,89–5,23% |
| 848471 | 52,29–53,12% | 0,11–0,83% |

Una seconda sorgente con profilo stellare lascia residui maggiori nei due casi osservati. Le simulazioni usano profili reali con il rumore già presente, senza aggiungere rumore indipendente. Posizioni e ampiezze sono state scelte dopo aver visto i segnali. I confronti sono correlati e non forniscono tassi di errore.

Su quattro pose lo spostamento applicato al grezzo per massimizzare la correlazione con l’immagine calibrata è stato di (−1, −1) pixel anche per le tre stelle di controllo in ciascuna posa. Il picco locale di ciascun evento non si ripete allo stesso pixel nelle altre tre pose. Grezzo e calibrato derivano dalla stessa acquisizione.

Conserviamo entrambi i segnali senza assegnare una causa, escludere misure o introdurre soglie. Il controllo riguarda solo lo sviluppo. Restano 0/59 controlli accettati per S1.

## 29 dicembre · Fotometria Gaia e interruzione del processo MARS

### BKL-051 · Scelta delle sorgenti di confronto

**Il trasferimento della correzione fotometrica tra CCD resta sperimentale.** Abbiamo usato 20 pose di sviluppo N964 di 900 secondi ciascuna. In ciascun campo abbiamo stimato sul CCD 21 la correzione mediana rispetto alla prima posa e l’abbiamo applicata al CCD 22. Le sei coppie fra le pose 1, 2, 4 e 5 e le tre aperture concentriche di raggio 8, 10 e 12 pixel producono 18 confronti correlati per campo.

Selezionando i picchi nella terza posa, sulle tre repliche il valore assoluto della mediana dei residui migliora in 38/54 confronti e lo scarto quadratico medio (RMS) in 27/54. In COSMOSB una sorgente pesa per il 99,78% della somma dei quadrati dopo la correzione in una coppia a raggio 10. Il picco locale è molto più alto nella posa di selezione. Non ne abbiamo identificato la causa.

Abbiamo quindi fissato le posizioni usando [Gaia DR3](https://gea.esac.esa.int/archive/), il moto proprio e le maschere, prima di misurare i flussi sulle stesse immagini. Abbiamo ottenuto 260 misure su 52 sorgenti distinte. La disponibilità di una posizione Gaia non garantisce flusso costante.

| Campo | Sorgenti CCD 21 / 22 | RMS ridotto | Riduzione confermata omettendo a turno una stella sul CCD 21 |
| --- | --- | --- | --- |
| COSMOSE, sviluppo iniziale | 4 / 10 | 18/18 | 18/18 |
| COSMOSB | 6 / 9 | 16/18 | 15/18 |
| WIDE12 | 6 / 1 | 12/18 | 12/18 |
| GAMA15Q | 11 / 5 | 12/18 | 7/18 |

Sulle tre repliche il risultato migliora in 40/54 confronti. In 34 il miglioramento resiste a tutte le omissioni, in 11 non compare mai e in 9 dipende dalla selezione. WIDE12 ha un solo controllo sul CCD 22. I due metodi utilizzano sorgenti diverse e campi già esaminati. Il confronto non dimostra superiorità generale o accuratezza assoluta.

### BKL-051 · Limiti della variante C

Le intestazioni primarie di immagini e maschere concordano sui dati fotometrici verificati. Tutte le 177 pose riportano PHOTFLAG=0, indicazione di notte non fotometrica secondo il commento FITS. Sul CCD 9 il punto zero per secondo varia di 2,863 magnitudini a filtro e durata costanti. Nessuna misura dei flussi candidati è stata eseguita in questa verifica.

Il filtro dichiarato coincide all’interno di tutte le 59 terne. Per nome, il [servizio SVO](https://svo2.cab.inta-csic.es/theory/fps/) offre curve del filtro e della trasmissione totale per 51 terne, solo del filtro per quattro VR e nessuna corrispondenza nell’indice esaminato per quattro a banda stretta. Questo non certifica la risposta locale alla data della posa.

I 59 identificativi delle soluzioni orbitali [JPL SBDB](https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html) coincidono con quelli di Horizons. Cinque casi inconcludenti seguono di 1.450–3.066 giorni l’ultima osservazione e tre casi senza incertezza precedono di 550 giorni la prima. Anche tre casi con margine positivo cadono fuori arco. La distanza temporale da sola non determina l’esito. Restano aperti i cinque campi e la verifica indipendente S1, con 0/59 controlli accettati.

### BKL-046 · Interruzione del processo in replica

Dopo la chiusura dei firmatari di prova, il processo figlio è uscito con codice 73 in tre punti diversi. Un nuovo processo F06 ha trovato la prenotazione trattenuta sia prima della scrittura della ricevuta sia dopo la scrittura con record attivo ancora presente. Ha potuto acquisire solo dopo il completamento del rilascio. Entrambi i marcatori di consumo sono rimasti integri nei tre casi. Non sono stati collaudati riavvio di Windows, perdita di alimentazione o custodia produttiva.

## 29 dicembre · Controlli orbitali DECam e rilascio MARS R16

### BKL-051 · Copertura della variante C

Su 59 terne, la griglia completa conserva 975.269 posizioni su 981.819. Nelle regioni centrali di 49 × 49 restano **141.385 posizioni su 141.659**. Le 274 esclusioni riguardano sei terne conservate, sui CCD 16, 18, 21, 30, 36 e 44. La più vicina dista 18 pixel dal centro. Le mappe dei pesi da sole non aggiungono esclusioni. Sono conteggi di posizioni riproiettate, non di pixel fisici distinti. Nessuna terna è stata scartata automaticamente.

### BKL-051 · Sette terne aggiuntive, osservatorio W84

Abbiamo confrontato le posizioni nominali di 59 oggetti nelle risposte JPL SB-ID e Horizons. I 531 confronti coprono inizio, metà e fine di tre pose per oggetto. Lo scarto massimo fra le posizioni dei due servizi è 0,09794″. Le richieste SB-ID arrotondano i tempi al secondo, con scarto massimo di 0,490 s rispetto agli orari nominali. Il confronto non certifica l’orologio di acquisizione.

Per 51 oggetti la distanza angolare dal centro supera il semiasse maggiore dell’ellisse di incertezza a tre sigma in tutti i punti campionati. Per cinque il confronto è inconcludente, per tre il semiasse manca. Restano aperti i campi dei CCD **15, 23, 25, 27 e 28**. Un’incertezza molto ampia non prova la contaminazione. Il campionamento discreto non garantisce copertura continua o completezza del catalogo. Rimangono da verificare la separazione dallo sviluppo e il registro della campagna. S1 resta a 0/59 controlli accettati.

### BKL-046 · Ricevute e custodia in replica

Il verificatore candidato V2 lega la firma alla prenotazione, alle impronte dei tre ruoli e alla sfida. Con chiavi effimere ha respinto 16 casi negativi, inclusa una firma valida nel dominio di laboratorio. Negli 89 scenari integrati si è osservato un solo rilascio simulato. Il verificatore ha respinto anche ricevute malformate firmate.

In cinque sequenze dedicate, il concorrente F06 ha acquisito la prenotazione soltanto dopo il successo ordinario. La perdita tardiva dell’autorità, una collisione reale nella replica e due guasti simulati (scrittura parziale e cancellazione fallita) hanno mantenuto il record attivo. **Una ricevuta completa può coesistere con una prenotazione trattenuta.** Il riuso sullo stesso oggetto è stato respinto in tutte e cinque le sequenze. Restano da qualificare la custodia dopo riavvio e la separazione dei servizi con identità operative. Nessuna ammissione R4 deriva da questi risultati.

## 28 dicembre · Variante C di DECam e compatibilità dei servizi MARS

### BKL-051 · Confronto tra terne

La variante C conserva 48 terne della proposta iniziale e ipotizza di sostituirne 11. Alle quattro riserve dei CCD 8, 31, 34 e 41 si aggiungono sette terne sui CCD 7, 15, 23, 25, 27, 28 e 40. Nel confronto dei nomi dei master bias, la modifica del CCD 27 elimina il riferimento 60158Z condiviso con il CCD 52. Nessun nome risulta ora condiviso tra CCD diversi. Questo controllo non dimostra l’indipendenza statistica delle esposizioni né l’accuratezza assoluta degli orari.

Per ciascuna delle 11 terne abbiamo proiettato una griglia di 129 × 129 punti sulle tre esposizioni. Ogni punto richiede che tutti e quattro i pixel vicini in ciascuna esposizione abbiano maschera libera e peso finito positivo. La regione centrale di 49 × 49 conserva **26.411 punti su 26.411**. Sulla griglia completa restano 181.705 punti su 183.051. Nessun punto valido secondo le maschere è stato escluso dai soli pesi. Sulle sette terne aggiuntive, in 126 regioni su 126 il massimo locale di correlazione tra flat e mappa dei pesi cade sulla traslazione prevista.

ARB e RQ hanno valutato favorevolmente la pubblicazione diagnostica delle sostituzioni. Rimane aperta la verifica di separazione del campo del CCD 31 dallo sviluppo. Il campione originale resta invariato e i controlli accettati in S1 restano **0/59**.

### BKL-046 · Compatibilità dei ruoli di firma

Il confronto statico dell’adattatore storico ZTF con la replica MARS R16 ha individuato due ruoli mancanti nell’adattatore, emettitore e custode. Il solo ruolo comune per nome è quello di operatore. Il nome non garantisce la stessa identità di firma. La replica usa un dominio di firma di laboratorio. Per passare in produzione servono identità distinte e attestate per i tre ruoli e una verifica del rilascio nel dominio operativo. Nessun servizio è stato attivato da questo confronto.

## 28 dicembre · Campi DECam di riserva e comunicazione tra i ruoli MARS

### BKL-051 · Separazione dallo sviluppo

Le 177 esposizioni candidate, le sei di riserva e le 20 di sviluppo locale hanno 203 identificativi distinti. Nei 3.540 confronti tra candidate e sviluppo la separazione minima tra puntamenti è 11,45°. Nei 120 confronti tra riserve e sviluppo scende a 0,045°. Sono distanze fra i centri indicati nelle intestazioni.

Abbiamo proiettato la griglia di 129 × 129 punti della prima immagine di riserva del CCD 31 sulle cinque esposizioni di sviluppo vicine. In ciascuna delle cinque immagini tutti i 16.641 punti ricadono sul CCD 31. Dei 29 script locali che citano esplicitamente l’inizio della sequenza di sviluppo, 15 selezionano direttamente i CCD 9, 21 o 22. Nessun punto della griglia ricade su questi tre sensori. Questa verifica parziale del codice non esclude altri utilizzi del campo. Restano necessari il confronto con il registro globale e la revisione dell’indipendenza.

Le sei mappe dei pesi di riserva sono ora verificate. Dopo la riproiezione, richiedendo quattro vicini validi per maschera e peso in ciascuna terna, restano 16.641 punti sul CCD 31 e 16.430 sul CCD 34. In entrambe le griglie il centro di 49 × 49 punti è interamente utilizzabile secondo questi criteri. I pesi non aggiungono esclusioni alle maschere. Nessuna sostituzione nel campione. **S1 resta a 0 controlli accettati su 59.**

### BKL-046 · Risposte dei processi MARS

La replica comprende ora 85 scenari e un solo rilascio simulato. Quindici casi usano il canale di uscita reale di Node per verificare la gestione di risposte interrotte, duplicate, troppo lunghe o tardive. I tre processi utilizzano chiavi effimere sotto lo stesso account Windows. Restano aperte la qualifica dei servizi con le identità operative e la prova nativa dopo ammissione R4.

## 28 dicembre · Trasferimento DECam completato e firme MARS

### BKL-051 · 59 terne disponibili, accettazione S1 aperta

Abbiamo completato il trasferimento di **177 immagini calibrate su 177**. La rilettura delle 117 immagini già presenti e delle 60 acquisite successivamente ha verificato MD5 e SHA-256. Al termine abbiamo ricontrollato identità, dimensioni e date di modifica. Le 177 intestazioni concordano con l’inventario. Immagini, maschere e mappe dei pesi hanno 531 impronte SHA-256 distinte. La verifica riguarda i file. Restano da attestare gli orari fisici, la separazione dallo sviluppo e l’indipendenza dei controlli. **S1 resta a 0 controlli accettati su 59.**

### Rumore e dipendenza tra CCD

Su 42 esposizioni di bias abbiamo confrontato la correzione costante con quattro finestre di media mobile sulle righe di overscan. Per i CCD 34 e 43 la regola fissata prima del confronto ha selezionato 33 righe sulla prima sequenza. Nella seconda, su blocchi 32 × 32, la deviazione standard spaziale delle differenze tra pose consecutive è scesa del 3,19% in mediana. Il miglioramento riguarda 20 confronti, ottenuti da cinque coppie di pose e quattro amplificatori.

Resta però una dipendenza da indagare. Con 33 righe, la correlazione assoluta fra profili di riga simultanei dei due CCD supera quella con la coppia successiva in 4 casi su 5 nella prima sequenza e 5 su 5 nella seconda, prendendo la mediana delle differenze fra combinazioni di amplificatori. Il confronto ciclico riutilizza le pose. Il risultato è descrittivo.

### Alternative senza modificare il campione

Delle 60 combinazioni esplorative, due hanno riferimenti univoci per bias e flat nel catalogo interrogato. Entrambe eliminano i due collegamenti tra CCD diversi basati sul nome del bias. Per la riserva 66 sul CCD 42 tre oggetti hanno margini non positivi e un quarto manca del dato di incertezza. Sul CCD 31 il margine minimo è 209,03″ per i sei oggetti catalogati, sottraendo il semiasse maggiore a tre sigma alla distanza dal centro all’inizio, a metà e alla fine delle pose. Per la riserva 18 sul CCD 34 la ricerca non restituisce oggetti. Le interrogazioni non garantiscono copertura continua o completezza del catalogo.

Nella simulazione con i CCD 31 e 34, i 21 ingressi dei due flat trovano corrispondenze al secondo nel catalogo. Con gli altri 57 flat si ottengono 682 identificativi e 682 MD5 distinti. Dopo l’allineamento, le maschere lasciano libere tutte le 2.401 posizioni centrali per entrambe le terne. La verifica dei pesi delle riserve è ancora in corso. Nessuna sostituzione o accettazione scientifica.

### BKL-046 · Verifica delle firme prima del passaggio successivo

La replica MARS R16 ha superato 58 scenari con un solo rilascio simulato. Abbiamo aggiunto nove casi, provando per ciascuno dei tre ruoli una firma alterata, una firma troncata e una risposta con un campo inatteso. Tutti e nove si fermano al ruolo interessato. I processi condividono l’account Windows e usano chiavi effimere. Restano aperte la qualifica dei servizi operativi e l’ammissione R4 per la prova nativa.

## 28 dicembre · Orari DECam e risposte dei ruoli MARS

### BKL-051 · Integrità del campione e orari

Dopo il precedente riscontro di 159 immagini, la verifica dei metadati copre **168 delle 177 immagini** e 56 terne complete su 59. Restano nove immagini da acquisire. S1 resta aperta. La quota trasferita misura esclusivamente la copertura dei file.

Nelle 177 intestazioni grezze abbiamo trovato 21 valori di DARKTIME inferiori a EXPTIME. Sei sono negativi e quindici sono positivi. Per queste sette terne abbiamo cercato nell’archivio NOIRLab anche prodotti di guida che potessero dare un riferimento temporale separato.

Le sette finestre contengono 304 prodotti distinti per impronta MD5. Nessuno è classificato come guida. Abbiamo confrontato il file grezzo, l’immagine calibrata, la maschera di qualità e la mappa dei pesi di ogni esposizione. In **84 confronti su 84**, dateobs_center coincide con DATE-OBS più metà EXPTIME alla precisione del confronto in microsecondi. Il catalogo conferma la coerenza interna. Resta da verificare l’orario fisico dell’otturatore. La ricerca riguarda il catalogo pubblico e non esclude telemetria separata.

La [PR #1219](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1219) introduce l’esportazione facoltativa dell’identità DECam. Sul materiale di sviluppo abbiamo riletto nove file della terna 966214–966216. Il controllo separa l’identità dell’esposizione dalla codifica del file. L’ammissione del campione scientifico resta distinta.

### BKL-046 · Risposte mancanti o incoerenti

Ai 40 scenari precedenti abbiamo aggiunto tre guasti per ciascuno dei tre ruoli MARS. La replica simula una risposta persa, una chiave sostituita e una divergenza della chiave dopo la risposta. In tutti e nove i casi la catena si ferma prima del passaggio successivo. Il totale resta un solo rilascio simulato su 49 scenari. Le chiavi sono effimere e i tre processi Node condividono l’account Windows. Restano da qualificare i servizi con le identità operative e da ottenere l’ammissione R4 per la prova nativa.

## 28 dicembre · Due tracce DECam e verifica dei ruoli MARS

### BKL-051 · Confronto con le effemeridi dopo il rilevamento

Abbiamo fissato le tracce prima della ricerca nel catalogo. La prova usa i CCD 21 e 22 di quattro sequenze N964 da cinque pose di 900 secondi ciascuna. Le venti esposizioni appartengono allo sviluppo. I CCD aggiuntivi condividono le stesse notti e le stesse esposizioni. Non abbiamo inserito sorgenti artificiali.

Le prime quattro posizioni determinano il moto lineare. La quinta deve avere una sola associazione entro un secondo d’arco, senza concorrenti e con spostamenti coerenti. Entrambe le tracce provengono dal rilevatore di base. Il filtro supplementare per le tracce allungate non ha aggiunto candidati. Nessuna associazione nei 944 riordini temporali (118 per sequenza e CCD, esclusi ordine reale e inverso). I riordini riutilizzano gli stessi dati e non stimano il tasso di falsi positivi in produzione.

| Esposizioni | CCD | Oggetto compatibile | Velocità misurata | Scarto RMS | Massimo |
| --- | ---: | --- | ---: | ---: | ---: |
| 847657–847661 | 21 | 570550 (2006 SR411) | 10,27″/h | 0,074″ | 0,119″ |
| 848051–848055 | 22 | 214438 (2005 QF115) | 27,36″/h | 0,276″ | 0,560″ |

Per la posa centrale, [JPL SB Identification](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) restituisce rispettivamente quattro e sei asteroidi nella finestra interrogata. Il secondo oggetto più vicino dista 146″ e 209″ dalla posizione misurata. Per ciascun primo candidato abbiamo confrontato tutte e cinque le posizioni con [Horizons](https://ssd.jpl.nasa.gov/horizons/) da Cerro Tololo-DECam (W84), alle metà nominali delle esposizioni. Un secondo calcolo delle distanze sferiche concorda entro 0,0000001″ sugli stessi dati. Restano da validare la temporizzazione e le prestazioni su dati indipendenti.

**Campione S1 separato.** Al controllo delle intestazioni risultano 159 immagini su 177 e 53 terne complete. Restano 18 immagini da acquisire. Nessun controllo S1 qualificato.

### BKL-046 · Verifica prima di ogni richiesta

La replica MARS R16 ha verificato l’iscrizione prima di ogni richiesta a operatore, emittente e custode. Su 40 scenari un solo rilascio simulato. Le chiavi sono effimere e i tre processi Node usano lo stesso account. La prova non qualifica l’isolamento dei servizi Windows né le chiavi operative. Le prove native richiedono l’ammissione R4.

## 28 dicembre · Previsione della quinta posa e rumore nella sottrazione

**BKL-051.** Al controllo delle intestazioni sono disponibili 153 immagini su 177, con 51 terne complete. I risultati seguenti riguardano due campi di sviluppo N964 sul CCD 9, separati dal campione S1. Nessuna accettazione scientifica.

### Ricerca di sorgenti e traiettorie

Su dieci pose abbiamo inserito 5.120 sorgenti gaussiane senza rumore fotonico aggiuntivo. Abbiamo escluso 846 posizioni per maschera o saturazione e 24 vicine a rilevazioni preesistenti. La ricerca cieca ha trovato 2.615 delle 4.250 sorgenti restanti entro due pixel. Il recupero dipende dalla larghezza e dal picco del segnale.

Nella prova di moto, 72 traiettorie simulate attraversano cinque pose per campo. La [PR #1216](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1216) verifica la previsione ottenuta dalle prime quattro pose con un quinto catalogo separato. Delle 52 previsioni, 49 hanno trovato una corrispondenza univoca compatibile con il passo atteso. In 47 casi tutti e cinque i punti distano al massimo 1″ dalla stessa traiettoria simulata.

| Velocità (secondi d’arco per ora) | Conferme su 24 |
| --- | ---: |
| 6 | 21 |
| 12 | 15 |
| 24 | 11 |

Il vincolo sul passo lungo la traiettoria (da 0,5 a 1,5 volte lo spostamento previsto) è stato scelto dopo aver osservato 12 conferme nei controlli rimescolati. Con il vincolo si contano zero conferme sui medesimi 236 riordinamenti dipendenti. Serve una verifica separata prima di stimare i falsi positivi. Il modulo intero ha riprodotto le associazioni sui 240 cataloghi, inclusi i due originali e i due con segnali aggiunti.

### Sottrazione e incertezze

Nei ritagli centrali di 1.024 pixel per lato, l’uniformazione gaussiana della nitidezza ha ridotto da 106 a 72 i picchi residui di entrambi i segni su maschera comune. Per picchi positivi simulati a 2σ, il recupero passa da 20 a 23 su 72, contro 42 su 72 nella ricerca diretta. I picchi residui possono includere sorgenti reali.

Abbiamo simulato due volte 64 realizzazioni di rumore gaussiano per ciascuna delle 285 aperture di raggio 8 pixel, con proiezione bilineare, maschere, sfocatura, mediana di almeno tre riferimenti e fondo locale. Combinando le varianze dei due esperimenti, la dispersione robusta dei flussi normalizzati è 0,919 e 1,110 nei due campi. Nel secondo campo varia da 0,816 a 1,202 fra quadranti. Il ricampionamento di 16 blocchi spaziali per campo comprende il valore 1 fra i percentili 2,5 e 97,5 in entrambi i campi. Nessun fattore universale adottato. Restano aperti rumore delle sorgenti, covarianza nativa e incertezza della registrazione.

**BKL-046.** Il controllo in sola lettura ha trovato i servizi di emissione e operatore MARS arrestati e disabilitati. Restano aperte la qualifica operativa e l’ammissione R4 per le prove native.

## 28 dicembre · Due campi di sviluppo DECam e separazione dei ruoli MARS

**BKL-051.** Il controllo successivo delle intestazioni copre 148 immagini su 177 (49 terne complete). A quel controllo restavano 29 immagini da trasferire. La verifica indipendente degli orari UTC resta aperta.

Separatamente, su due campi di sviluppo N964 del CCD 9 abbiamo confrontato cinque pose da 900 s per campo. Per ciascuna coppia di pose abbiamo stimato una correzione mediana sulle altre sorgenti, lasciando fuori a turno uno dei quattro gruppi spaziali. A raggio 8 pixel la mediana dei residui assoluti in magnitudini cambia così, arrotondata a cinque decimali.

| Pose | Sorgenti comuni con flusso positivo | Sole intestazioni | Gruppi per ascensione retta | Gruppi per declinazione |
| --- | ---: | ---: | ---: | ---: |
| 966214–966218 | 28 | 0,03158 | 0,00655 | 0,00664 |
| 848051–848055 | 17 | 0,03704 | 0,01429 | 0,01429 |

Le dieci coppie per campo riutilizzano le stesse pose. Nel secondo campo le due suddivisioni producono gli stessi gruppi. Restano da verificare la propagazione delle incertezze e la prestazione su dati indipendenti.

La [PR #1214](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1214) introduce un controllo della distribuzione lineare dei pixel. Nel secondo campo solo due pose consentono di misurare entrambe le sorgenti 62 e 85. Nelle altre tre la 62 cade fuori campo, su pixel mascherati o al bordo, mentre la 85 cade sempre fuori campo. Queste assenze non dimostrano variabilità. Nessun controllo S1 accettato.

**BKL-046.** In replica MARS R16 abbiamo verificato 38 scenari con chiavi effimere. La prova associa tre ruoli a processi Node distinti sotto lo stesso account, respinge lo scambio dei ruoli e impedisce il riutilizzo dopo il successo. Un solo rilascio simulato. Restano da verificare l’isolamento dei servizi operativi e le firme con le chiavi attestate.

## 28 dicembre · Controllo degli orari DECam per S1

**BKL-051.** Le 59 terne rispettano l’ordine nominale delle pose. Per i 118 intervalli, il minimo tra la fine calcolata con DATE-OBS ed EXPTIME e il successivo inizio è 25,578269 s. La [guida DECam](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=18) identifica DATE-OBS e MJD-OBS come inizio dell’osservazione.

- Per 177 esposizioni, DATE-OBS, EXPTIME e OPENSHUT coincidono fra le intestazioni grezze e le mappe di qualità. I due prodotti possono condividere lo stesso errore.
- Per sei esposizioni, OPENSHUT indica anni incompatibili con DATE-OBS. Anche il confronto approssimativo con il tempo siderale ricavato dal puntamento evidenzia lo scarto. Questo controllo usa le [coordinate del Blanco](https://www.ctio.noirlab.edu/noao/sites/default/files/telescopes/Mamajek12_positions.pdf#page=7) e dati delle stesse intestazioni. Non certifica la precisione UTC.
- Al controllo erano disponibili 141 immagini scientifiche su 177, pari a 47 terne complete. DATE-OBS, MJD-OBS, EXPTIME e MJD-END concordano con le rispettive mappe, inclusa l’assenza di MJD-END in tre casi. Il riepilogo delle immagini non include OPENSHUT.

Restano da verificare la provenienza temporale e gli altri criteri S1. Nessuna correzione degli orari o sostituzione delle terne. Controlli accettati 0 su 59. La [PR #1212](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1212) ha integrato nel codice il confronto facoltativo in sola lettura per l’Owner. L’attivazione richiede la verifica dell’identità e dell’impronta del registro.

## 28 dicembre · Verifica preventiva S1 e firme MARS

### BKL-051 · Stato al 28 dicembre

Al controllo precedente erano disponibili 136 immagini su 177 (76,8%) e 45 terne complete. È una misura del trasferimento. I controlli S1 accettati restano 0 su 59. Per 47 file locali di sviluppo riferiti a 16 esposizioni, gli identificativi e gli MD5 non coincidono con quelli dei prodotti candidati esaminati. Il confronto SHA-256 copre le 354 mappe e 117 immagini rilette. Resta necessario controllare anche lo storico completo dello sviluppo, dei dati sintetici e dei campioni congelati.

I due master bias delle coppie 31–42 e 34–43 riportano rispettivamente 22 e 20 riferimenti di ingresso comuni tra i due sensori. Per ciascun riferimento esiste una corrispondenza di catalogo unica al secondo. I massimi assoluti di correlazione dei profili differenziati di riga e colonna restano sotto il 95º percentile delle 1.711 coppie di confronto per ciascun caso. I confronti condividono sensori. La misura spaziale non esclude un effetto temporale comune. Prosegue la raccolta dei 42 bias grezzi.

La [PR #1210](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1210) introduce il confronto preventivo Owner nel codice del servizio. Sono passati 40 test locali e nove controlli CI. Per usarlo occorre configurare il registro insieme alla coda transienti sul medesimo worker. La disponibilità in produzione resta da verificare. Con autenticazione Owner, inviare a `POST /v1/transient-analysis/campaigns/sample-preflight` le impronte di algoritmo e contratto e le due liste ordinate di 59 riferimenti e impronte delle richieste registrate. Il [contratto](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/1d5ce15d422a0e005408e956de0993aa1e1c5a0a/tools/scientific_transients/CAMPAIGN_INPUT_ARCHIVE.md) descrive i campi. Un registro mancante o impronte difformi interrompono il controllo. Il confronto non crea un piano e non autorizza il congelamento.

### BKL-046 · Verifica indipendente delle firme

In replica R16, il verificatore Python ha controllato le ricevute firmate con chiavi effimere da Node. Ai 24 casi precedenti si aggiungono sei rifiuti per ruoli coincidenti, impronta errata, ruolo assente, sessione booleana, campo duplicato e codifica non canonica. Superati 30 casi su 30 con un solo rilascio simulato. Il servizio operativo, la fonte di fiducia e la custodia canonica restano da qualificare. Nessuna autorizzazione R4 deriva da questi risultati.

### Percorso verso il rilascio

Le stime di pianificazione restano 8–14 giorni lavorativi per BKL-051 e 18–30 per BKL-046, in parallelo. La nuova verifica preventiva riduce il rischio di rilevare riusi tardi, ma non completa le prove scientifiche. La previsione assume dati e autorizzazioni disponibili, senza nuove acquisizioni sostitutive. Sono escluse le attese per EAGLE3, le revisioni Owner e i consensi Windows. Non è confermata una data di produzione.

Per BKL-051 restano la qualificazione del campione e del modello, la verità di riferimento, la revisione Owner, le esecuzioni sotto regole congelate e il pilota strumentale. Per BKL-046 restano l’integrazione delle chiavi operative e le prove delle famiglie scientifiche aperte. Le percentuali di copertura dei singoli controlli non misurano il completamento globale. Entrambe le milestone richiedono l’ammissione R4 per ogni prova PixInsight.

## 28 dicembre · Geometria dei 59 flat DECam e dipendenze S1

### Provenienza e geometria

Il controllo esteso ai 59 CCD comprende 683 esposizioni di flat distinte. Per 651 il catalogo ha fornito i dati richiesti e per 32 la durata è stata verificata negli header. Nessuno dei 683 identificativi di esposizione o MD5 degli input coincide con quelli delle pose scientifiche esaminate. Per la tabella di linearità il CCD 35 rimane l’unico con percorso diverso a parità di nome. L’identità del contenuto della tabella resta da accertare.

Per ciascuna delle 177 mappe di peso sono state confrontate sei regioni con il flat, usando la maschera DQ e una griglia di 49 traslazioni intere. La coordinata attesa nella mappa si ottiene aggiungendo 3 pixel su entrambi gli assi per i 50 flat da 2040 × 4088 e sottraendo un pixel per i 9 da 2048 × 4096. Il massimo di correlazione è unico nella posizione prevista in 1.062 regioni su 1.062. Il margine minimo sul secondo valore è 0,0510. Le regioni sono misure ripetute sugli stessi dati.

Nei primi 12 pixel del perimetro di ciascuna mappa tutti i 25.980.768 campioni aggregati hanno DQ diverso da zero. Con la traslazione centrata, la fascia esterna di tre pixel non coperta dai flat piccoli è quindi già esclusa. Questo riscontro locale non valida le distorsioni globali, l’allineamento dei bias o la fotometria.

### Indipendenza da verificare prima del congelamento

I 118 riferimenti bias della calibrazione scientifica e della costruzione dei flat hanno 106 nomi di base distinti. Dieci ricorrenze riguardano il medesimo CCD. Due collegano CCD diversi con sezioni disgiunte. Raggruppando cautelativamente per solo nome si ottengono 57 componenti, comprese le coppie 31–42 e 34–43. È una verifica di sensibilità a un fattore comune. Le componenti non misurano il numero di controlli statisticamente indipendenti.

Il [piano S1](BKL-051-S1-CONFIRMATORY-CAMPAIGN-2026-10-15.md) richiede ancora la verifica della verità di riferimento, delle dipendenze e della separazione dallo sviluppo, con revisione Owner prima del congelamento. Nessuna modifica al campione o alle soglie. Nessuna accettazione scientifica da questi controlli.

## 28 dicembre · Integrità DECam e ricevute MARS R16

### BKL-051 · Controlli prima della validazione S1

La rilettura integrale dei 117 file scientifici riutilizzati ha confermato dimensioni, MD5 e SHA-256 registrati. I 117 file rappresentano 39 terne. Il confronto non ha elaborato i pixel scientifici. Il piano separato elenca altre 60 esposizioni da conservare per arrivare a 177.

Al primo controllo su 40 terne complete (120 esposizioni, incluse tre del nuovo gruppo), gli identificativi CCD, le dimensioni e i riferimenti a bias, flat e maschera concordavano con i metadati attesi. La differenza assoluta tra DATE-OBS in UTC e MJD-OBS era inferiore a 0,45 ms. La durata ricavata da MJD-END e MJD-OBS differiva da EXPTIME di meno di 0,05 ms. Questi limiti descrivono il campione osservato. Non verificano l’orologio fisico né i tempi del pilota QHY695A.

Il controllo separato sui primi 42 flat ha riscontrato 486 esposizioni distinte, 454 tramite catalogo e 32 con durata controllata negli header originali. Dieci riferimenti bias coincidono sullo stesso CCD tra costruzione del flat e calibrazione scientifica. Altri due condividono il nome di base su CCD diversi (31 e 42, 34 e 43) con sezioni DETSEC disgiunte. Il CCD 35 indica un percorso diverso per la stessa denominazione della tabella di linearità. Questi indizi richiedono una verifica delle dipendenze prima di assumere l’indipendenza statistica. Nessuna terna è accettata da questo controllo.

### BKL-046 · Firma della ricevuta in replica

La nuova prova comprende i 19 scenari precedenti e cinque rifiuti aggiuntivi. Un emettitore simulato usa una terza chiave Ed25519 effimera distinta da operatore e custode. Un processo Node separato verifica la firma con la chiave pubblica fornita dalla stessa replica. Ha respinto dominio diverso, sfida diversa, scadenza modificata dopo la firma, firma troncata e firmatario errato. Solo il caso valido ha prodotto un rilascio simulato su 24 scenari.

Il test dimostra il controllo della firma nel laboratorio. Per la produzione restano da verificare la fiducia nella chiave operativa tramite fonte indipendente, il servizio reale e la custodia sul registro canonico. Nessuna ammissione R4 o esecuzione PixInsight deriva dal collaudo.

## 28 dicembre · BKL-051, pesi DECam e fondo fotometrico

### Verifica delle 177 coppie di mappe

Su 1.482.609.348 campioni, 17.925.322 hanno un flag DQ diverso da zero pur avendo peso positivo, inclusi 3.372.891 con codice 5. Altri 1.451 hanno DQ zero ma peso inutilizzabile. Restano 1.430.182.282 campioni con DQ zero e peso finito positivo. Le due versioni dell’adattatore concordano nei conteggi per ogni estensione, usando conteggi sintetici finiti e nessuna esclusione aggiuntiva. Nessun pixel scientifico candidato analizzato.

L’adattatore [integrato con la PR #1206](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1206) applica le esclusioni prima del ricampionamento, conserva i rifiuti precedenti e scarta i conteggi non finiti. La varianza va fornita separatamente. La completezza delle maschere, in particolare su S7, resta da verificare.

### Tre pose di sviluppo del CCD 33

Con registrazione locale per traslazione e PSF gaussiane, le sette sorgenti riproducono esattamente somme, covarianze ed esclusioni del calcolo con maschera esplicita. Passando dalla varianza unitaria al reciproco del peso i flussi restano identici. Aggiungendo una perturbazione di scala comune simulata dell’1%, lo scarto massimo della covarianza rispetto al modello analitico, diviso per il maggiore tra uno e il valore assoluto atteso, è inferiore a 1,31 × 10⁻¹⁴. È una verifica numerica.

Su una griglia di 100 posizioni senza preselezione del cielo vuoto, 67 hanno supporto comune sufficiente. Solo all’indice 19 il contributo dell’anello rispetto alla sua mediana supera in valore assoluto tre volte l’incertezza dell’intera apertura in tutte le pose. Il massimo sull’anello ricade sempre a (−6, −8) pixel dal centro dopo la convoluzione. Le differenze tra pose restano sotto 0,88 unità di rumore combinato in quadratura, senza riscalatura né termini condivisi. Il confronto esplorativo a posteriori conserva il fondo originale. Nessuna decisione di rilevamento o qualifica S1.

## 28 dicembre · Profili S7 e rilascio MARS in replica

### BKL-051 · Sviluppo separato dalle 177 pose

In tre pose di sviluppo abbiamo cercato massimi superiori ai quattro vicini, con contrasto rispetto alla loro media oltre otto scale robuste sopra la mediana e superiore al 70% dell’eccesso sul fondo. Tra i centri con DQ zero e peso positivo finito troviamo 3.294 picchi su S7, circa 134 per milione di pixel validi, contro 5,9–6,9 sui CCD 30, 32 e 33. Quattordici posizioni del sensore ricorrono tre volte e quattro due volte. Le 46 coincidenze esatte tra coppie scendono a 0–3 per traslazione nei confronti a ±16, 32, 48 e 64 pixel sui singoli assi, a supporto comune per asse.

Su 24.576 posizioni riutilizzate per intensità abbiamo sommato localmente profili senza rumore aggiunto. Le gaussiane integrate con larghezza a metà altezza di 2, 2,5, 3 e 4 pixel non generano nuove segnalazioni centrali, quelle larghe un pixel sì. Campionando con reinserimento i rapporti tra vicini e centro di 590 massimi luminosi con segnale anulare, otteniamo 25, 70, 72 e 74 nuove segnalazioni alle ampiezze centrali di 10, 20, 50 e 100 scale robuste. Tutte derivano da quattro profili. Nelle altre pose le otto posizioni previste sono misurabili e il massimo entro due pixel dal centro arrotondato resta sotto due scale robuste sopra il fondo locale.

Questi profili non hanno una classificazione indipendente. Il confronto non misura il tasso di falsi positivi e non distingue un transiente reale da un artefatto. Nessun veto automatico, nessun controllo S1 accettato.

### BKL-046 · Custodia MARS R16

In replica, 19 scenari con servizio simulato e registri temporanei su due volumi. Solo il caso valido completa il rilascio. I sei nuovi casi respingono il consumo preesistente a sinistra, a destra o su entrambi i registri, la scadenza, la sessione errata e l’operazione difforme. In questi sei casi i contenuti verificati dei registri e dello stato, escluso il file di lock, restano invariati. Restano da qualificare servizio e autorità di produzione. Nessuna ammissione R4.

## 28 dicembre · BKL-051 e maschere del CCD 31

Nella nuova combinazione esplorativa, 164 delle 177 estensioni DQ selezionate riportano un avviso sul fondo durante la mascheratura dei raggi cosmici. In 161 di queste 164 compare comunque il codice 5, presente anche nelle 13 senza avviso. Il [manuale NOAO, tabella 4-6](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf#page=97) associa questo codice ai raggi cosmici per la codifica recente delle esposizioni singole. L’avviso da solo non misura la completezza della maschera.

Le tre eccezioni appartengono al CCD 31 (S7). Nelle stesse tre esposizioni tutti gli altri 60 CCD disponibili presentano il codice 5. Estendendo il confronto alle stesse 177 esposizioni, incluse le tre iniziali, S7 resta senza codice 5 in 177 casi su 177, mentre i CCD 30 e 32 lo presentano entrambi in ogni posa. Le intestazioni riportano 16 versioni distinte della pipeline. Il confronto è descrittivo e riutilizza le stesse esposizioni.

L’assenza del codice non dimostra l’assenza di raggi cosmici. Per S7 occorre verificare la copertura con un riferimento indipendente prima di accettare la terna. Nessuna modifica alle maschere o alle soglie. Nessuna lettura dei pixel scientifici in questa verifica. Zero controlli S1 qualificati.

## 28 dicembre · Dimensioni dei master e doppio registro MARS

### BKL-051 · Confronto tra flat e mappe di peso

In tutte le 59 coppie bias–flat la sezione del rivelatore indicata da DETSEC concorda e copre 2048 × 4096 pixel. Le matrici archiviate hanno dimensioni 2040 × 4088 in 101 casi e 2048 × 4096 negli altri 17. DETSEC da solo non identifica l’origine della matrice.

Abbiamo verificato direttamente i flat dei CCD 24 e 38 rispetto alle mappe di peso delle sei pose. In ciascuna di sei regioni per posa abbiamo confrontato 49 traslazioni intere sullo stesso insieme di pixel validi, filtrando il logaritmo dei valori con un laplaciano locale limitato a ±0,03. Tutti i 36 massimi sono unici e cadono a (+3,+3) passando dagli indici del flat a quelli della mappa di peso. Le correlazioni al massimo variano da 0,134 a 0,393. Le regioni si ripetono nelle tre pose di ciascun CCD. Il riscontro è locale e non certifica l’uso storico del flat, la registrazione fisica globale o il campione S1.

### BKL-046 · Consumo della richiesta su due volumi

Con ricevute sintetiche e due cartelle temporanee su volumi distinti, un solo processo su otto ha consumato la richiesta concorrente. Tutti i sei tentativi successivi di riuso sono stati respinti senza cambiare i marcatori. Le prove comprendono la contesa, l’uscita dopo entrambe le scritture, l’arresto introdotto dal collaudo dopo la prima scrittura verificata e tre stati costruiti separatamente (solo primo marcatore, solo secondo, primo troncato).

La replica verifica il rifiuto del riuso. Non dimostra il recupero del servizio dopo un’interruzione elettrica o la perdita di entrambi i registri. Restano aperti la fiducia di produzione e il collaudo con l’identità del servizio. R4 invariato.

## 28 dicembre · Verifica congiunta delle 59 terne esplorative

### BKL-051 · Copertura e registrazione

Il confronto riguarda 59 terne candidate, con 59 CCD e programmi distinti, 177 esposizioni e 708 identificativi MD5 distinti dichiarati dall’archivio per immagini grezze, immagini calibrate, pesi e maschere. Le separazioni minime nominali sono 5,164° e 105.703 secondi circa. Del primo gruppo di tre alternative, una ha superato il confronto discreto con Horizons. Per le due alternative successive la ricerca JPL non ha restituito oggetti. Restano da dimostrare la verità di riferimento e l’indipendenza statistica.

Tutte le 59 terne mantengono supporto sufficiente per la misura sintetica. Nelle finestre da 129 × 129, 2.941.295 posizioni sono valide, 2.604 hanno peso positivo ma maschera di qualità attiva e 1.558 falliscono entrambi i controlli. Nessuna posizione è scartata per il solo peso. Dopo la registrazione e la convoluzione, le maschere comuni da 25 × 25 escludono complessivamente 314 posizioni. Le due griglie hanno dimensioni e funzioni diverse.

I 118 rapporti di varianza delle differenze adiacenti rispetto al modello indipendente vanno da 0,576493 a 1,119132. Lo scarto assoluto massimo tra covarianza per fattori e somma diretta è 5,41 × 10⁻¹³ come limite superiore arrotondato. Il modello usa conteggi sintetici e rumore unitario. Non misura il rumore fisico delle pose.

### Provenienza delle calibrazioni

Dei 118 riferimenti a bias e flat, 116 concordano con il ruolo nel catalogo. Per i CCD 24 e 38 il catalogo e l’intestazione primaria indicano `zero`, mentre la cronologia delle estensioni documenta `mkflatcor`. I 21 nomi del CCD 24 e gli 8 del CCD 38 trovano ciascuno una corrispondenza temporale univoca al secondo nei dati interrogati. Le intestazioni grezze confermano flat in banda z da 11 secondi e in banda u da 30 secondi, rispettivamente. Questo confronto non prova l’identità dei byte elaborati storicamente.

Per entrambi i flat il bias indicato ha una data osservativa precedente di un giorno a quella del bias delle pose scientifiche. La ragione resta da verificare. Le terne condividono con lo sviluppo lo stesso nome di base della maschera dei pixel difettosi. Nessun congelamento, adozione o accettazione S1.

## 28 dicembre · Undici campi aggiuntivi e riuso del mandato MARS

### BKL-051

Delle 15 terne individuate nelle finestre del mese a partire dal giorno 8, 11 superano il controllo degli orari. Per queste 11 esiste una combinazione con le 48 preliminari che mantiene separazioni nominali maggiori di 5° e di almeno 24 ore. Le finestre centrali da 65 × 65 hanno maschera pulita. Il controllo su 129 × 129 trova almeno un CCD pulito per otto terne prima dell’assegnazione. Questo gruppo può differire dalle otto terne risultanti dal controllo orbitale.

Su 33 pose [SB Identification](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) restituisce 113 coppie oggetto–posa per 38 oggetti in sette campi. Al sito W84 abbiamo confrontato la distanza dal punto di misura con il semiasse maggiore a 3σ di [Horizons](https://ssd.jpl.nasa.gov/horizons/manual.html) all’inizio, a metà e alla fine di ogni esposizione nominale.

- 104 coppie hanno margine positivo nelle tre epoche.
- Sei coppie hanno almeno un margine non positivo e per tre manca il dato. Restano incerti i CCD 47, 50 e 51.
- Proseguono quattro campi con margini positivi e quattro senza oggetti riportati.

Questi controlli discreti non dimostrano copertura continua, assenza di contaminazioni o indipendenza statistica. Nessuna sostituzione adottata e nessun caso qualificato S1.

### BKL-046

In replica NTFS con chiave HKCU temporanea e firme effimere, il preparatore verifica il marcatore di consumo prima di leggere i file di preparazione. Dopo 20 ripristini, 20 tentativi di riuso sono stati respinti. Il recupero ha respinto 20 marcatori mancanti e 20 alterati. La prova copre sottoprocessi distinti con la stessa chiave di registro. Non copre il ripristino ostile del registro, la perdita di alimentazione o la fiducia in produzione. R4 invariato.

## 28 dicembre · Registrazione delle nove riserve DECam

Abbiamo verificato le 27 mappe di peso delle nove terne rimaste dopo il controllo orbitale. Nelle finestre da 129 × 129 tutte le 449.307 posizioni hanno peso valido e maschera di qualità pulita. Il conteggio riguarda le finestre, che possono ripetere posizioni del rivelatore.

Con geometria WCS da intestazione, segnali sintetici e due componenti di rumore unitario (una indipendente e una condivisa per indice del rivelatore), lo scarto massimo assoluto tra la covarianza calcolata per fattori e la somma diretta è 3,27 × 10⁻¹³. I 18 rapporti di varianza tra differenze adiacenti e modello indipendente vanno da 0,935916 a 1,077210. Questa prova verifica il calcolo. Le ampiezze fisiche restano da calibrare.

Le 27 pose riportano lo stesso nome di maschera dei pixel difettosi delle 16 pose di sviluppo. I nomi di bias e flat non coincidono. A parità di indice nella matrice, 61.371 posizioni delle finestre risultano segnalate almeno una volta nello sviluppo e nessuna in tutte e 16 le pose. Il confronto per indice non dimostra né la corrispondenza fisica né l’indipendenza statistica.

Nessuna lettura dei pixel scientifici delle riserve, sostituzione o accettazione S1. Restano da verificare la provenienza delle calibrazioni e la verità di riferimento.

## 28 dicembre · Orbite delle riserve e firma di recupero MARS

### BKL-051 · Undici terne di riserva

Sulle 33 pose abbiamo verificato le coordinate e i tempi centrali nominali. Le risposte di [JPL SB Identification](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) riportano 78 coppie oggetto–posa per 26 oggetti. Abbiamo confrontato la distanza dal punto di misura con il semiasse maggiore a 3σ di [Horizons](https://ssd.jpl.nasa.gov/horizons/manual.html) all’inizio, a metà e alla fine di ogni posa interessata per W84.

- 69 coppie hanno margine positivo alle tre epoche.
- 6 hanno almeno un margine non positivo.
- Per 3 manca il dato di incertezza.

Tra le riserve restano irrisolti i CCD 43 e 50. Quattro terne hanno margini positivi per tutti gli oggetti restituiti e cinque non hanno segnalazioni. Le nove terne passano alla verifica geometrica. Il controllo discreto non garantisce copertura continua, completezza del catalogo o assenza di contaminazione. Nessuna riserva adottata e nessun controllo S1 qualificato.

### BKL-046 · Firma dell’intento in replica

Nei 20 scenari di ripristino, il laboratorio ha fornito una chiave pubblica Ed25519 e un valore casuale distinto per tentativo. Il preparatore ha respinto una firma prodotta con una chiave diversa prima di creare il registro di intento. Il processo di recupero ha respinto sia il valore di tentativo errato sia la modifica congiunta dell’intento e della sua impronta in HKCU. Abbiamo verificato 60 rifiuti e 20 ripristini.

La chiave privata è rimasta nel processo di prova. Restano da qualificare la fiducia nella chiave di produzione e la prevenzione persistente del riuso. Nessuna modifica al registro canonico R4.

## 28 dicembre · Riserve DECam e ripristino dopo uscita del preparatore

### BKL-051 · Ricerca preliminare di alternative

Abbiamo mantenuto inalterate le 59 terne candidate. In una simulazione separata abbiamo mantenuto fisse 39 terne e confrontato 16 terne di altri programmi con i 20 CCD interessati da problemi geometrici o orbitali. Delle 320 combinazioni, 241 rispettano le distanze dai campi mantenuti, l’intervallo temporale e il controllo della maschera nel quadrato centrale di 49 × 49 pixel.

È stato possibile assegnare simultaneamente 15 terne a CCD diversi mantenendo oltre 5° tra i punti, almeno 24 ore tra gli intervalli e nomi distinti dei riferimenti di calibrazione. Tutte le 15 assegnazioni hanno il quadrato di 129 × 129 pixel senza segnalazioni nelle tre maschere. Le 39 terne di confronto restano da qualificare.

Sette assegnazioni avevano riscontri locali preliminari sia per i tempi sia per i master. Per altre due abbiamo confrontato le intestazioni grezze ed elaborate di sei pose. Per ulteriori due abbiamo recuperato i riferimenti di quattro master di bias e flat e verificato i metadati delle estensioni dal [NOIRLab](https://astroarchive.noirlab.edu/). Il totale sale a 11 su 15. Per quattro mancano i riscontri sui master. Restano da verificare orbite, calibrazione, incertezza, riferimento nullo e indipendenza. Nessuna sostituzione o qualifica S1.

### BKL-046 · Recupero MARS in un processo distinto

Nella replica NTFS abbiamo verificato 20 ripristini dopo l’uscita del preparatore, compresi quattro arresti durante la creazione dei collegamenti di sicurezza. Il processo di recupero ha riletto l’impronta dell’intento da una chiave HKCU temporanea. Ha respinto l’impronta mancante, l’intento alterato, il blocco occupato e la sostituzione di un file con un altro di contenuto identico.

L’impronta è nello stesso contesto utente e manca un’attestazione indipendente. La prova impiega un CURRENT sintetico ed esclude il guasto di alimentazione e le modifiche concorrenti ostili. Il registro R4 di produzione è invariato.

## 28 dicembre · Incertezze orbitali nei campi DECam

### BKL-051 · Verifica delle posizioni originali 59c

Le interrogazioni iniziali di [JPL SB Identification](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) hanno restituito 516 coppie oggetto–posa per 173 oggetti distinti. Abbiamo interrogato [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/manual.html) dalla posizione W84 a inizio, metà e fine di ciascuna posa, usando MJD-OBS ed EXPTIME. Per ciascuna delle tre epoche abbiamo sottratto alla distanza dal punto di misura il semiasse maggiore dell’ellisse di incertezza a 3σ.

| Risultato per coppia oggetto–posa | Coppie |
| --- | ---: |
| Margine positivo alle tre epoche | 438 |
| Margine nullo o negativo in almeno un’epoca | 39 |
| Semiasse non disponibile | 39 |

Dieci terne hanno almeno un’incertezza mancante e nove almeno un margine non positivo. Quattro rientrano in entrambi i gruppi. Le 15 terne da approfondire riguardano i CCD 7, 11, 15, 19, 24, 27, 28, 29, 38, 40, 50, 51, 56, 57 e 60. Sono distinte dalle cinque con supporto geometrico insufficiente.

Per 13 terne tutti i margini disponibili sono positivi e completi per gli oggetti restituiti. Per altre 31 la ricerca iniziale non ha restituito oggetti. Tre istanti non coprono l’intera traiettoria o l’estensione delle aperture. Un margine non positivo non dimostra contaminazione e una ricerca vuota non prova l’assenza di oggetti. Nessuna modifica al campione e zero controlli S1 qualificati.

## 27 dicembre · Riuso delle esposizioni e recupero MARS

### BKL-051 · Separazione dallo sviluppo

Abbiamo confrontato le intestazioni primarie di 177 immagini candidate con quelle di 16 immagini di sviluppo DECam locali. EXPNUM, OBSID e orari di inizio sono distinti. Fra i due gruppi la distanza minima tra puntamenti è 10,4076° e la distanza temporale minima è 587.807 secondi. Nessuna coppia condivide la stessa notte convenzionale, definita come il valore di (MJD − 0,5) arrotondato per difetto.

Abbiamo verificato in memoria il metodo di controllo del campione alla revisione 817cfd25. Per ciascuna delle tre categorie (sviluppo, sintetico, campione congelato) abbiamo simulato il riuso della sola impronta, del solo identificativo di immagine o del solo identificativo di esposizione. Tutte le nove collisioni hanno aggiunto il motivo di esclusione previsto. I tre controlli disgiunti hanno lasciato invariato il risultato di base.

La replica usa identificativi provvisori e raggruppa le dipendenze ignote senza presumere indipendenza. Restano aperti quattro requisiti del controllo di base.

- Verifica degli orari di acquisizione.
- Calibrazione con modello completo di incertezza.
- Separazione dei gruppi di dipendenza.
- Revisione autenticata degli input da parte dell’Owner.

L’inventario locale è parziale. Restano da verificare il registro privato completo, i riferimenti nulli e la comparabilità fisica delle bande. Nessun congelamento o avvio scientifico.

### BKL-046 · Recupero della configurazione comune MARS e F06

Su NTFS in replica, 16 sequenze hanno ripristinato i byte e le identità dei file iniziali. In 14 casi abbiamo anche interrotto il processo figlio durante il ripristino. In tutti i casi il figlio si è interrotto dopo la rimozione dei collegamenti di sicurezza e prima di ripristinare il valore HKCU. Al riavvio il controllo ha verificato la presenza di un solo collegamento per file prima del riallineamento. Un’ulteriore esecuzione ha riconosciuto lo stato ripristinato.

Il controllo ha respinto il blocco occupato, l’intento alterato e la sostituzione di un file con un altro di contenuto identico. Il processo padre ha fornito l’impronta dell’intento. La prova impiega un CURRENT sintetico e una chiave HKCU temporanea. Restano fuori dall’ambito il guasto del padre, la perdita di alimentazione, le modifiche concorrenti ostili e l’attivazione in produzione.

## 27 dicembre · Scelta del fondo sul CCD 33 di sviluppo

### BKL-051 · Confronto fotometrico

Abbiamo mantenuto il fondo previsto dal protocollo. Sulle tre pose da 900 s, spostare l’anello da [16, 22] a (22, 28] pixel riduce il residuo assoluto mediano della terza sorgente da 0,8036 a 0,0971 mag con apertura di raggio 12 pixel. Sulle altre sei sorgenti migliorano 7 confronti su 16 e la mediana sale da 0,0490 a 0,0657 mag. Due confronti non sono utilizzabili. Le coppie condividono le pose.

Abbiamo verificato la stessa scelta su 316 posizioni già selezionate nel campo di sviluppo. Per ciascun raggio usiamo solo le posizioni con tre misure complete per entrambi gli anelli. Sottraiamo la mediana locale e riportiamo i conteggi alla scala della prima posa tramite MAGZPT. La dispersione è la differenza tra massimo e minimo delle tre pose, anche per flussi netti negativi.

| Raggio in pixel | Posizioni complete | Dispersione ridotta | Mediana iniziale | Mediana con anello esterno |
| --- | ---: | ---: | ---: | ---: |
| 8 | 166 | 81 | 340,57 | 346,74 |
| 10 | 165 | 80 | 465,72 | 480,16 |
| 12 | 165 | 82 | 598,81 | 617,08 |

Le posizioni possono contenere sorgenti e condividere pixel. I risultati descrivono il sottoinsieme misurabile e non dimostrano variabilità o indipendenza. Nessun cambiamento alle soglie, nessun controllo S1 qualificato.

## 27 dicembre · Inventario DECam completo e ripristino R4 in replica

### BKL-051 · 59 terne candidate

Abbiamo incrociato le impronte di 177 immagini, 177 mappe dei pesi e 177 maschere di qualità. Le 54 terne con supporto geometrico sufficiente restano candidate. Sui CCD 43, 47, 25, 23 e 46 mancano rispettivamente 33, 8, 8, 1 e 46 pixel del nucleo comune. Le 25 posizioni alternative su otto CCD superano il controllo delle maschere con i pesi reali. Nessuna è stata adottata. Cambiare posizione nella stessa esposizione non aggiunge un controllo indipendente.

Per stimare la sensibilità al fondo abbiamo simulato la stella Gaia più vicina con flusso unitario. Sul CCD 60, in uno scenario Moffat con registrazione e maschere reali, il nucleo riceve lo 0,0875% del flusso e il fondo sottratto equivale al 10,1881%. La risposta netta è quindi negativa. La geometria di questa apertura differisce da quella della precedente prova ideale.

In un secondo esperimento abbiamo permutato tre larghezze gaussiane sulle tre pose. Per ciascuna delle 25 posizioni abbiamo verificato sei permutazioni con tre assegnazioni dei filtri. Lo scarto massimo fra pose, in percentuale del flusso simulato, è 0,0952% con larghezze abbinate, 1,0741% con filtro costante e 1,7086% con assegnazione ciclica errata. I massimi possono riguardare stelle diverse. Sono prove di sensibilità con profili ipotetici. Non misurano il flusso reale, la contaminazione dell'intero campo o il tasso di falsi positivi.

Restano zero controlli S1 qualificati. Prima del congelamento servono fra l'altro verità nulla documentata, gruppi indipendenti, modello fotometrico verificato e revisione Owner autenticata secondo il [piano S1](BKL-051-S1-CONFIRMATORY-CAMPAIGN-2026-10-15.md).

### BKL-046 · Interruzione del passaggio di versione

Il client F06 candidato ha verificato la bozza da 24 file senza ricodificarla. Il caso valido ha raggiunto il punto di avvio simulato. Sette anomalie si sono fermate prima. In una prova separata Python ha respinto la nuova impronta con il vincolo installato. Con l'impronta storica la prova si è fermata prima dell'attivazione.

Su NTFS locale e con una chiave Windows temporanea in HKCU abbiamo interrotto il processo di sostituzione in 16 punti. Solo le configurazioni iniziale e finale hanno accettato il rispettivo vincolo. I 14 stati intermedi hanno respinto entrambe le versioni. Il processo di controllo ha ripristinato i contenuti in tutti i casi e rimosso la chiave temporanea. CURRENT era sintetico. Restano da qualificare la transizione in HKLM e il recupero se si interrompe anche il processo di controllo. Nessuna ammissione R4.

## 27 dicembre · Controlli DECam e compatibilità F06 con MARS

### BKL-051 · 52 terne esaminate su 59

Su 156 esposizioni, 49 terne conservano supporto sufficiente per il confronto geometrico. Alle esclusioni sui CCD 43 e 47 si aggiunge il CCD 25, con otto pixel del nucleo comune esclusi. La rilettura degli archivi da 40 a 52 terne conferma i risultati precedenti. Restano sette terne. Nessuna posizione alternativa è stata adottata. Queste verifiche di geometria, maschere e pesi non qualificano ancora alcun controllo scientifico S1.

### BKL-046 · Custodia MARS e compatibilità con BKL-051

Nelle repliche R12–R15 abbiamo verificato variazioni dei file e della loro identità e integrato i controlli nel modulo del coordinatore. Nella R16 un secondo processo Windows ha provato ad acquisire il blocco per F06. Su 13 scenari, solo il rilascio valido ha permesso il passaggio a F06. Cinque guasti tardivi hanno trattenuto la prenotazione anche dopo la chiusura del blocco. Gli altri sette casi sono stati respinti prima. Il servizio era simulato.

Il manifest proposto conserva 13 file, sostituisce il coordinatore e il punto di ingresso F06 e aggiunge nove moduli. Il client storico 01g4 accetta un elenco fisso di 15 file e respinge il nuovo insieme. Il client candidato ha verificato 24 file in memoria con chiavi effimere, percorso di laboratorio e manifest ricodificato. Ha respinto 24 singole alterazioni, tre insiemi errati, un collegamento RQ–ARB difforme e un’impronta CURRENT errata.

Prima dell’installazione occorre generare nuove ricevute per il manifest esatto, riallineare il launcher e il vincolo RegistryIdentity a CURRENT e verificare la transizione sotto blocco. La replica non ha richiesto ammissioni R4 né usato chiavi operative.

## 27 dicembre · Fotometria delle posizioni alternative e registro MARS

### BKL-051 · 46 terne e 25 posizioni alternative

Le maschere e i pesi di 138 esposizioni consentono il confronto geometrico per 44 terne su 46. Nei CCD 43 e 47 mancano rispettivamente 33 e 8 pixel del nucleo comune. Le nove alternative già verificate con i pesi reali hanno supporto sufficiente. Nessuna è stata adottata. Restano 13 terne da controllare e zero controlli S1 qualificati.

Su 59 posizioni originali e 25 alternative, il conteggio dei centri Gaia per zona concorda fra griglia comune e griglia di ciascuna posa in tutti i 252 confronti. Nessun centro catalogato cade entro 12 pixel dalle alternative nel modello usato. Le sorgenti senza moto proprio misurato sono state mantenute alle coordinate di catalogo.

Per ciascuna alternativa e posa abbiamo simulato la sola sorgente Gaia più vicina con flusso unitario, sei profili Moffat e apertura ideale senza maschere. Fra i 450 casi, il massimo valore assoluto dopo sottrazione del fondo con apertura di raggio 3 pixel è lo 0,167% del flusso simulato sul CCD 60. A profilo fisso, la massima escursione fra pose è lo 0,0126% del flusso simulato. Il contributo complessivo del campo e la significatività di un eventuale transiente restano da misurare.

Per il CCD 9 abbiamo verificato impronte e intestazioni di nove file, maschere e pesi di 21 ritagli. La misura dei flussi resta sospesa in attesa della decisione Owner sulla separazione della calibrazione dallo sviluppo.

### BKL-046 · Record di rilascio MARS R11

La replica lega le impronte di acquisizione e del processo originale ai record scritti durante la prova e verifica il riferimento al record del descrittore nella ricevuta. Su 15 scenari, uno ha prodotto il rilascio. Una collisione e quattro alterazioni dei record hanno trattenuto la prenotazione. Gli altri nove casi sono stati respinti. Servizio, chiavi operative e integrazione reale restano da qualificare. Nessuna ammissione R4.

## 27 dicembre · Estensione Gaia a 59 campi e processi MARS in replica

### BKL-051 · Catalogo e maschere

Per ciascuno dei 59 campi abbiamo esaminato la corona tra 36 e 180 secondi d’arco del catalogo Gaia DR3 e proiettato le sorgenti sulle tre pose. Le 46.036 occorrenze sono conteggiate per campo, senza deduplicazione tra campi. Per 34.510 abbiamo propagato linearmente il moto proprio dal 2016 al centro della posa. Per le altre 11.526 abbiamo usato le posizioni di catalogo. Nelle 177 proiezioni la distanza minima dal centro di prova è rispettivamente 136,74 e 136,91 pixel nei due gruppi. Questo controllo esterno non esclude contaminazioni interne, moti sconosciuti o sorgenti assenti dal catalogo.

Separatamente, le maschere e i pesi di 126 esposizioni consentono il confronto geometrico per 41 terne su 42. Resta escluso il CCD 43. Nessuna posizione alternativa è stata adottata. Restano da verificare 17 terne, la risposta delle bande e l’idoneità scientifica del campione. Zero controlli S1 qualificati.

### BKL-046 · Custodia e rilascio MARS

R9 ha verificato identità e uscita di processi Python reali su Windows, con lo stesso eseguibile per i cinque ruoli. R10 ha collegato i processi testimone alle firme Node con chiavi effimere. Su 12 scenari in replica, il caso valido ha prodotto un rilascio. Una collisione e un record modificato hanno lasciato la prenotazione trattenuta. Gli altri nove casi sono stati respinti. Questi risultati riguardano il registro di prova. Restano da qualificare il servizio e le chiavi operative. Nessuna ammissione R4 o osservazione con PixInsight.

## 27 dicembre · Rumore condiviso DECam e verifica dei pacchetti MARS

### BKL-051 · 40 terne e 78 differenze tra pose consecutive

Abbiamo verificato la geometria, i pesi e le maschere di 120 esposizioni. Su 40 terne, 39 conservano supporto sufficiente. Il CCD 43 resta escluso dal calcolo. L’analisi usa conteggi e rumore sintetici. Nessun controllo S1 è qualificato.

Abbiamo variato dallo 0% al 100%, a passi di 25 punti percentuali, la frazione di varianza comune allo stesso pixel del rivelatore, mantenendo fissa la varianza marginale. Per ciascuna differenza abbiamo diviso la varianza simulata per quella con rumori indipendenti. Con una frazione comune del 50% abbiamo ottenuto questi estremi.

| CCD | Distanza tra i centri sul rivelatore | Rapporto di varianza |
| --- | ---: | ---: |
| 57 | 1,035 pixel | 0,5166 |
| 19 | 11,086 pixel | 1,1189 |

Il segno della covarianza dipende dai pesi con cui i pixel contribuiscono alla misura, compresa la sottrazione del cielo. In 15 differenze su 78 il coefficiente di correlazione della componente condivisa simulata è inferiore a −10⁻¹⁰. La distanza da sola non determina il rapporto. La frazione comune reale resta da misurare.

Le 16 alternative sui CCD 18, 27, 48 e 51 conservano il supporto anche con le mappe dei pesi reali. Sul CCD 55 sia la posizione originale sia l’alternativa conservano 81 pixel centrali e 192 di cielo. Il controllo Gaia esteso fino a 180″ copre ora 34 campi originali. Delle 25.105 sorgenti aggiuntive, 19.415 hanno moto proprio disponibile. Con propagazione lineare per queste e posizione fissa per le altre, la distanza minima dai centri è 136,74 pixel. Nessuna alternativa adottata.

### BKL-051 · Due terne N662

Le sei intestazioni delle maschere e i metadati dei tre prodotti per posa riportano N662 DECam c0009 6620.0 172.0. Interpretando gli ultimi due campi in ångström si ottengono 662 e 17,2 nm. La [tabella 1 dello studio DECam sulle Nubi di Magellano](https://arxiv.org/pdf/2409.04846#page=4) indica una larghezza a metà altezza di 16 nm. Dalla figura raster della stessa pagina si ricavano 16,94–17,34 nm variando riga e soglia cromatica. Questo intervallo descrive la sensibilità della lettura del grafico.

In 66 scenari sintetici abbiamo confrontato larghezze di 16 e 17,2 nm per profili rettangolari o gaussiani con picco unitario, usando righe gaussiane da 653 a 671 nm. La variazione massima della frazione di fotoni trasmessi sul reticolo provato è circa 50 punti percentuali per il rettangolo e 5,21 per la gaussiana. Nessuno dei due modelli misura la risposta effettiva delle esposizioni. La discrepanza resta aperta.

### BKL-046 · Identità della richiesta MARS

R7 registra la copia verificata della richiesta. Su 19 scenari ha respinto anche sostituzione, cancellazione e modifica dell’impronta dopo la verifica. R8 legge i pacchetti firmati da file e confronta prenotazione, impronta del descrittore e identificativo della richiesta. Su 23 casi si osservano un rilascio, due prenotazioni trattenute e 20 rifiuti. Il controllo monouso vale per la singola istanza. Restano simulati servizio, custodia delle immagini eseguibili e uscite dei processi. Le chiavi sono effimere. Nessuna qualifica operativa o ammissione R4.

## 27 dicembre · Contaminazione stellare e rilascio MARS in replica

### BKL-051 · 35 terne e 177 proiezioni di catalogo

Su 105 esposizioni con pesi e maschere reali e conteggi sintetici, 34 terne hanno supporto sufficiente e il CCD 43 resta escluso dal calcolo. Il CCD 48 supera il controllo delle maschere, ma presenta sorgenti vicine. Il supporto geometrico da solo non basta per accettare un riferimento nullo.

Sulle 177 proiezioni delle 59 posizioni originali abbiamo confrontato Gaia DR3 entro 36″ con il punto medio di ciascuna posa. Abbiamo propagato linearmente le coordinate quando il moto era disponibile. Entro 12 pixel risultano 13 sorgenti con moto noto e quattro a posizione fissa per mancanza di moto. Entro cinque pixel restano quattro sorgenti con moto noto sui CCD 49, 55 e 60. I 1.380 confronti su 460 sorgenti senza moto descrivono lo spostamento necessario per entrare nelle aperture. Non misurano il moto.

L’estensione da 36″ a 180″ documentata qui copre 12 campi originali e 25 posizioni alternative su otto CCD. Le sorgenti aggiuntive restano oltre 137 pixel nel primo gruppo e oltre 106 nel secondo, nelle ipotesi indicate. Restano aperte la completezza del catalogo e la contaminazione dovuta alle ali del profilo stellare.

### BKL-051 · Posizioni esplorative

Sugli ulteriori CCD 18, 27, 48, 50 e 51 abbiamo esaminato otto spostamenti per campo. Superano il controllo preliminare rispettivamente 4, 8, 1, 0 e 3 posizioni. Le mappe dei pesi reali coprono le prime 13 alternative sui CCD 18, 27 e 48. Sul CCD 51 una sorgente senza moto noto dista appena 12,032 pixel da una delle alternative.

Sul CCD 50 abbiamo quindi esplorato 148.225 punti in un quadrato di ±24 pixel con passo di 1/8 di pixel. Il massimo campionato della distanza minima dalle stelle nelle tre pose è 19,464 pixel. Il limite superiore geometrico derivato dalla prima posa è 19,553 pixel. Per il massimo campionato, il confronto lineare con i soli oggetti restituiti da JPL dà una distanza minima prudenziale di 64,27″. Con i pesi reali sia la posizione originale sia quella esplorativa conservano tutti gli 81 pixel centrali e i 192 pixel del cielo. Restano da verificare le incertezze orbitali e la validità del riferimento nullo con una valutazione indipendente. Nessuna posizione adottata e nessun controllo S1 accettato.

### BKL-046 · Custodia degli archivi e rilascio MARS

La replica R6/R16 ha superato dieci scenari con chiavi effimere. La prova successiva con MarsLease R2 isolata ha prodotto un rilascio, due prenotazioni trattenute e dieci rifiuti in 13 scenari. Se l’autorità viene meno dopo la scrittura della ricevuta, la ricevuta e la prenotazione attiva restano entrambe presenti. La verifica ha usato uno scanner simulato e registrazioni sintetiche. Restano da qualificare servizio operativo e integrazione completa. Nessuna ammissione R4.

## 27 dicembre · Copertura del campione DECam e limiti della selezione

### BKL-051 · 32 terne con supporto sufficiente su 33 esaminate

Abbiamo verificato 99 esposizioni, pari a 33 delle 59 terne candidate. Su CCD 43 la terza posa presenta 223 pixel segnalati dalla maschera di qualità (DQ = 5) anche se hanno peso positivo. Dopo la propagazione della maschera con le PSF simulate mancano 33 degli 81 pixel centrali. Il centro resta valido, ma per il cielo sono disponibili solo 112 pixel su 192. Il controllo esclude questa posizione.

Nelle 99 finestre da 129 × 129 pixel abbiamo contato 1.644.197 pixel validi, 2.561 esclusi solo dalla DQ e 701 esclusi anche dal peso. Nessuna esclusione dovuta al solo peso. Per le 32 terne valutabili lo scarto massimo fra le due implementazioni del calcolo di covarianza è inferiore a 7 × 10⁻¹³. Abbiamo usato geometria e maschere reali con conteggi e rumore simulati. I pixel scientifici del campione restano esclusi dal calcolo.

### BKL-051 · Verifiche prima della selezione

La previsione sulle sole DQ, assumendo pesi positivi, segnala copertura insufficiente sui CCD 23, 25, 43, 46 e 47. Abbiamo esaminato 25 possibili spostamenti su otto CCD senza adottarne alcuno. Per 122 sorgenti Gaia prive di moto proprio la posizione statica lascia incertezza sulla contaminazione. Le 447 verifiche geometriche indicano un minimo di circa 223 mas/anno per raggiungere il bordo a 12 pixel. Questo valore descrive lo spostamento necessario, non il moto osservato.

I programmi e le notti delle 59 terne sono distinti. Il campionamento delle impronte sul cielo non dimostra l’indipendenza statistica. Restano da verificare le altre 26 terne, la contaminazione e la selezione indipendente. Nessun controllo S1 accettato. Il protocollo separato sulle sette stelle del CCD 9 resta in attesa della decisione Owner prima di leggere i ritagli.

## 27 dicembre · Controlli locali DECam e persistenza delle ricevute MARS

### BKL-051 · Campione candidato e maschere

Abbiamo verificato 87 esposizioni di 29 terne su 59. Nelle finestre da 129 × 129 pixel risultano 1.445.250 pixel validi, 1.985 segnalati soltanto dalla maschera e 532 invalidi per entrambi i criteri. Sul CCD 39 i 61 pesi negativi privi di segnalazione si trovano tutti fuori dalle finestre, a una distanza minima di 154,6 pixel dai centri. Restano zero controlli S1 qualificati.

Con conteggi e rumore unitari simulati, la perdita di parte dell’anello di cielo sui CCD 11, 16 e 21 aumenta la varianza delle differenze fino al 19,3% rispetto alla copertura completa simulata. Sul CCD 36 le 18 esclusioni cadono fuori dall’apertura e dall’anello. Questi risultati dipendono dalla geometria e dal modello adottato.

La covarianza tra pose può avere entrambi i segni. Sul CCD 37 il rapporto tra varianza simulata con una componente condivisa e varianza a componenti indipendenti vale 0,986 per la prima differenza e 1,116 per la seconda. In quest’ultima prevalgono prodotti di pesi di segno opposto sullo stesso pixel del sensore.

### BKL-051 · Larghezza stellare e profondità

Tutte le 87 pose riportano la larghezza stellare FWHM su 61 CCD. Nelle 48 con SEEINGP, il valore globale differisce dalla mediana dei CCD di meno di 0,005 pixel. Nelle altre 39 manca SEEINGP. Conserviamo separatamente larghezza del singolo CCD e mediana del campo.

Sulle prime 84 pose abbiamo confrontato la variazione di profondità dichiarata fra pose consecutive con quella stimata da MAGZERO meno 2,5 volte il logaritmo in base dieci del prodotto fra FWHM locale e rumore stimato dai pesi. Su 32 confronti disponibili lo scarto assoluto mediano è 0,022 mag. Nel caso peggiore, sul CCD 13, il termine di larghezza contribuisce per +0,347 mag, il rumore per −0,038 mag e il resto per −0,003 mag. Lo scarto totale prima degli arrotondamenti è +0,307 mag. Le due stime condividono dati di ingresso. Nessuna profondità mancante è stata sostituita.

### BKL-051 · Riscontro grezzo di sviluppo

Sul CCD 33, nella prima posa, il disco decentrato di raggio 3 misura il 4,95% del flusso centrale sul grezzo dopo sottrazione del cielo e il 4,98% dopo calibrazione. Sugli stessi 28 pixel del sensore il segnale netto passa da 2.277 ADU a 28 e −49 ADU nelle pose successive, con la stella spostata. Il pixel più luminoso raccoglie il 22,8% del segnale positivo del disco. Il massimo nelle 672 combinazioni di sei profili stellari riscalati e 112 ritagli di fondo è 13,3%. Il confronto riusa gli stessi dati e non simula nuovo rumore fotonico della sorgente. Nessuna classificazione fisica o esclusione deriva da questa analisi esplorativa.

### BKL-046 · Adattatore MARS R6 in replica

ARB e RQ hanno approvato la replica offline con attestazione simulata. Superati 21 casi funzionali e nove scenari di persistenza. Un solo processo su otto ha consumato il documento. Il riuso è stato respinto anche dopo interruzione tra le scritture e dopo la perdita di uno dei due marcatori. La verifica riguarda volumi logici distinti. Restano da qualificare la custodia del servizio e le chiavi operative. La prova non copre perdita di entrambi i marcatori, interruzione dell’alimentazione o atomicità tra volumi. Nessuna ammissione R4.

## 27 dicembre · Fotometria DECam e inventario MARS

### BKL-051 · Calibrazione e controlli candidati

Il controllo tecnico è passato da 20 a **25 terne su 59**. Nelle 75 finestre da 129 × 129 pixel abbiamo contato 1.246.141 pixel validi, 1.533 segnalati soltanto dalla maschera di qualità e 401 segnalati anche dal peso. Nessun pixel è stato scartato per il solo peso. La verifica della covarianza usa geometria e maschere reali con conteggi e rumore simulati. Restano **zero controlli S1 qualificati**.

In tutte le 177 intestazioni delle maschere il flag PHOTFLAG vale zero. La classificazione della notte non quantifica la trasparenza locale. Nelle prime 66 pose i campi fotometrici confrontati concordano fra immagine, pesi e maschera. Solo 42 riportano insieme SKYNOISE, SEEINGP e PHOTDPTH.

Sul CCD 9 le tre pose da 300 secondi in banda r riportano MAGZPT di 22,409, 23,311 e 25,272. Prima di leggere i ritagli delle sette stelle occorre confermare con l’Owner la separazione fra calibrazione e sviluppo. La prova del lettore su dati sintetici non risolve questo vincolo.

### BKL-051 · Sviluppo separato sul CCD 33

Abbiamo misurato sette stelle in tre pose N964 da 900 secondi. Attorno alla seconda stella abbiamo esaminato un eccesso individuato nella prima posa, centrato a (+10, −1) pixel rispetto alla posizione Gaia. Sul reticolo originale delle immagini calibrate, senza interpolazione, il flusso nel disco di raggio 3 pixel dopo sottrazione del cielo vale rispettivamente il **4,98%, 0,66% e 0,53%** del flusso centrale di raggio 4 pixel.

Per ciascuno dei raggi 2, 3 e 4 pixel, la prima misura in quella posizione ha la media normalizzata per pixel più alta fra le 84 combinazioni di stella, posa e orientamento. Il disco è stato scelto dopo aver visto i dati e include luce stellare. Il confronto non identifica la causa e non introduce esclusioni o soglie.

### BKL-046 · Custodia MARS

Il confronto statico con i 15 file verificati del pacchetto installato non ha trovato nessuno dei sette file attesi per la custodia scientifica R16 con i nomi previsti. Occorre verificare il collegamento al contesto di distribuzione attestato prima della qualifica operativa. Nessuna modifica al registro o richiesta di ammissione R4 per questa verifica.

## 27 dicembre · Copertura JPL, maschere DECam e replica MARS/F06

### BKL-051 · Campione candidato 59c

Le 177 risposte della [Small-Body Identification API di JPL](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) coprono i centri dei pixel nelle finestre di 129 × 129 pixel. Il margine minimo rispetto al bordo interrogato è di 407,7 secondi d’arco. Le 516 segnalazioni, distribuite su 84 esposizioni, corrispondono a 173 denominazioni distinte. Sono posizioni previste, senza conferma fotometrica.

Per 171 denominazioni abbiamo trovato tutte e tre le posizioni nella terna. Per le altre due abbiamo ripetuto le sei interrogazioni alle stesse epoche ampliando la semilarghezza da 0,12° a 0,16°. La tabella riporta la distanza dal bordo originario in secondi d’arco, positiva all’interno e negativa all’esterno.

| Oggetto | Prima posa | Seconda posa | Terza posa |
| --- | ---: | ---: | ---: |
| 2018 LP38 | +2,04 | −2,92 | −4,53 |
| 2015 DW122 | +3,00 | +0,50 | −2,00 |

Il campo ampliato contiene tutte e sei le posizioni. Il controllo a posteriori conserva il campione originale. Restano da valutare incertezza orbitale e completezza del catalogo.

Nelle prime 60 finestre, 960 pixel segnalati dalla maschera di qualità hanno peso positivo. Altri 261 falliscono entrambi i controlli. Usare soltanto i pesi avrebbe quindi lasciato passare 960 dei 1.221 pixel esclusi (78,6%). Per le 40 differenze adiacenti delle 20 terne il rapporto delle varianze con rumore condiviso rispetto a quello indipendente varia da 0,6242 a 1,1189. Lo scarto massimo fra le due implementazioni della covarianza è 6,54 × 10⁻¹³. Geometria e maschere sono reali, conteggi e rumore sono sintetici. Nessun controllo S1 accettato.

### BKL-046 · Custodia iniziale nella replica R2

Il caricamento MARS mantiene protetti dieci file e respinge cinque alterazioni. Otto percorsi dalla riga di comando e un ingresso diretto F06 raggiungono il punto di acquisizione simulata. Nove configurazioni errate sono respinte. Nei 13 casi su NTFS temporaneo abbiamo verificato anche l’interruzione successiva alla scrittura della ricevuta MARS. In quel caso rimangono sia la ricevuta sia la prenotazione attiva e il secondo tentativo viene respinto.

ARB e RQ hanno approvato la replica offline. Restano da integrare il servizio attestato e il flusso completo di produzione. Nessuna nuova ammissione R4.

## 27 dicembre · Covarianza DECam e firme MARS in replica

**BKL-051.** Verificati 37 gruppi di immagine, pesi e maschera su 177. Le 12 terne complete coprono 36 esposizioni. Abbiamo usato la geometria e le maschere reali con conteggi e rumore sintetici. Le [aperture](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1173) e la [registrazione](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1175) propagano il rumore fino alla misura finale. La somma diretta per pixel del sensore ha confermato le matrici di covarianza con scarto assoluto massimo di 6,54 × 10⁻¹³.

Per le 24 differenze fra pose adiacenti, condividere una delle due componenti di rumore unitario allo stesso indice del sensore porta la varianza fra 0,7038 e 1,0823 volte quella con componenti indipendenti. La correlazione può quindi aumentare o ridurre la varianza della differenza. Restano da misurare le ampiezze fisiche. Nessuna terna accettata come controllo S1.

**BKL-046.** In replica, con servizio simulato e chiavi effimere, la catena di rilascio MARS ha accettato il caso valido e respinto gli altri nove. Quattro rifiuti provengono dai verificatori Node per firma, alias, ruolo e generazione. Le sei prove iniziali di custodia sono separate. Restano da integrare le chiavi operative e verificare la coesistenza con F06. Nessuna ammissione R4 richiesta per queste prove.

## 27 dicembre · Apertura comune e custodia MARS in replica

**BKL-051.** Al controllo dei primi 24 gruppi di immagine, pesi e maschera su 177 (13,6%), abbiamo verificato impronte, campi di registrazione e supporto geometrico. Abbiamo usato conteggi sintetici unitari, senza leggere i valori scientifici delle sorgenti. Le otto terne appartengono al campione candidato 59c. Nessuna delle 59 terne è accettata come controllo S1.

Nella finestra 49 × 49, le prime 21 esposizioni mantengono tutti i campioni. Nell’ottava terna una posa del CCD 11 perde 50 campioni dopo la registrazione. Con due filtri circolari di raggio cinque pixel l’apertura centrale resta integra e la corona comune conserva 147 campioni su 192. Il metodo offline della [PR #1171](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1171) compensa un fondo planare anche con questa corona asimmetrica. I 100 confronti con convoluzione diretta confermano la propagazione delle maschere.

**Quanto pesa la correlazione.** Abbiamo simulato rumore gaussiano indipendente a varianza unitaria prima di due convoluzioni con lo stesso profilo gaussiano troncato. Per ciascuna larghezza abbiamo generato 16.384 realizzazioni. Il calcolo completo applica i pesi dell’apertura ai pixel di ingresso attraverso i due filtri. Il confronto diagonale conserva solo le varianze dei singoli pixel di uscita.

| Sigma del profilo in pixel | Aumento della varianza rispetto alla corona integra | Deviazione standard completa divisa per quella diagonale, corona ridotta |
| ---: | ---: | ---: |
| 0,8 | 12,6% | 3,26 |
| 1,3 | 10,2% | 4,54 |
| 2,0 | 9,1% | 5,32 |

Lo scarto relativo massimo fra varianze simulate e calcolate è inferiore al 2%. Questi fattori valgono per la simulazione. Per le misure reali restano da propagare ricampionamento, incertezze delle PSF, scala fotometrica e calibrazioni condivise.

**BKL-046.** ARB e RQ hanno approvato due collaudi offline separati. Nel primo il caricamento trattiene dieci file e restituisce tre funzioni di controllo. Cinque casi anomali sono respinti. Nel secondo sono state verificate entrambe le copie su volumi NTFS distinti, inclusi i blocchi di scrittura e rinomina. Sei casi anomali sono respinti, fra cui la perdita di autorità. Il servizio di attestazione era simulato e la firma usava una chiave effimera. Restano necessari l’integrazione con le chiavi operative e il collaudo congiunto con F06 prima della revisione di produzione. Nessuna ammissione R4 richiesta da queste prove.

## 27 dicembre · Copertura dei master e rischio di fondo residuo

**BKL-051.** La [PR #1169](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1169) introduce il posizionamento offline dei master con una traslazione intera esplicita. Il calcolo della differenza scarta i pixel privi di copertura e i campioni che ne dipendono. Nei metadati del campione 59c ci sono 51 bias e 51 flat da 2040 × 4088 pixel, altri otto bias e otto flat da 2048 × 4096.

Abbiamo verificato il ritaglio sui 59 sensori di due flat reali, uno per formato. Sulle mappe dei pesi della stessa terna N673, l’origine del flat piccolo cade a (+3, +3) e quella del grande a (−1, −1) rispetto alla griglia dei pesi. Il secondo flat è di un’altra banda e serve solo al confronto geometrico. La dimensione da sola non determina la traslazione. Prima dell’uso occorre verificare per ogni piano identità, orientamento e posizione.

Su quattro terne, per ciascuna delle due metà del sensore abbiamo confrontato i pesi alle stesse coordinate valide nelle tre esposizioni, campionando ogni quattro pixel. La mediana sui tre confronti a coppie dello scarto assoluto mediano del logaritmo naturale del rapporto dei pesi varia da 0,0080 a 0,0188. Il rapporto varia nello spazio anche eliminando una scala globale. Questo controllo non separa il rumore indipendente dagli errori dei master. Restano aperti il modello di incertezza e la qualificazione del riferimento nullo. Nessun controllo S1 accettato.

**BKL-046.** Sul CCD 33 di sviluppo abbiamo iniettato 24 profili ellittici decentrati nelle mediane dei riquadri di ciascuna metà di tre esposizioni. Per distinguere la conservazione del segnale dal mancato abbattimento del fondo abbiamo iniettato separatamente un gradiente lineare e un fondo quadratico. La tabella riporta la mediana della proiezione residua sul segnale iniettato, dopo sottrazione della media.

| Modello quadratico | Segnale diffuso conservato | Gradiente residuo | Fondo quadratico residuo |
| --- | ---: | ---: | ---: |
| Senza protezione | 41,2% | ≈0% | ≈0% |
| Tre profili centrati | 78,8% | 0,4% | 0,1% |
| Cinque componenti | 96,8% | 38,2% | 0,1% |
| Sette componenti | 99,6% | 38,3% | 52,0% |

Le due componenti aggiuntive del modello a cinque termini descrivono gli spostamenti della gaussiana lungo i due assi. Le ultime due descrivono deformazioni ellittiche. La risposta elevata del modello a sette componenti si accompagna a un forte residuo di fondo. Nessun metodo selezionato automaticamente. Si tratta di 144 iniezioni per modello sugli stessi dati di sviluppo, senza convalida su esposizioni indipendenti né esecuzione nativa.

## 27 dicembre · Geometria DECam e conservazione del segnale diffuso

**BKL-051.** Per le 177 esposizioni candidate del campione 59c, le intestazioni primarie dei dati grezzi e i metadati dei prodotti del [NOIRLab](https://astroarchive.noirlab.edu/) concordano sul tempo centrale nominale. Lo scarto fra OPENSHUT e DATE-OBS va da −479,318 a +565,286 ms. La concordanza interna non certifica l’ora fisica dell’esposizione.

Su sette esposizioni con immagine, pesi e maschera di qualità abbiamo verificato direttamente le schede FITS dell’intestazione primaria e dell’estensione selezionata. I campi richiesti compaiono una volta sola. Le righe non standard contenenti noinherit sono distinte dai campi verificati.

Per una sola terna N673 abbiamo confrontato il flat di riferimento (2040 × 4088) con le mappe dei pesi (2046 × 4094), escludendo i pixel segnalati dalla maschera. In tutte le 354 regioni esaminate il miglior allineamento intero colloca il flat a (+3, +3) pixel nella mappa. Sono due regioni per ciascuno dei 59 sensori sulle stesse tre esposizioni. Il risultato non si estende agli altri formati né misura l’accuratezza astrometrica. Nessun controllo S1 accettato.

**BKL-046.** Sul CCD 33 di sviluppo, una superficie quadratica può assorbire parte del segnale diffuso. Nel test di iniezione sulle mediane dei riquadri rimane solo il 25,9–27,4% della proiezione della gaussiana centrata. Un adattamento congiunto preserva per costruzione i tre profili centrati inclusi nel modello, ma la distorsione relativa arriva al 38,8% per profili decentrati. L’errore è inferiore a quello del fondo costante in 25 delle 48 regioni di verifica. Prima di scegliere un metodo automatico occorre verificarne la risposta fuori centro su dati indipendenti. Queste prove sono offline.

## 27 dicembre · Calibrazioni condivise e bande DECam

**BKL-051 e BKL-046.** La [PR #1166](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1166) introduce il calcolo offline della covarianza al primo ordine nella differenza tra esposizioni. Quando bias e flat sono comuni, gli errori dello stesso pixel possono compensarsi. Nel caso simulato con segnale e posizione identici, la varianza misurata è 430,93 contro 430,25 previste. Trattando i master come indipendenti si otterrebbe 1656,94.

Nei sei scenari con 16.384 simulazioni ciascuno, lo scarto massimo della varianza empirica dalla previsione è 1,23%. ARB e RQ hanno approvato il modello offline. Prima di usarlo sulle immagini reali occorre verificare identità dei master, corrispondenza dei pixel, scala fotometrica, griglia comune e indipendenza delle componenti di rumore assunte nel modello.

**BKL-051, campione 59c.** Al primo riscontro su dieci immagini (3.196.831.680 byte) sono state verificate le impronte, le intestazioni e la geometria WCS in nove punti per immagine. L’errore massimo di andata e ritorno è inferiore a 0,000001 pixel. Questo controllo interno non misura l’accuratezza astrometrica assoluta. Gli orari di acquisizione restano da qualificare.

| Terne | Curve disponibili per confronto nominale |
| ---: | --- |
| 44 | Solo filtro e risposta complessiva DR1 dal [catalogo SVO](https://svo2.cab.inta-csic.es/theory/fps/fps.php?Facility=CTIO&Instrument=DECam) |
| 6 | Solo filtro VR nello stesso catalogo |
| 7 | N501 e N673 da [speclite](https://github.com/desihub/speclite/tree/8159ea61f1c8539136660b4c2e87fbbf94a70097/speclite/data/filters), N540 e N964 da [Merian](https://github.com/MerianSurvey/caterpillar/tree/5969afa2172f5978e3cbca32dc5930469498395a/data/filters) |
| 2 | N662 ancora senza curva numerica verificata |

Per N964 abbiamo confrontato due tabelle assumendo un fattore dieci tra le scale di lunghezza d’onda. Su 54 profili gaussiani sintetici, normalizzando i conteggi fotonici rispetto a uno spettro costante per unità di lunghezza d’onda, lo scarto massimo è 6,35% sulla griglia originale e 6,33% con suddivisione lineare in 16 intervalli. Le curve restano separate. La copertura nominale non certifica la risposta delle singole esposizioni.

Nessun controllo S1 accettato. Il campione resta aperto alla verifica delle incertezze e del riferimento nullo. Le posizioni alternative dei tre CCD restano escluse dalla selezione corrente.

## 27 dicembre · Campione DECam 59c e contaminazione stellare

**BKL-051 ha 59 terne candidate e zero controlli S1 qualificati.** Partendo dalle 45 terne preliminari, abbiamo esteso la ricerca e sostituito i campi con bias comune o sovrapposizioni note con lo sviluppo. Le 177 esposizioni hanno identificativi distinti. Le terne usano 59 CCD e programmi diversi, con 59 riferimenti bias e 59 riferimenti flat distinti. La separazione minima tra centri è 5,16°. Questi controlli sui metadati non dimostrano l’indipendenza statistica.

**Maschere e fotometria per entrambe le milestone.** Nella selezione 59b, 58 terne condividevano il riferimento alla maschera dei difetti con dati di sviluppo. Per tre CCD la corona di fondo incontrava pixel segnalati in almeno una prova di centraggio. Abbiamo cambiato il CCD assegnato alle tre terne, mantenendo le esposizioni e le aperture. La geometria 59c ha superato 13.275 verifiche con sorgenti simulate sulle maschere reali (177 pose × 25 centrature × 3 aperture). Il controllo [JPL](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) sui soli tre campi cambiati non ha individuato attraversamenti della posizione di misura tra gli oggetti restituiti. La ricerca al centro temporale delle pose e il moto lineare approssimato non escludono altri oggetti.

**Una maschera pulita può contenere luce stellare.** Nei 59 campi abbiamo confrontato 1.819 sorgenti [Gaia DR3](https://gea.esac.esa.int/archive/) con le posizioni di misura, propagando il moto proprio quando disponibile. Per le 17 sorgenti entro 12 pixel abbiamo simulato separatamente sei profili di Moffat per posa. La tabella riporta la frazione massima del flusso di una singola sorgente simulata misurata con raggio di tre pixel e fondo tra sei e dieci pixel.

| CCD | Massimo simulato | Distanza minima Gaia nella posizione alternativa | Distanza minima 2MASS nella posizione alternativa |
| --- | ---: | ---: | ---: |
| 49 | 44,7% | 16,22 px | 26,39 px |
| 55 | 49,8% | 15,31 px | 35,02 px |
| 60 | 34,6% | 12,96 px | 27,32 px |

Le percentuali non misurano la contaminazione reale nelle bande DECam. Per ciascun CCD una delle otto alternative ha superato i controlli sulle maschere e sulla distanza Gaia. Il confronto con [2MASS tramite IRSA](https://irsa.ipac.caltech.edu/) usa le coordinate di catalogo senza correzione del moto. Le alternative restano separate da 59c.

**Prima del congelamento** occorre valutare il possibile bias di selezione introdotto dai cambi di campo, documentare il riferimento nullo e l’indipendenza rispetto a sviluppo e dati sintetici, verificare le impronte delle immagini scientifiche, gli orari, le calibrazioni e le incertezze. Restano necessarie le revisioni previste dal [piano S1](BKL-051-S1-CONFIRMATORY-CAMPAIGN-2026-10-15.md).

## 27 dicembre · Calibrazioni e rumore DECam

**BKL-051.** Delle 60 terne candidate dell’[archivio NOIRLab](https://astroarchive.noirlab.edu/), 45 superano insieme i controlli preliminari sugli orari e sui riferimenti di calibrazione. Per S1 servono 59 controlli indipendenti. Mancano almeno 14 terne idonee e resta da dimostrare l’indipendenza anche per le 45. Nessuna terna è stata ammessa.

- Le 180 esposizioni hanno identificativi distinti. Le terne coprono 60 CCD, notti e proposte distinti. Il minimo intervallo tra le finestre temporali ricostruite è 18,17 s. In nove terne lo scarto tra orari di apertura supera un secondo e in due manca MJD-END. Una presenta entrambe le anomalie. La coerenza interna degli orari non certifica UTC.
- Per 55 terne abbiamo trovato bias e flat per nome. Tre flat riportano il tipo zero. La somiglianza spaziale con altri flat non basta a riclassificarli. Due terne condividono un bias. Occorre verificarne l’effetto prima della selezione.
- Sul CCD 62, assumendo un ritaglio centrato con margine di tre pixel, la maschera segnala tutti i 1.318 pixel non positivi del flat. Nelle tre pose 657, 663 e 656 di questi hanno comunque peso positivo. L’allineamento resta da confermare. Si devono controllare insieme maschera e peso.

**BKL-046 e BKL-051.** Sulle pose di sviluppo 848468–848470 del CCD 33 in banda N964 abbiamo confrontato due somme di 2×2 pixel distanti otto pixel. Dopo il ricampionamento, pixel vicini condividono parte del rumore. La tabella mostra la dispersione robusta (1,4826 × MAD) dei contrasti normalizzati, dal minimo al massimo delle tre pose.

| Direzione | Contrasti validi | Ingresso | Con covarianza | Solo diagonale |
| --- | ---: | ---: | ---: | ---: |
| Orizzontale | 19.704 | 1,002–1,060 | 1,030–1,064 | 1,486–1,533 |
| Verticale | 17.207 | 1,032–1,054 | 1,066–1,079 | 1,538–1,556 |

Con la covarianza propagata, 806 contrasti su 36.911 superano 3 in valore assoluto, contro 2.316 usando solo la diagonale. Le regioni e gli spostamenti cambiano tra le due prove. Il modello assume ingressi indipendenti con varianza inversa al peso. Le sorgenti reali restano nel campo, quindi i superamenti non misurano il tasso di falsi allarmi. Restano da quantificare gli errori condivisi delle calibrazioni.

## 27 dicembre · Cinque pose DECam e segnali sovrapposti

**Sei traiettorie da riesaminare.** Le sei traiettorie che superano entrambi i controlli successivi si sovrappongono a cinque asteroidi noti. Nessuna rispetta la distanza massima di 2″ da quell’oggetto in tutte le pose. Restano possibili duplicati. Nessuna scoperta confermata e nessuna esclusione automatica.

**Selezione BKL-051.** Dei 655 gruppi senza associazione, 151 toccano pixel con codice 3 o 4 in almeno una posa per ogni traiettoria del gruppo. Tra gli altri 504, venti superano il confronto temporale sulla stessa traiettoria sia nei dati grezzi sia nei calibrati. Sono due elaborazioni delle stesse pose. Abbiamo conservato anche il gruppo segnalato dalla maschera che supera il confronto e i 17 riferimenti noti.

**Verifica senza correggere le traiettorie.** Sulle immagini [DECam](https://astroarchive.noirlab.edu/) 848051–848055 e 966214–966218 usiamo le prime tre pose di ciascuna sequenza come riferimento. Richiediamo un punteggio calibrato superiore a 3 e un aumento superiore a 1 rispetto alla media precedente alla stessa posizione celeste. Dei venti gruppi, sette superano il controllo sulla quarta posa e sei su entrambe le pose successive. Superano entrambi i controlli anche 13 dei 17 riferimenti e nessuna delle 152 posizioni spostate di 48 pixel. Per 21 posizioni spostate manca almeno una misura. Questi controlli non stimano il tasso di falsi positivi.

**Limite per BKL-046 e BKL-051.** Alle posizioni [JPL W84](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) dei cinque tempi centrali, le aperture condividono 2.981 dei 4.502 campioni validi dei candidati. Direzione e lunghezza della traccia nota derivano dalle prime tre posizioni. Dopo la rimozione del modello, per ciascuna larghezza gaussiana provata (1,4, 1,8 e 2,2 pixel) solo una misura su 30 supera il punteggio diagnostico 3. Aggiungendo una traccia simulata con picco pari al rumore locale, le misure sopra soglia diventano rispettivamente 23, 24 e 24. La sovrapposizione può nascondere una seconda sorgente. Conservare maschere, immagini originali e casi incerti per la verifica con dati indipendenti. Analisi esplorativa, senza validazione UTC indipendente, qualifica S1 o nuova prova nativa PixInsight.

## 27 dicembre · Quarto campo, precisione e duplicati DECam

**Quarto campo BKL-051.** Sulle pose 966214–966216 del 18 febbraio 2021 abbiamo applicato i due intervalli di velocità e la correzione delle traiettorie prima di consultare JPL. Il filtro iniziale lascia 397 segnalazioni e una coincidenza su sette oggetti nei margini. Dopo la correzione e il controllo temporale restano 213 segnalazioni e due oggetti compatibili, 19492 e 221261. Lo scarto massimo per 221261 peggiora da 0,804″ a 1,913″, entro il limite di 2″. Per la sola diagnosi della posa 966216 abbiamo accettato una differenza di 1 µs in DATE-OBS tra grezzo e calibrato dopo aver verificato MJD-OBS, OBSID, identificativo, strumento, filtro e durata. Nessuna modifica ai FITS o certificazione indipendente del tempo UTC.

**Precisione BKL-046 e BKL-051.** Il modello del profilo luminoso lungo la traccia modifica solo la stima della posizione dopo la selezione. Nei campi tre e quattro, usati per svilupparlo, migliora 14 delle 17 tracce già compatibili. Per verificarlo su un'altra zona abbiamo usato i CCD 12, 17, 18, 23, 24, 30 e 37 delle pose 848051–848053, fuori dal campo JPL precedente. La notte è la stessa del terzo campo. Sulle otto tracce comuni migliorano sei scarti massimi su tre pose. La loro mediana passa da 0,914″ a 0,543″. Le coincidenze salgono da otto a undici tracce, ma gli oggetti distinti restano sei su 19.

**Duplicati.** Ogni coppia di tracce nello stesso gruppo deve distare al massimo 2″ in ciascuna posa. Il raggruppamento geometrico precede il confronto con le identità di catalogo. Dopo il confronto, il riepilogo conserva tutte le tracce e raccoglie i gruppi con lo stesso identificativo JPL in una sola voce per campo. Le associazioni multiple restano separate per la revisione.

| Campione | Tracce | Gruppi | Gruppi con coincidenze | Oggetti distinti | Gruppi senza coincidenza |
| --- | ---: | ---: | ---: | ---: | ---: |
| Terzo campo | 314 | 283 | 12 | 9 | 271 |
| Quarto campo | 213 | 198 | 2 | 2 | 196 |
| Settore est del terzo campo | 217 | 196 | 8 | 6 | 188 |
| Totale | 744 | 677 | 22 | 17 | 655 |

Nessun gruppo associa due oggetti noti differenti. Per 86250 restano tre gruppi geometrici, per 610651, 366703 e 113316 due ciascuno. I 655 gruppi senza coincidenza richiedono classificazione. Questi risultati di sviluppo non qualificano S1, i profili dei telescopi o la produzione.

## 27 dicembre · Terzo campo DECam e correzione delle traiettorie

**Prova iniziale BKL-051.** Per le pose 848051–848053 del 13 aprile 2019 abbiamo fissato le due griglie di velocità prima del confronto con [JPL](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html). Sui sette CCD del terzo campo, 24 oggetti previsti ricadono nei margini geometrici. Dopo il filtro di forma restano 472 segnalazioni su 2.560 picchi. Nove tracce coincidono con otto oggetti distinti entro 2″ in ciascuna posa. I gruppi multipli per uno stesso oggetto impongono di contare separatamente tracce e oggetti.

**Diagnosi BKL-046 e BKL-051.** Per 15 oggetti, anche misurando il segnale alle posizioni previste, almeno una posa non supera la soglia del filtro. Il confronto usa grezzi N964 e la soluzione astrometrica delle immagini calibrate. La magnitudine visuale V riportata da JPL non misura il flusso nella banda N964. Per 112587 il primo punteggio sulla traccia stimata è 2,90, sotto la soglia di 3, mentre alla posizione prevista raggiunge 6,81.

**Riesame a posteriori.** Abbiamo corretto posizione e velocità usando il contrasto sui pixel delle tre pose, senza passare le coordinate JPL al calcolo. Le segnalazioni salgono a 666. Confrontando ogni tratto con lo stesso punto di cielo nelle altre pose ne restano 314. Quindici tracce coincidono con nove oggetti, compresi gli otto iniziali e 112587. Per quest'ultimo lo scarto massimo è 1,046″. Nessuna coincidenza nei controlli con ordine invertito o con le 24 traslazioni di 30″.

Il risultato da verificare su un altro campo è il passaggio da 472 a 314 segnalazioni con un oggetto aggiuntivo. Le segnalazioni residue non sono tutte falsi positivi accertati. Il rapporto 9/24 non stima la sensibilità in produzione. Nessuna qualifica S1 o prova nativa deriva dal riesame.

## 27 dicembre · Velocità e forma delle tracce sui grezzi DECam

**BKL-046.** Sui sette CCD del confronto precedente abbiamo separato i due amplificatori, sottratto l'overscan per riga e corretto il fondo con mediane per colonna e riga. La sezione utile inizia alla riga FITS 51 sui tre sensori sud e alla 1 sui quattro nord. Abbiamo verificato la registrazione rispetto alle immagini calibrate prima di usare la loro soluzione astrometrica. Il confronto sui grezzi è separato dai prodotti calibrati e conserva le maschere originali.

**BKL-051.** Tre pose N964 da 900 s per campo. Il filtro confronta il segnale con le bande laterali e con la direzione perpendicolare, richiedendo continuità in almeno sette dei nove segmenti delle tre pose. Per il confronto con [JPL](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) servono scarti entro 2″ a tutte le epoche. Le velocità sono espresse in pixel per 900 s.

| Campo e pose del 2019 | Velocità cercate | Picchi | Dopo il filtro | Oggetti distinti compatibili |
| --- | --- | ---: | ---: | --- |
| 15 aprile, 848468–848470 | 18–45, passo 3 | 2.933 | 329 | 91811 e 631559 |
| 11 aprile, 847657–847659 | 18–45, passo 3 | 1.652 | 161 | Nessuno |
| 11 aprile, riesame a posteriori | 6–16, passo 2 | 965 | 216 | 479109, 114580, 251381 e 322489 |

Il 15 aprile tre tracce corrispondono a due oggetti perché due gruppi coincidono con 631559. Sul campo dell'11 aprile otto dei nove oggetti nei margini si muovevano sotto il limite iniziale di 18 pixel. Abbiamo scelto la griglia corta dopo aver visto le effemeridi. Le quattro coincidenze hanno scarto massimo inferiore a 0,75″. Nessuna coincidenza nelle verifiche con ordine temporale inverso o con 24 traslazioni di 30″. Questi controlli non misurano il tasso di falsi positivi. I picchi residui restano da classificare.

Il prossimo confronto usa entrambe le griglie fissate prima della consultazione delle effemeridi su un terzo campo. Questi dati di sviluppo non qualificano S1, i profili strumentali o la produzione.

## 26 dicembre · Tracce lunghe DECam e confronto con JPL

**BKL-051.** Sulle esposizioni 848468–848470 del 15 aprile 2019 (N964, 900 s ciascuna, [NOIRLab](https://astroarchive.noirlab.edu/)) abbiamo confrontato le tracce con le previsioni [JPL](https://ssd-api.jpl.nasa.gov/doc/sb_ident.html) per W84 a metà esposizione. Sul CCD 33, dopo il controllo delle sorgenti statiche, restano 24 picchi. La traiettoria mediana del gruppo più numeroso dista 0,634, 0,914 e 1,230 secondi d'arco da 827287 nelle tre immagini. Conoscevamo già il bersaglio e abbiamo scelto la mediana dopo il confronto. Il risultato serve allo sviluppo.

Sugli altri sette CCD della stessa terna (25, 26, 27, 32, 34, 39 e 40) il filtro ha prodotto 131 picchi. Dei 15 oggetti previsti sullo stesso sensore alle tre epoche, 9 ricadono nei margini di ricerca. **Nessuno dei nove** coincide entro 2 secondi d'arco in tutte le immagini. Il caso più vicino, 631559, arriva a 2,60. Manteniamo il limite e le maschere.

**BKL-046.** Nelle immagini calibrate di 91811 resta meno dell'1% dell'energia del modello di traccia dopo la mascheratura. Per 631559 la prima esposizione conserva il 67% e il terzo peggiore della traccia il 19%. Nei grezzi abbiamo sottratto il livello di overscan per amplificatore e verificato lo scarto di registrazione di un pixel su entrambi gli assi in sei confronti. Per 631559 il punteggio mirato della terza immagine passa da −0,78 a 12,82 con la correzione robusta del fondo vicino al confine degli amplificatori. La sensibilità al fondo richiede un controllo su una notte distinta. I punteggi non sono significatività calibrate. Nessuna convalida S1 o prova PixInsight deriva da questo confronto.

## 26 dicembre · Ricerca sul CCD 33 e limiti del filtro di movimento

**Campione di sviluppo.** Tre esposizioni DECam da 900 s del [NOIRLab](https://astroarchive.noirlab.edu/), distinte dalle 61 terne candidate. Riletti nove FITS fra immagini, pesi e maschere. I 32 parametri geometrici confrontati coincidono fra prodotti per ciascuna esposizione. Su sette sorgenti comuni nel ritaglio centrale, gli scarti astrometrici mediani rispetto alla prima epoca sono 0,045 e 0,041 secondi d’arco.

**BKL-046 e BKL-051.** La fotometria ad apertura di quattro pixel sulle posizioni della prima epoca, normalizzata a turno sulle altre sei sorgenti, mostra un’escursione mediana del 2,31%. Su 316 posizioni di fondo con tre misure, tre eccessi persistenti hanno una controparte entro 1,5 secondi d’arco nel catalogo [Pan-STARRS DR2 Stack](https://catalogs.mast.stsci.edu/docs/panstarrs.html). Anche uno dei tre sporadici ha una controparte. La vicinanza da sola non basta a classificare il segnale. La sottrazione dopo convoluzione incrociata mantiene 259 posizioni. Il residuo alla posizione 123 dipende dal modello del fondo ed è escluso dalla sottrazione perché otto pixel centrali dipendono da pixel mascherati. Conservare le maschere durante l’allineamento e propagare i pesi dai pixel originali.

**BKL-051.** Ricerca senza coordinate preselezionate su 4.438.928 centri validi, circa il 53% del CCD. Otto direzioni a due pixel per posa, finestra 25 × 25, preselezione a 4 e ricalcolo a 5 unità di rumore nominale, soppressione dei picchi entro 12 pixel dal massimo più forte. Dei 280 picchi, 170 presentano in tutte le pose un massimo locale di almeno cinque unità di rumore e spostamento massimo dei centroidi inferiore a un pixel. Restano 110 segnalazioni, non identificate come asteroidi. Questi conteggi non misurano il tasso di falsi positivi.

### Recupero di segnali simulati nel campo reale

Su 1.953 posizioni iniettate, 1.097 hanno il centro valido e cinque di queste coincidono con picchi preesistenti entro tre pixel. Nelle 1.092 incluse, nessuna delle 286 sorgenti ferme è recuperata come mobile. Per le 806 mobili, 465 picchi cadono entro tre pixel dalla posizione finale e 457 restano dopo il filtro statico. Simulazione con profilo Moffat, larghezza da tre a cinque pixel, angoli casuali e rumore di Poisson aggiunto assumendo un guadagno di quattro elettroni per unità. Il guadagno effettivo delle immagini calibrate resta da verificare.

| Pixel per posa | Flusso 500 | Flusso 1.000 |
| --- | ---: | ---: |
| 1 | 6/147 | 73/125 |
| 2 | 36/126 | 131/137 |
| 3 | 64/121 | 147/150 |

**Decisione di sviluppo.** Non imporre tre picchi luminosi per convalidare il movimento. Solo 12 delle 110 segnalazioni reali e 7 dei 457 recuperi simulati superano tale soglia in ogni posa. Richiedere anche avanzamento proiettato maggiore di due pixel e scarto del centro intermedio dal punto medio entro un pixel conserverebbe appena 2 dei 457 recuperi. Verificare invece con un modello congiunto sulle tre immagini e con effemeridi indipendenti. Nessuna qualifica S1, prova nativa o autorizzazione di produzione deriva da questi risultati.

## 26 dicembre · DECam, effetto della maschera e del profilo sulla fotometria

**BKL-051.** Sulle 88 terne ACS iniziali, l’apertura nativa di un pixel con fondo tra due e tre pixel lascia solo 7 gruppi di calibrazione con maschera pulita. Abbiamo quindi esaminato anche [DECam nell’archivio NOIRLab](https://astroarchive.noirlab.edu/). Da 72 terne candidate, 64 hanno riferimenti di calibrazione stabili tra le epoche. Un abbinamento per sensore, senza usare i valori dei pixel, ne conserva 61 su CCD distinti, con 183 esposizioni diverse. Abbiamo confrontato la geometria di immagini, pesi e maschere e letto i valori delle sole maschere.

| Raggio di apertura in pixel | Corona di fondo | Terne con maschera pulita | Flusso recuperato mediano | Escursione mediana fra epoche |
| --- | --- | ---: | ---: | ---: |
| 1 | 2–3 | 59 | 20,025% | 4,447% |
| 2 | 4–6 | 58 | 67,967% | 3,336% |
| 3 | 6–10 | 56 | 92,781% | 0,913% |

Il segnale è una gaussiana sintetica costante di flusso unitario e larghezza a metà altezza di tre pixel, integrata sui pixel alle posizioni subpixel reali. La quarta colonna usa i fotogrammi validi per ciascuna apertura. La quinta usa le 56 terne comuni e misura massimo meno minimo in percentuale del flusso iniettato. Scegliere il raggio minimo per raggiungere 59 amplificherebbe la variabilità apparente.

**BKL-046 e BKL-051.** In un test distinto, 59 terne hanno il disco centrale di tre pixel pulito. Su fondo piano, con variazioni di larghezza fino al 10% e spostamenti fino a 0,2 e 0,1 pixel sui due assi, aggiungere al modello fisso le derivate di posizione e larghezza riduce l’escursione mediana dal 20,094% all’1,082%. Il costo è un aumento del 47% circa del fattore di propagazione del rumore per pixel indipendenti di pari varianza, da 4,80 a 7,05. Una seconda implementazione con derivate analitiche e fattorizzazione QR ha riprodotto 1.448 adattamenti con scarto assoluto sul flusso inferiore a 1,2 × 10⁻¹⁰.

**Nessun controllo S1 qualificato da questa analisi.** CCD distinti non garantiscono indipendenza delle calibrazioni. Restano da verificare tempi UTC, provenienza, immagini scientifiche, pesi e incertezze reali. Prima di fissare il metodo occorre misurare la sensibilità a profili non gaussiani su dati di sviluppo separati. Nessuna modifica ai criteri di ammissione.

## 26 dicembre · Verifica di 21 terne ACS fuori dall’intervallo iniziale

**BKL-051.** Fra 26 terne aggiuntive ACS/WFC F814W con inizio MJD inferiore a 55000 o almeno 61000, 24 mantengono il bersaglio ad almeno 10 secondi d’arco dal bordo dei tre poligoni di copertura ESA. Per tre terne MAST ha restituito HTTP 401. Nelle altre 21, tutte le 63 intestazioni RAW concordano con i prodotti FLC sui sette campi controllati (programma, stato, data, ora, inizio, fine e durata). Gli inizi ESA differiscono da EXPSTART di meno di 2 ms. Le fini ESA precedono EXPEND di 0,928–1,106 s. Sono compatibili con inizio ESA più EXPTIME entro 1 microsecondo con giorni di 86.400 secondi. Il confronto non certifica l’ora UTC.

**BKL-046.** Le 20 intestazioni dei riferimenti bias e dark corretti per CTE elencano 788 esposizioni grezze distinte. Nessun identificativo coincide con quelli dei precedenti 88 campi. Le nuove terne formano 10 gruppi per provenienza di bias e dark, portando il totale a 97 gruppi su 109 terne. Le 21 terne condividono però flat, tabella CTE e tabella fotometrica. L’indipendenza scientifica resta da dimostrare.

| Controllo sulle tre esposizioni | Terne | Gruppi bias e dark |
|---|---:|---:|
| Griglia 129 × 129 a 0,05 secondi d’arco per pixel sullo stesso sensore, margine di 3 pixel | 15 | 9 |
| Griglia valida e pixel più vicino al bersaglio con DQ zero | 11 | 7 |
| Griglia valida e quattro pixel circostanti con DQ zero | 8 | 5 |

Le maschere riguardano il centro del bersaglio, senza riposizionamento. Non attestano la validità dell’intera griglia né del campionamento integrato. Nessuna lettura dei valori scientifici, nessun congelamento S1. Impronte in `acsBoundary20261226`.

## 26 dicembre · Copertura dei pixel integrati in ACS F814W

**BKL-051.** Nelle 88 triplette di sviluppo geometrico, il numero di gruppi con centro utilizzabile dipende dal campionamento. I 59 controlli S1 devono essere indipendenti. Gli 87 gruppi qui distinguono solo i legami ricostruiti da bias e dark. Nessun controllo è qualificato.

| Metodo sul centro prefissato | Gruppi con DQ nullo nelle tre esposizioni |
|---|---:|
| Pixel più vicino | 69 |
| Quattro vicini, anche con peso nullo | 51 |
| Interpolazione bilineare, soli pesi positivi | 60 |
| Conteggi integrati su 16 punti per pixel | 29 |

Nella prima posa il centro è per costruzione un pixel intero. Abbiamo ricostruito la posizione dal piano e verificato la proiezione diretta prima di escludere i contributi di peso zero. Nessun arrotondamento per le due pose successive. I nove centri recuperati riguardano il solo campione puntuale. Richiedendo anche i quattro nodi adiacenti puliti rimangono 19 gruppi. Nei reticoli 129 × 129, nemmeno cercando ovunque un disco pulito di raggio 12 nodi se ne trova uno, sia con il vicino più prossimo sia con la regola dei quattro vicini. I centri del piano restano invariati.

**BKL-046.** Abbiamo eseguito `counts_warp.warp_counts` su valori unitari sintetici e maschere reali. Su 38.808 nodi dei dischi prefissati passano 20.993 campioni puntuali e 12.275 pixel integrati. Per questi ultimi il calcolo locale con matrice fissa e centri riproiettati concorda in tutte le maschere comuni con la riproiezione WCS dei singoli sottocampioni. La massima differenza per coordinata è inferiore a 0,000457 pixel.

**Decisione.** Per questa configurazione integrata mancano almeno 30 gruppi già al solo controllo del centro. Le 16 posizioni sono punti di quadratura. L'accordo delle maschere non dimostra accuratezza fotometrica, incertezza completa o assenza di transienti. Nessuna lettura dei valori scientifici. Evidenze in `acsIntegral20261226`.

## 26 dicembre · Ordine di luminosità su quattro esposizioni

**BKL-051.** Il modulo offline `epoch_orders` confronta sei cataloghi nello stesso sistema celeste. Ogni picco vincola la luminosità relativa di due pose. Colleghiamo le posizioni entro il raggio scelto, compresi i vicini nello stesso catalogo. Un gruppo è ambiguo se include due picchi della stessa sottrazione o se il diametro supera il raggio. Per gli altri gruppi enumeriamo gli ordini stretti compatibili. Richiediamo almeno due dei tre abbinamenti AB/CD, AC/BD, AD/BC e almeno un ordine possibile.

A 2″ dopo il filtro sui pixel, M31 presenta 18 gruppi con almeno un abbinamento. Di questi, 17 restano ambigui. Il gruppo restante coincide con il riferimento entro 0,384″. Su M101 il solo gruppo con un abbinamento coincide entro 0,293″. In entrambi i campi gli stessi picchi formano il gruppo ripetuto a 0,5″, 1″, 1,5″, 2″, 2,5″ e 3″. A 0,25″ nessun gruppo filtrato supera il criterio.

| Campo | Ordini ammessi a 2″ dal più debole al più luminoso | Ordine numerico dei conteggi con riferimento A |
|---|---|---|
| M31 | ADCB oppure DACB | ADCB |
| M101 | ABCD, ABDC, BACD oppure BADC | BACD |

**BKL-046.** La fotometria differenziale con aperture di 5, 8 e 12 pixel fornisce lo stesso ordine numerico a ogni apertura per ciascun campo. I segni da soli non risolvono A rispetto a D su M31 né A rispetto a B o C rispetto a D su M101. Senza il filtro sui pixel a 1″ si contano 11 gruppi ripetuti su M31. Il criterio dipende dal raggio e dalla confusione fra sorgenti vicine.

**Limiti.** Confrontati 28 casi tra campi, raggi e filtri per numero di gruppi con abbinamento e composizione dei gruppi ripetuti. Le pose sono condivise, le sorgenti note e i dati di sviluppo. Nessuna stima di significatività delle differenze, classificazione automatica o qualifica S1. Archivio in `epochOrders20261226`.

## 26 dicembre · M31, M101 · Variazioni di luminosità in banda rp

**BKL-051.** Abbiamo cercato massimi e minimi nelle sei sottrazioni cronologiche di ciascun campo LCO in banda rp. Le coordinate note entrano nel confronto finale entro 3″. In M31 ritroviamo il riferimento in cinque coppie su sei, con due aumenti e tre cali. Confrontando il 3 e l'8 dicembre 2023 il massimo locale vale 7,29, sotto la soglia 8. Su M101 restano i quattro picchi positivi vicino a SN 2023ixf tra le due immagini iniziali e le due successive, a 0,202–0,293″ dal riferimento.

| Campo | Picchi prima e dopo | Associazioni prima | Associazioni dopo | Associazioni dopo vicine al riferimento |
|---|---:|---|---|---|
| M31 | 529 → 347 | 40, 25, 40 | 3, 1, 3 | 1, 1, 0 |
| M101 | 244 → 128 | 1, 10, 3 | 0, 1, 1 | 0, 1, 1 |

A–D indicano le quattro immagini in ordine temporale. Le colonne riportano AB/CD, AC/BD e AD/BC. Per ogni confronto cerchiamo vicini reciproci entro 2″ senza vincolo di segno. Le due sottrazioni di ciascun confronto non condividono immagini. I tre confronti riusano le stesse esposizioni.

**BKL-046.** Nel ritaglio centrale 1101 × 1101 usiamo estremi su 13 × 13 con modulo oltre 8 nella differenza normalizzata con mediana e MAD scalata. Per ciascuna immagine stimiamo quanto scende il punteggio se attenuiamo verso la mediana dell'anello 18–24 pixel i contributi favorevoli della coppia adiacente più influente, diagonali incluse. Ogni anello usa la maschera della propria posa. La correzione della maschera di riferimento ha modificato 18 record su 773 senza cambiare le selezioni. Manteniamo il picco se il residuo peggiore fra le due immagini è almeno 3, a rumore fissato. Su 234 massimi positivi delle otto sottrazioni AC, AD, BC, BD dei due campi abbiamo anche rifatto interpolazione e convoluzione sulla seconda immagine modificata in memoria, con scarto assoluto sotto 10⁻⁷ nelle unità dell'immagine.

**Limite osservato.** Su M101 il picco CD a 1,173″ passa da 63,89 a −16,41 e viene scartato. Il controllo può penalizzare variazioni su sorgenti luminose. Le associazioni eliminate non sono falsi positivi accertati. Nessuna calibrazione della significatività, validazione indipendente o qualifica S1. Le immagini W di M31 con WCSERR 4 restano escluse da questa prova. Identificativi e impronte in `lcoSigned20261226`.

## 26 dicembre · Ricerca locale in 47 Tuc su 81 posizioni

**BKL-051.** Su quattro immagini F814W da 10 s e due chip confrontiamo quattro filtri. Il massimo ammesso deve cadere entro un pixel dal punto di iniezione, per gli impulsi doppi dal pixel sinistro. La tabella usa la seconda griglia, traslata di 32 pixel su entrambi gli assi, con 3.647 finestre per riga. La prima ne aveva 3.610. Escludiamo le finestre con una rilevazione iniziale a soglia 5. Gli scarti casuali interi sono compresi tra −3 e +3 per asse.

| Aggiunta in elettroni/s | Completo | Esclusione singola | Due maggiori, varianza intera | Coppie adiacenti |
|---|---:|---:|---:|---:|
| Impulso singolo 10 | 3513 | 19 | 0 | 9 |
| Impulso singolo 100 | 3513 | 19 | 0 | 9 |
| Coppia orizzontale 10 | 3557 | 2950 | 4 | 16 |
| Coppia orizzontale 100 | 3630 | 3377 | 0 | 17 |
| Profilo 10 | 1097 | 1046 | 17 | 753 |
| Profilo 100 | 3639 | 3639 | 3629 | 3639 |

**BKL-046.** Dopo aggiunta Poisson usiamo ERR al quadrato più l'eccesso positivo sul fondo in elettroni come approssimazione della varianza. Il quarto filtro richiede il controllo singolo e un punteggio residuo almeno 3 per ogni coppia adiacente, diagonali incluse, ricalcolando la varianza sui pixel rimasti. Cambiano insieme denominatore e insieme delle esclusioni rispetto al terzo filtro.

**Limiti.** Il quarto filtro recupera più profili deboli del terzo ma ammette anche artefatti. Per le coppie luminose lascia 76 finestre con un massimo, di cui 17 entro un pixel. Il seme PCG64 cambia da 20261227 a 20261228. Le due griglie condividono immagini e profili. Prova esplorativa su immagini singole, senza stima dei falsi positivi sul cielo o qualifica S1. Conteggi completi e impronta in `acsAdjacent20261226`.

## 26 dicembre · Impulsi decentrati con rumore fotonico

**BKL-051.** In 47 Tuc abbiamo ripreso 3.963 posizioni inizialmente sotto soglia, di cui 3.806 con centro utilizzabile. Per ciascuna abbiamo simulato otto volte due livelli di flusso e sei forme. La tabella riguarda le posizioni con centro valido. Per gli impulsi contiamo solo le prove con pixel di iniezione utilizzabile. Gli impulsi laterali occupano uno dei quattro vicini ortogonali.

| Aggiunta in elettroni/s | Prove | Completo ≥ 5 | Anche senza centro ≥ 3 | Anche dopo ogni esclusione singola ≥ 3 |
|---|---:|---:|---:|---:|
| Impulso centrale, 10 | 30.448 | 30.446 | 472 | 472 |
| Impulso centrale, 100 | 30.448 | 30.448 | 472 | 472 |
| Impulso laterale, 10 | 118.360 | 65.045 | 65.045 | 856 |
| Impulso laterale, 100 | 118.360 | 118.360 | 118.360 | 856 |
| Profilo stellare, 10 | 30.448 | 11.300 | 10.247 | 10.247 |
| Profilo stellare, 100 | 30.448 | 30.448 | 30.448 | 30.448 |

**BKL-046.** Le aggiunte seguono una distribuzione di Poisson in elettroni prima della correzione di area. La varianza attesa del segnale aggiunto entra nel modello di rumore. Il modulo offline `acs_profile.pixel_support` ricalcola il punteggio escludendo a turno ciascun pixel valido. Le decisioni sul profilo completo e sul minimo concordano con il calcolo vettoriale su 380.448 prove.

**Limiti.** Il rumore aggiunto è simulato e la varianza usa il flusso atteso noto. Le ripetizioni condividono il fondo. Due pixel contaminati insieme possono superare il controllo. Nessuna stima di significatività o sensibilità della ricerca temporale. Nessuna modifica alle regole S1. Impronte in `hstPoisson20261226`.

## 26 dicembre · Impulsi su un pixel e profili stellari in 47 Tuc

**BKL-051.** Su quattro pose ACS F814W da 10 secondi abbiamo provato 4.096 posizioni fisse. Dieci non hanno copertura sufficiente. Fra le 3.922 con centro utilizzabile, 116 superavano già entrambe le regole. La tabella mostra le nuove segnalazioni sulle altre 3.806 posizioni.

| Aggiunta in elettroni/s | Profilo completo ≥ 5 | Anche profilo senza centro ≥ 3 |
|---|---:|---:|
| Impulso centrale, 10 | 3.806 | 59 |
| Impulso centrale, 100 | 3.806 | 59 |
| Profilo stellare, 10 | 3.271 | 2.848 |
| Profilo stellare, 100 | 3.806 | 3.806 |

**BKL-046.** Il modello e il profilo aggiunto provengono da due sottoinsiemi distinti di picchi nella stessa posa e sullo stesso sensore. Il punteggio divide la somma pesata per il rumore propagato da ERR, con pixel indipendenti e fondo e modello trattati come noti. Nelle 164 posizioni con centro escluso i punteggi coincidono per costruzione. Il secondo controllo non aggiunge informazione in questi casi.

**Limiti.** Il controllo supplementare elimina 423 nuove segnalazioni con profilo debole. Il campo è affollato e le aggiunte non simulano rumore fotonico. Questi conteggi a posizione nota non misurano il tasso di falsi positivi o la sensibilità della ricerca temporale. Il modulo offline `acs_profile.profile_scores` riproduce le decisioni della prova numerica. Nessuna modifica alle maschere S1 o alla produzione. Impronte in `hstSpike20261226`.

## 26 dicembre · Copertura di 88 finestre ACS

**BKL-046.** Nella visita `jbyj09` i contesti CRDS 1377 e 1379 selezionano entrambi `hst_acs_0580.imap`. Nelle tre intestazioni FLC coincidono i valori di tutti i 23 campi indicati dalla mappa ACS. Questa verifica riguarda i riferimenti dichiarati. Non certifica la calibrazione dei pixel.

**BKL-051.** Conservate le 67 finestre, abbiamo cercato terne F814W in nuovi campi. Nel periodo iniziale 17 terne nominali si riducono a 14 interne al campo, 5 con griglia completa e 4 dopo il controllo delle interruzioni. Altre 34 terne nei periodi adiacenti (MJD da 55000 a prima di 56000 e oltre 60000 fino a prima di 61000) danno 33 interne e 26 con griglia completa. Il controllo temporale combinato e la geometria lasciano 30 terne. Sei riutilizzano riferimenti e tre non superano la geometria delle finestre alternative. Le 21 aggiunte portano il totale a 88.

| Controllo esplorativo | Prime 67 | Totale 88 |
|---|---:|---:|
| Gruppi per origine dichiarata di bias e dark | 66 | 87 |
| Gruppi con centro DQ nullo nelle tre pose, pixel più vicino | 52 | 69 |
| Gruppi con centro DQ nullo nelle tre pose, quattro vicini | 38 | 51 |
| Dischi di 441 nodi interamente puliti | 0 | 0 |

I 176 riferimenti elencano 7.077 input distinti. I 32 condivisi restano circoscritti alla coppia già nota. Le distanze minime fra centri sul cielo e fra quadrati sullo stesso sensore superano rispettivamente 5,30 gradi e 6,91 pixel.

**Decisione.** Non scegliere la maschera in base al raggiungimento di 59 controlli. La ricerca è stata estesa dopo avere osservato la copertura precedente. Nessuna finestra congelata o qualificata. Il modulo temporale della PR 1145 resta limitato al periodo originario. ARB e RQ hanno revisionato la pubblicazione diagnostica. Impronte in `hstFields20261226`.

## 26 dicembre · Origine delle calibrazioni ACS

**BKL-051.** I 67 bias e 67 dark corretti per il trasferimento di carica hanno nomi distinti. Nelle intestazioni CRDS abbiamo contato 5.263 citazioni di 5.231 esposizioni grezze distinte. Le visite `jenq16` e `jepn02` condividono 11 bias e 21 dark. La cronologia del [bias di novembre](https://hst-crds.stsci.edu/browse/66418463j_bia.fits) documenta il riuso di dati precedenti al fermo di ottobre 2021.

**Regola diagnostica.** La funzione `acs_lineage.calibration_groups` riceve per terna tre identificativi scientifici e le liste complete degli identificativi grezzi di bias e dark. Riunisce in un gruppo anche i collegamenti transitivi. Le 67 terne formano 66 componenti per queste sole dipendenze dichiarate. Non contare le due visite collegate come controlli indipendenti. Rimangono da esaminare le sistematiche comuni e la verità osservativa. Nessuna qualifica S1.

**BKL-046.** Nella visita `jbyj09` due pose riportano il contesto CRDS 1379 e una il 1377. Conservare il contesto per posa. La differenza da sola non prova una modifica del modello di calibrazione. La verifica riguarda intestazioni, senza attestare i pixel dei riferimenti. Impronte e risultati in `hstLineage20261226`. Il confronto temporale di [PR 1145](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1145) riproduce i 217 riscontri, senza attestare UTC.

## 26 dicembre · Secondi intercalari nelle osservazioni ACS

**BKL-051.** Le tre pose della visita `jcly02` risalgono al [30 giugno 2015](https://datacenter.iers.org/data/16/bulletinc-049.txt). Con giorni di 86.400 secondi lo scarto iniziale tra FITS ed ESA raggiunge 902,677 ms. Abbiamo confrontato i secondi dalla mezzanotte moltiplicando la frazione MJD di EXPSTART per 86.400 e quella del catalogo ESA per la durata del giorno UTC, verificata con Astropy. In questo modello lo scarto assoluto massimo della visita scende a 1,401 ms. Sulle 201 pose resta entro 2,001 ms.

**Verifica esterna.** Su 16 pose dello stesso catalogo esterne alle 67 terne, del [30 giugno 2012](https://datacenter.iers.org/data/16/bulletinc-043.txt) e del [31 dicembre 2016](https://datacenter.iers.org/data/16/bulletinc-052.txt), lo scarto iniziale resta entro 1,864 ms. La posa `jbfn16lfq` attraversa la mezzanotte. La durata ricavata dagli estremi ESA in questa scala supera EXPTIME di circa un secondo. La discrepanza resta aperta.

**BKL-046.** Nei [file di supporto Hubble](https://hst-docs.stsci.edu/hstdhb/2-hst-file-names/2-3-suffixes-of-files-common-to-all-instruments) CMD_EXP concorda con EXPTIME per tutte le 201 pose. Solo 50 intervalli previsti contengono l'intera esposizione dichiarata. Gli altri 151 sono più brevi della durata comandata. Non usare PSTRTIME e PSTPTIME come orari acquisiti.

**Decisione.** [FITS 4.0](https://fits.gsfc.nasa.gov/standard40/fits_standard40aa-le.pdf#page=43) prevede UTC come scala predefinita. Il confronto non certifica la convenzione dei singoli archivi né l'accuratezza assoluta dell'orologio. Nessuna correzione automatica o qualifica S1. Due esecuzioni concordanti per confronto. Impronte in `hstLeap20261226`.

## 26 dicembre · Cronologia delle 67 terne ACS

**BKL-051.** Le 201 coppie RAW e FLC concordano sui campi temporali. Per ogni posa abbiamo considerato come inizio più precoce il minimo tra data e ora di calendario ed `EXPSTART`. La fine più tarda è il massimo tra `EXPEND` e l'inizio più tardo più `EXPTIME`. I 134 intervalli interni alle terne sono positivi anche con questi estremi. Il minimo è 136,121184 secondi.

**BKL-046.** In tutte le pose l'ora di calendario precede `EXPSTART` di 3,328–999,168 ms. La durata fra `EXPSTART` ed `EXPEND` supera `EXPTIME` di 929,792–1.409,984 ms. Conserviamo separatamente i valori definiti nel [manuale ACS](https://hst-docs.stsci.edu/acsdhb/files/147981972/226395169/3/1769626064477/acs_dhb.pdf#page=56). Nessuna correzione automatica del flusso o degli orari.

**Limiti.** Le 402 intestazioni primarie esaminate non riportano `TIMESYS`. Il confronto interno non misura lo scarto assoluto dell'orologio. Lo stato temporale resta sconosciuto. Due esecuzioni identiche, riscontro con Astropy e revisioni ARB e RQ favorevoli alla pubblicazione diagnostica. Impronte in `hstClock6720261226`. Nessun controllo S1 qualificato.

## 26 dicembre · Misura del flusso con pixel mancanti

**BKL-051.** Dopo aver visto le maschere delle prime 62 terne, abbiamo esteso la ricerca mantenendo fisse le finestre precedenti. Su 62 terne supplementari, 44 superano il controllo del margine sul campo, 14 contengono la griglia e 5 superano anche il filtro sui riferimenti di bias e dark. Le 67 terne comprendono 201 identificativi distinti. Il centro risulta senza segnalazioni in tutte le pose per 52 terne usando il pixel più vicino e 38 usando quattro vicini. Nessun disco di 441 nodi è interamente pulito. La selezione esplorativa non dimostra indipendenza né qualifica controlli S1.

**BKL-046 e BKL-051.** Su quattro pose F814W da 10 s di 47 Tuc abbiamo separato per hash 1.771 picchi per costruire il profilo e 1.751 per valutarlo. Per ogni sensore e visita abbiamo adattato il profilo mediano con minimi quadrati senza pesi, escludendo artificialmente alcuni pixel. Il riferimento è il flusso misurato nel disco completo di raggio quattro pixel. La tabella riporta gli estremi fra otto gruppi. Lo scarto è relativo al flusso di riferimento.

| Esclusione | Mediana dello scarto assoluto | 90° percentile dello scarto assoluto | Flussi non positivi |
|---|---:|---:|---:|
| Nessuna | 6,90–9,06% | 15,41–24,06% | 0 |
| Pixel centrale | 3,78–7,70% | 12,43–19,44% | 0 |
| Colonna centrale | 7,11–9,16% | 20,34–28,40% | 0 |
| Nucleo 3×3 | 7,61–10,14% | 22,46–31,39% | 4 |

Anche con tutti i pixel la mediana dello scarto con segno varia da −5,78% a −4,18%. Il confronto con la stessa apertura non misura l'accuratezza assoluta. Picchi della stessa stella possono ricorrere in visite diverse. Manteniamo il metodo originale e le maschere. Due esecuzioni hanno prodotto rapporti identici (SHA-256 7791e1def263586e89014877433e426f8a579a6b3fa7ef52b4e0bdfdda0d96d4). Conserviamo una copia nello ZIP. Risultati per gruppo e impronte in `hstMaskTransfer20261226`.

## 26 dicembre · Copertura comune delle maschere Hubble

**BKL-051.** Sulle 62 finestre alternative fisse abbiamo esaminato 186 ritagli delle maschere di qualità ACS/WFC. Per ciascuno dei 16.641 nodi per terna abbiamo riunito i bit delle tre epoche. Il centro ha DQ nullo in tutte e tre le esposizioni per 48 terne usando il pixel più vicino e per 34 richiedendo tutti e quattro i vicini privi di segnalazioni. Nessun disco centrale di raggio 12 passi della griglia (441 nodi) è interamente privo di segnalazioni con uno dei due metodi. La regola conservativa DQ nullo misura la copertura e non costituisce una soglia di accettazione S1.

**BKL-046.** Cinque posizioni segnalate nel [flat F814W](https://hst-crds.stsci.edu/browse/qb12257pj_pfl.fits) compaiono in due terne. Tutte le 12 parole DQ esaminate in corrispondenza di queste posizioni contengono il bit 512. Questa coincidenza non ne dimostra la causa. I [flag ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions) possono coesistere. Limitare la verifica al solo flat sottostimerebbe le aree segnalate.

**Decisione.** Restano fissi i centri e le maschere originali. Servono un modello verificato per le misure con pixel esclusi e una verifica indipendente dell'assenza di eventi. Nessuna terna qualificata. ARB e RQ favorevoli alla pubblicazione diagnostica. Impronte in `hstMaskSupport20261226`.

## 26 dicembre · Geometria esplorativa Hubble per S1

**BKL-051.** Delle 129 terne ACS/WFC F814W preliminari, sette non hanno fornito tutti i prodotti FLC richiesti. Due delle 122 terne complete contengono una posa interrotta, confermata sia nei RAW sia nei FLC. Delle 120 rimanenti, 75 superano anche il controllo su uno stesso sensore con una griglia di 129 × 129 punti a passo di 0,05 secondi d'arco e margine di almeno tre pixel. L'ordine temporale tra pose è compatibile con le dichiarazioni esaminate. L'accuratezza UTC assoluta resta sconosciuta.

**BKL-046.** Le 75 terne hanno programmi distinti ma condividono i nomi dei riferimenti PFLTFILE, PCTETAB e IMPHTTAB. Escludendo il riuso tra terne dei nomi BIASFILE e DRKCFILE si arriva a un massimo di 62 terne, con 169.268.480 combinazioni di 59. Questi conteggi riguardano i nomi registrati negli header. Restano da verificare i contenuti dei riferimenti e gli errori sistematici comuni.

**Sensibilità alla posizione.** Se si esclude anche la sovrapposizione di dischi ipotetici di raggio un pixel sui centri nominali proiettati sullo stesso sensore, il massimo scende a 42. Questo scenario esplorativo non introduce una soglia S1.

**Finestre alternative.** Spostando i centri su una griglia deterministica senza consultare le intensità, due esecuzioni hanno individuato le stesse 62 terne con finestre quadrate di semilato 112 pixel. Nei 12.726 confronti tra esposizioni di terne diverse sullo stesso sensore, il distacco minimo lungo l'asse più separato è 9,835 pixel. Cambia la posizione in cielo rispetto al bersaglio nominale. Restano da verificare pixel utilizzabili, assenza di eventi, separazione dallo sviluppo e indipendenza statistica. ARB e RQ hanno approvato la pubblicazione esplorativa. Nessun controllo S1 qualificato o congelato. Impronte in `hstGeometry20261226`.

## 26 dicembre · Ripetibilità relativa su 47 Tuc

**BKL-046.** Sui due sensori ACS/WFC abbiamo moltiplicato segnale ed errore per la [mappa di area STScI](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/pixel-area-maps) divisa per la durata. Il controllo numerico del rapporto segnale/errore coinvolge 31.911.113 pixel validi F606W e 64.759.990 F814W (DQ nullo, dati finiti, errore positivo). Questa identità algebrica controlla il calcolo. L'accuratezza assoluta richiede riferimenti indipendenti.

**BKL-051.** Nelle quattro pose F814W da 10 s di GO-11677 (visite 04, 10, 16 e 22) abbiamo confrontato picchi selezionati nelle pose brevi. Il flusso è misurato entro 4 pixel con fondo mediano tra 12 e 16 pixel. Il supporto valido deve essere completo nel disco interno e almeno del 97% sia nel disco di 12 pixel sia nella corona di fondo. Resta separata la precedente prova sulle sorgenti delle pose lunghe.

Con associazioni univoche entro 0,1 secondi d'arco, 445 gruppi compaiono in due visite, 65 in tre e 2 in quattro. Ogni coppia interna deve rispettare il raggio. I 652 confronti a coppie condividono rilevazioni. La correzione riduce lo scarto assoluto in 379 confronti. Il percentile 90 migliora nelle sei coppie, la mediana peggiora leggermente per 04–22. Nei 67 gruppi con almeno tre visite la mediana dell'escursione scende da 0,1113 a 0,0916 mag. Quattro spostamenti artificiali progressivi (±5 e ±10 secondi d'arco per passo in ascensione retta proiettata) danno solo 3–4 coppie ciascuno e nessun gruppo di tre o più. Queste prove esplorative non stimano il tasso di falsi positivi e non qualificano controlli S1. Rapporti e impronta in `acs47TucDevelopment20261226`.

## 26 dicembre · Orari FITS e selezione preliminare S1

**BKL-051.** In questo campione di riserva il massimo è salito da 6 a 10 terne compatibili. Nessuna è qualificata per i 59 controlli indipendenti richiesti. Abbiamo recuperato le pagine successive di 38 ricerche LCO. Una ricerca separata per fa20 del 15 luglio 2025 è rimasta esclusa per discrepanza tra conteggio e risultati.

Dalle 5.959 osservazioni aggiuntive dopo le esclusioni sono emerse 12 terne. La verifica di 36 intestazioni ne ha trattenute 9, oltre alle 11 precedenti. L'enumerazione dei sottoinsiemi delle 20 terne ha confermato 264 selezioni massime. Sono alternative che condividono immagini. I controlli riguardano intervalli, campi, programmi, identificativi e riferimenti di calibrazione. La distanza temporale minima resta di 11,839 secondi tra pose della stessa terna e circa 29,07 ore tra terne selezionate considerando gli estremi degli orari disponibili. Questi margini descrivono la separazione relativa.

**BKL-046 e BKL-051.** Quattro terne compaiono in tutte le selezioni massime. Nelle 12 coppie di file grezzi e calibrati gli orari coincidono tra le due versioni di ciascuna posa, ma differiscono tra campi della stessa intestazione. Intervalli osservati in millisecondi, tre pose per camera.

| Camera | UTSTART meno DATE-OBS | UTSTART meno MJD-OBS |
|---|---:|---:|
| fa04 | 247–803 | 13.481,72–13.887,16 |
| fa05 | 168–892 | 12.272,00–12.807,52 |
| kb80 | 0 | 1.595,08–1.739,12 |
| kb96 | 0 | 1.370,44–1.832,96 |

Il [dizionario FITS di LCO](https://lco.global/documentation/data/fits-headers/) associa UTSTART all'apertura dell'otturatore e prevede che MJD-OBS corrisponda a DATE-OBS. Sulle sei pose fa04 e fa05 DATE-OBS contiene solo secondi interi. Per queste osservazioni storiche la definizione di EXPTIME va verificata in funzione dello strumento e della data.

Il [modulo offline della PR #1137](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1137) ha riprodotto i 36 scarti di apertura e durata. La ripetizione del calcolo ordina le pose per `DATE-OBS`. L'ordine coincide con quello dei gruppi di origine, senza fornire una verifica indipendente della cronologia. Il modulo non è collegato al registro e non genera TIME_PROOF. Conservare i valori originali senza correggere automaticamente l'orario. Lo stato resta UNKNOWN finché manca un riferimento UTC verificato. Impronte in `s1ClockEvidence20261226`.

## 25 dicembre · Astrometria con pixel mascherati

**BKL-051, R08.** Nella posa 24 di 2024 MK il pixel più vicino alla posizione prevista da JPL è mascherato. Adattando una gaussiana circolare su un piano ai 103 pixel validi su 169, lo scarto passa da 2,671″ a 0,502″. La prova originale resta fallita. La nuova misura usa una traccia già selezionata e il difetto era noto.

Abbiamo riutilizzato la stessa maschera su nove altre pose di MK e venti di 2023 DZ2. Per ogni posa abbiamo confrontato il ritaglio integro con quello mascherato, traslando il centro del ritaglio in x di +3, 0 e −3 pixel rispetto al picco. I tre confronti riutilizzano le stesse immagini. Su DZ2 le misure sono state salvate prima di confrontarle con JPL per identificativo e orario. Lo scarto massimo è 0,77846″ sui ritagli integri e 1,34380″ con la maschera simulata. Entrambe le sequenze erano già note.

**BKL-046.** Spostamento mediano del centro stimato tra misura integra e mascherata, in pixel.

| Oggetto | Pose | Centro +3 | Centro invariato | Centro −3 |
|---|---:|---:|---:|---:|
| 2024 MK | 9 | 0,024 | 0,067 | 0,500 |
| 2023 DZ2 | 20 | 0,045 | 0,341 | 0,877 |

Con centro −3 su DZ2 lo scarto da JPL aumenta in tutte le 20 pose e la larghezza stimata cambia in valore assoluto del 12% in mediana. Il numero di pixel validi da solo non basta per selezionare il trattamento. Nessuna nuova soglia operativa, scoperta o qualifica S1. Nel file di conoscenza, `maskedAstrometry20261225` riporta le impronte e i risultati. Gli offset registrati indicano la posizione relativa del picco, con segno opposto alla traslazione del centro.

## 24 dicembre · Persistenza su due epoche di M31

**Il controllo forzato conferma 49 dei 135 segnali deboli rilevati su 272 posizioni valide.** La ricerca precedente usava una sola epoca successiva, una griglia diversa e soglia 8. I due risultati non misurano direttamente un miglioramento.

Su quattro immagini LCO in banda W abbiamo combinato le mappe standardizzate delle due epoche successive, ciascuna confrontata con due riferimenti, stimando nuovamente il rumore. Delle 520 posizioni esterne al centro, 212 hanno una finestra completa di 101 × 101 pixel. Limitando il supporto a ±40 pixel otteniamo 272 posizioni valide e 248 escluse. Alterare i pixel esterni non cambia gli esiti nelle 212 finestre complete.

| Criterio | Finestre senza iniezione, segno + | Segno − | 3.000 conteggi | 30.000 conteggi |
|---|---:|---:|---:|---:|
| Picco combinato oltre 3 | 19 | 27 | 135 | 272 |
| Picchi su una coppia di sottrazioni senza immagini comuni | 0 | 1 | 11 | 272 |
| Misura forzata sulle quattro sottrazioni | 0 | 0 | 49 | 272 |

Per le iniezioni usiamo una PSF empirica a flusso costante nelle due epoche, senza rumore fotonico aggiuntivo, con tolleranza di 2 pixel. Senza iniezione contiamo finestre con picchi ovunque, privi di classificazione certa. Il modulo della PR #1134 adatta una gaussiana e un piano allo stesso centro, richiedendo flusso concorde e punteggio interpolato orientato per il segno superiore a 2 in ogni sottrazione.

**Limite per la ricerca di transienti.** Iniettando in una sola epoca, 3 casi su 1.088 sono classificati come persistenti. Le simulazioni condividono immagini e la selezione iniziale usa la mappa combinata. Questi conteggi non stimano il tasso di falsi positivi. Nessun veto automatico su eventi brevi o oggetti mobili. Soglie operative e requisiti S1 invariati. Il replay ha verificato 2.304 misure e 3.456 confronti. Impronte e risultati in `m31ForcedPersistence`.

### Controllo retrospettivo su M101

Sul campo reale di SN 2023ixf abbiamo usato le immagini LCO rp 59851304 e 60748941 come riferimenti per 60973896 e 60976741. Il primo confronto ha fornito 28 picchi positivi oltre 8. Su una griglia comune locale abbiamo sommato le quattro differenze normalizzate e ristimato il rumore. Esclusi 13 casi per maschera e 4 senza massimo oltre 3 entro due pixel dal centro arrotondato, abbiamo misurato 11 posizioni. Una sola supera il criterio su tutte le sottrazioni, a 0,202 secondi d'arco da SN 2023ixf. Le coordinate note sono state confrontate dopo la selezione. Ripetizione identica byte per byte. Il campo era già stato studiato e il primo confronto preseleziona i candidati. Nessuna stima di completezza o conferma indipendente S1.

## 24 dicembre · Rettifica degli assi nella ricerca locale su M31

**A 30.000 conteggi il modello spaziale recupera 272 segnali su 294 finestre valide. A 3.000 ne recupera zero alla stessa soglia.** Questi risultati riguardano simulazioni locali di sviluppo. Le due sottrazioni condividono la stessa posa successiva.

Per la prova sono stati ricavati profili empirici da 30 e 29 stelle esterne, separate da quelle usate per la correzione. A posizione nota, con 30.000 conteggi e correzione spaziale, gli errori assoluti relativi al 95° percentile sulle 299 posizioni sono 14,4%, 18,3% e 39,8% nei tre gruppi di distanza riportati sotto. Nessun rumore fotonico aggiunto.

### Ricerca dei picchi senza fornire la posizione al rilevatore

La prima versione locale disponeva X sulle righe e Y sulle colonne, mentre il rilevatore leggeva X dalle colonne. Sono superati i conteggi di recupero di `m31_peak_eval.json` e `m31_peak_curve.json`, incluso il precedente valore 55. La trasposizione prima della ricerca mantiene punteggi, segni e distanze reciproche. Un secondo calcolo ha invertito le coordinate attese sui vecchi cataloghi e confermato i recuperi a tutte e sette le soglie. Il rilevatore originale a campo esteso e la fotometria a posizione nota seguono percorsi separati.

Spostando il centro della finestra fino a sei pixel per asse, cinque finestre perdono la copertura richiesta. Nelle altre 294 si richiede un solo abbinamento positivo entro due pixel sia fra picchi sia dalla posizione iniettata, escludendo le posizioni con un picco positivo preesistente entro quel raggio anche in un solo confronto. Soglia pari a otto volte la deviazione assoluta mediana scalata per 1,4826 sopra la mediana locale.

| Correzione | Recuperi a 30.000 | Recuperi a 3.000 | Finestre con coppie positive prima dell’iniezione |
|---|---:|---:|---:|
| Nessuna | 240 | 0 | 51 |
| Uniforme | 269 | 0 | 16 |
| Spaziale | 272 | 0 | 5 |

Le coppie preesistenti possono trovarsi ovunque nella finestra e non costituiscono falsi positivi accertati. Con correzione spaziale e 30.000 conteggi mancano 13 abbinamenti per picco vicino presente in un solo confronto e 9 per assenza in entrambi. A 3.000 conteggi nessun picco positivo vicino supera tutti i controlli in alcun confronto. Scendendo a soglia 2 si recuperano 20 segnali deboli, con 6 posizioni già occupate e 23 finestre con coppie preesistenti. Nessuna modifica alle soglie operative. Evidenze in `m31PeakAxesCorrection`.

## 24 dicembre · Fondo cielo e affollamento su M31

**La correzione varia sul sensore, ma il vantaggio dipende dalla posa.** Non adottare una scelta automatica per BKL-046 né una soglia di rilevamento per BKL-051 da questa prova di sviluppo.

Su 561 misure comuni in cinque immagini di NGC 3621, con apertura di 8 pixel, la media ponderata per area riduce in tutte le pose lo scarto assoluto al 95° percentile rispetto al flusso nativo. Il massimo tra le pose passa da 8,51% a 2,03% rispetto alla mediana calcolata sui centri. Questa coerenza non misura l’accuratezza assoluta.

Su M31, in 344 misure reali incluse quelle non positive, la situazione cambia. Con una sorgente a 11–15 pixel nell’anello di fondo, la media ponderata dà uno scarto simmetrico al 95° percentile del 34,38% contro il 3,89% della media troncata del 10% per coda. La metrica è 200 volte la differenza assoluta divisa per la somma dei moduli. Per le 235 misure isolate la media ponderata dà 0,71%.

### Recupero di segnali simulati tra epoche

Delle 935 posizioni con iniezione su fondi reali, 462 appartengono alle due pose successive. In 299 casi sono utilizzabili anche entrambi i riferimenti con il supporto completo di 77 × 77 pixel. Le altre 163 posizioni restano escluse. Le gaussiane sono deterministiche, senza rumore fotonico aggiunto. Si misura il flusso a posizione nota e si fa la media delle due stime ottenute con riferimenti diversi. Il conteggio è per posizione e posa, senza presupporre indipendenza.

| Distanza dal vicino di catalogo | Posizioni | Senza correzione | Uniforme | Variabile sul sensore |
|---|---:|---:|---:|---:|
| Oltre 30 pixel | 92 | 8,5% | 7,7% | 8,1% |
| Da 11 a meno di 15 pixel | 95 | 59,7% | 12,8% | 12,3% |
| Da 6 a meno di 10 pixel | 112 | 66,9% | 43,0% | 41,8% |

Valori al 95° percentile dell’errore assoluto relativo a 30.000 conteggi, con larghezza di catalogo. Con sigma di 1,6 pixel la colonna spaziale sale rispettivamente a 45,9%, 49,6% e 51,8%. Le prove includono anche 3.000 conteggi e larghezza aumentata del 20%. Nessuna stima di completezza o falsi positivi deriva da queste misure forzate.

Per ogni coppia si stimano sei coefficienti sul riferimento e sulle sue derivate, costanti o lineari nelle coordinate. La verifica a quattro gruppi su 40 stelle esterne per coppia migliora il residuo normalizzato in 159 confronti su 160 con il modello spaziale. Le stesse stelle possono ricorrere tra coppie. Il vantaggio non si trasferisce uniformemente al centro. Senza iniezione, a 6–10 pixel, il 95° percentile del residuo assoluto passa da 5.704 a 9.244 conteggi nella prima posa e da 29.056 a 16.652 nella seconda. Anche stimare la correzione solo fuori dal centro o adattare direttamente le sorgenti vicine ha lasciato residui elevati.

Prossima verifica su dati separati con profili stellari empirici e controllo dei residui per posa. Impronte delle evidenze private in `r07CrowdingTransfer`. Nessun avanzamento della campagna confermativa S1 o della qualifica nativa.

## 24 dicembre · Rettifica delle simulazioni R07 su M31 e M101

**BKL-051.** Le simulazioni precedenti usavano profili troppo stretti. Nelle otto immagini esaminate BANZAI registra `L1FWHM` in secondi d’arco. Per ottenere la larghezza in pixel occorre dividere per `PIXSCALE`, come si ricava dal codice [1.10.0](https://github.com/LCOGT/banzai/blob/0e595467ca9077b81a31cb3c0d5ccaa1d8c6919c/banzai/photometry.py#L254) e [1.11.0](https://github.com/LCOGT/banzai/blob/ae76583a2d8505ca1bb0b9a2a5640cb7812c70ae/banzai/photometry.py#L253). I risultati storici su recupero, forma, contrasto e voto fra epoche dipendenti da quei profili restano consultabili solo per ricostruire gli esperimenti. Non usarli per selezionare candidati. Le rilevazioni sulle immagini senza iniezioni restano invariate.

A parità di posizioni e tempi di esposizione, abbiamo recuperato 805 gaussiane su 1.365 confronti in M31 e 386 su 924 in M101. Una verifica separata ha ricostruito le associazioni entro due pixel dalle coordinate celesti. La tabella conta le posizioni recuperate in **tutti** i confronti del campo.

| Campo | 250 | 500 | 1.000 | 2.000 | 4.000 | 8.000 | 16.000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| M31, 65 posizioni e tre epoche | 0 | 0 | 0 | 64 | 64 | 64 | 65 |
| M101, 33 posizioni e due epoche con due riferimenti | 0 | 0 | 0 | 0 | 0 | 28 | 33 |

Le colonne indicano il flusso sintetico nella prima esposizione, scalato nelle altre in proporzione alla durata. I confronti riutilizzano immagini e posizioni. Questi conteggi non stimano la sensibilità sul cielo. La verifica geometrica separata su M31 associa due rilevazioni vicine alla posizione nota di AT 2023yvj a raggi di 1, 2 e 3 secondi d’arco. L’associazione da sola non identifica una nova.

**La forma dipende dalla finestra scelta.** Su M31, con larghezze corrette e finestre di 9×9 e 13×13 pixel, ciascuna variante sbaglia una sola classificazione sui 3.596 segnali sintetici recuperati delle quattro classi. Sui 119 picchi originali, invece, 60 cambiano classe passando alla finestra più grande. Il modello assegna il profilo gaussiano a 44 segmenti e 12 blocchi, mentre 4 gaussiane diventano blocchi. In assenza di etichette fisiche indipendenti, nessuna delle due finestre giustifica uno scarto automatico.

**BKL-046.** In NGC 1850, omettendo un quarto degli abbinamenti di addestramento per volta lungo i due assi, solo 7 delle 11 divisioni inizialmente favorevoli su 16 conservano il vantaggio mediano in tutte le omissioni. Su 128 omissioni a coppie fisse, lo spostamento varia al massimo di circa 0,1811 pixel. Il risultato limita la generalizzazione del controllo precedente sulle singole omissioni.

Le impronte dei quattro archivi sono in `r07WidthCorrectionAndRegionalChecks` nelle sezioni di entrambe le milestone del file di conoscenza.

## 24 dicembre · M31 in due bande e verifica degli abbinamenti su NGC 1850

**BKL-051, banda rp.** Il controllo con Astropy e SciPy ha verificato 10.701 gruppi su immagini originali e simulazioni. A 1, 2 e 3 secondi d’arco la coppia vicina ad AT 2023yvj dista 0,205 e 0,183 secondi d’arco dalla posizione nota. È compatibile con una gaussiana in entrambe le finestre su entrambe le epoche. A un secondo d’arco è l’unica fra 16 associazioni di due o tre epoche a superare questo confronto. Con le larghezze corrette, 260 combinazioni di posizione e flusso su 455 recuperano la gaussiana in almeno due epoche concordi a ciascun raggio.

**Banda w, analisi retrospettiva.** Le quattro immagini riportano `WCSERR=4`. Restano escluse dalla calibrazione astrometrica assoluta. Per la sola verifica relativa abbiamo stimato una trasformazione affine da ciascuna delle quattro immagini rp alle quattro immagini w, escludendo dal fit i 320 pixel centrali di raggio. La ricerca iniziale entro 140 pixel ha mancato uno spostamento di circa 174 pixel. Estesa la ricerca a 512 pixel per asse, sui 16 allineamenti la distanza mediana fra stelle di verifica abbinate entro otto pixel va da 0,13 a 0,22 pixel. Le proiezioni della posizione nota sulla stessa esposizione differiscono al massimo di 0,155 pixel.

Abbiamo sottratto le esposizioni del 1 e 3 dicembre 2023 da quelle del 6 e 7 dicembre, con scala fotometrica relativa e convoluzione incrociata. Quattro coppie, quattro riferimenti geometrici e tre raggi di apertura (5, 8, 12 pixel) danno 48 misure correlate. Alla posizione nota il residuo è sempre positivo e primo per valore assoluto in 46 misure su 48. Limitando il confronto agli 84 controlli validi in tutte le misure, è primo in tutte e 48. La selezione a posteriori e il riuso dei dati escludono una conferma indipendente o una stima dei falsi positivi.

**BKL-046.** Su NGC 1850 abbiamo ricalcolato gli abbinamenti reciproci entro due pixel dopo ciascuna delle 128 omissioni regionali. Nessun abbinamento di verifica è stato perso o acquisito. I picchi e le coppie di addestramento restano fissi. La stabilità degli abbinamenti è distinta dal beneficio sulla mediana, stabile in 7 divisioni su 16.

Il file di conoscenza riporta le impronte dei tre archivi in `m31RelativeAndNgc1850Matching`.

## 24 dicembre · Ricerca di picchi su M31 senza selezione per posizione

**BKL-051.** Nelle stesse immagini w, la ricerca su una griglia di 1.101 × 1.101 pixel centrata sul rivelatore recupera un gruppo compatibile con AT 2023yvj. Abbiamo confrontato le coordinate note solo dopo aver formato i gruppi. Le trasformazioni sono quelle del controllo relativo precedente. L’analisi resta retrospettiva e il valore `WCSERR=4` resta invariato.

Per ciascuna delle quattro griglie rp, abbiamo incrociato due esposizioni anteriori con due successive. In ciascuna differenza abbiamo cercato massimi locali di entrambi i segni oltre otto volte la dispersione robusta rispetto alla mediana. Un quartetto contiene un picco per differenza, con lo stesso segno e tutte le distanze reciproche entro il raggio. Una connessione aggiuntiva rende il gruppo ambiguo.

- Con raggi di 1, 2 e 3 pixel risultano da 22 a 36 quartetti positivi. Confrontando i centri con i due cataloghi iniziali entro 2, 4 e 8 pixel, in ciascuna delle 36 configurazioni un solo gruppo resta senza controparte. La sorgente catalogata più vicina è a oltre 84 pixel. La distanza massima dei quattro picchi dalla posizione nota è inferiore a 0,238 secondi d’arco sulle griglie esaminate.
- Le altre cinque ripartizioni orientate delle quattro esposizioni non producono quartetti positivi, già prima del confronto con i cataloghi. Le configurazioni condividono i dati. L’assenza di una voce in catalogo non prova l’assenza fisica di una sorgente.
- Il modulo `peak_quartets.py` della PR #1119 riproduce il raggruppamento con entrambi i segni. Il confronto con SciPy su 72 configurazioni geometriche ha verificato 14.840 componenti, inclusi 142 gruppi ambigui e 708 quartetti. I conteggi includono ripetizioni.

Il modulo conserva le ambiguità. Registrazione, maschere e provenienza vanno verificate a monte. Non sono autorizzati scarti automatici. Per stimare falsi positivi e sensibilità servono campi indipendenti. Le impronte dei tre archivi sono in `m31SignedQuartets` nel file di conoscenza.

## 24 dicembre · NGC 3621 e conservazione del flusso tra camere

**BKL-051.** La prova originale in banda rp produce una coppia alla posizione di [SN 2024ggi](https://simbad.harvard.edu/simbad/sim-id?Ident=SN+2024ggi). I riferimenti LCO 40811895 e 40811981 sono della stessa notte. Nelle differenze con la posa 70210783 compare un picco positivo vicino al bersaglio. Con la posa 70198216 da 120 secondi manca il secondo riscontro. Nei 21 × 21 pixel attorno alla posizione prevista, tre pixel raggiungono la saturazione e cinque sono mascherati, incluso il centro. Il conteggio non dimostra da solo la causa della mancata rilevazione.

La posa 70198216 riporta `WCSERR=4`. La sola traslazione aveva trovato 18 abbinamenti sui 20 richiesti. Estendendo la ricerca iniziale a rotazione e scala sulle stelle di addestramento, il modello affine usa 71 coppie. Sulle 70 stelle di verifica abbinate entro otto pixel su 98 disponibili, la distanza mediana è 0,222 pixel. Si tratta di allineamento relativo.

**Variante successiva.** Sostituendo dopo il primo risultato la posa 70198216 con la 70183961 da 45 secondi, il centro del quartetto dista circa 0,171 secondi d’arco dalla posizione nota. Ai raggi di associazione di 1, 2 e 3 pixel, il campionamento singolo restituisce 21, 22 e 23 quartetti positivi. Con 4 × 4 campioni per pixel diventano 23, 24 e 25. Dopo il confronto con entrambi i cataloghi iniziali restano rispettivamente 1, 2 e 3 gruppi per entrambi i metodi, usando distanze di 2, 4 e 8 pixel. La variante non costituisce conferma indipendente.

**BKL-046.** Nel confronto tra camere, i valori per pixel ricampionati vanno riportati all’area del pixel di destinazione con il valore assoluto del determinante della trasformazione dalla griglia comune a quella nativa. La prima sottrazione senza questa correzione è conservata solo per diagnosi. Su cinque trasformazioni, nove posizioni, sedici fasi subpixel e quattro larghezze gaussiane abbiamo misurato l’errore sul flusso totale di 2.880 sorgenti sintetiche di flusso unitario.

| Metodo con correzione di area | Errore assoluto massimo sul flusso |
|---|---:|
| Bilineare, campione centrale | 8,149% |
| Cubico, campione centrale | 2,031% |
| Bilineare, griglia 2 × 2 | 1,862% |
| Bilineare, griglia 4 × 4 | 0,700% |

La griglia 4 × 4 propaga la maschera se un qualunque sottocampione usa pixel difettosi. I risultati riguardano il ricampionamento offline di gaussiane isolate senza rumore. Non qualificano un processo nativo PixInsight né la fotometria assoluta. Le impronte dei tre archivi sono in `ngc3621SamplingTransfer` nel file di conoscenza.

## 22 dicembre · Fotometria forzata di 2012 TC4

In 20 esposizioni LCO in banda w del 7 e 8 ottobre 2017 (richieste 1294345 e 1294985) abbiamo misurato il flusso nelle posizioni già note dalle effemeridi JPL. Per ciascun raggio di 3, 5 e 7 pixel abbiamo sottratto il fondo mediano di un anello da 9 a 13 pixel. La griglia di confronto comprende 224 posizioni distanti 30 pixel l’una dall’altra.

In tutte le 60 misure il flusso supera la mediana dei controlli locali. Al massimo tre controlli per misura hanno flusso uguale o superiore. Nella posa 7171375 il picco alla posizione prevista resta sotto la soglia del catalogo (7,5 contro 8 nella scala del filtro). Per i tre raggi i conteggi sono rispettivamente 0, 1 e 1 su 224. Il riscontro spiega come il catalogo possa mancare un segnale locale.

Il calcolo scalare sulle stesse coordinate riproduce i ranghi, i flussi, le mediane e gli scarti assoluti mediani. Aperture annidate e controlli riutilizzati rendono le misure dipendenti. Questa analisi retrospettiva non cambia le previsioni congelate, la soglia o l’esito della ricerca autonoma.

### BKL-051 · Tracce con una posa mancante

Nella visita 1294985 abbiamo confrontato le sequenze di sei posizioni iniziali comuni alle previsioni lineari e quadratiche. Per ogni posizione abbiamo contato le altre immagini iniziali con un picco entro 2 secondi d’arco. Il filtro esclude sequenze con almeno due posizioni ricorrenti in almeno tre altre immagini ciascuna.

| Riscontri singoli nelle quattro pose future | Ordine temporale, prima e dopo | Controllo permutato, prima e dopo |
| --- | --- | --- |
| Quattro | 4 → 3 | 0 → 0 |
| Tre e una posa senza riscontri | 31 → 19 | 47 → 24 |

Tra le 19 sequenze una sola presenta lo stesso massimo locale per entrambi i modelli nella posa mancante. Era presente anche prima del filtro. Il massimo, a 7,93 volte la dispersione robusta nel fotogramma filtrato 7171375, è distinto dal valore campionato alla posizione JPL. Nessuna coincidenza analoga nel controllo. Per quella sequenza le quattro previsioni di entrambi i modelli concordano con JPL entro 3 secondi d’arco. Nessuna delle tre sequenze complete soddisfa tale condizione.

Il criterio è stato definito a posteriori. La coincidenza non sostituisce la rilevazione mancante e non permette di classificare le altre sequenze come falsi positivi.

### BKL-051 · Replica sulle pose successive di TC4

**Esito negativo.** Abbiamo selezionato le pose 11–20 delle stesse due visite, senza riutilizzare i 20 fotogrammi precedenti. Prima di interrogare JPL abbiamo registrato le impronte delle previsioni, della selezione e dei picchi secondari. Il registro locale non certifica in modo indipendente la cronologia. I cataloghi delle sei immagini iniziali devono consentire la costruzione della traccia. Nelle quattro successive servono un riscontro univoco entro 2 secondi d’arco per posa e previsioni entro 3 secondi d’arco da JPL.

La visita 1294345 non produce tracce. Nella 1294985 due delle sei pose iniziali non presentano picchi di catalogo entro 2 secondi d’arco da TC4. I due modelli producono complessivamente 27.114 previsioni di sequenza su 6.807 tracce temporali e 6.750 di controllo. Nessuna supera il criterio completo. Il controllo scalare conferma gli insiemi delle sei identificazioni iniziali.

Con tre riscontri e una posa vuota restano 23 sequenze comuni ai due modelli in ordine temporale, 16 dopo il filtro. Nessuna presenta il picco condiviso osservato nella prima serie. Questa replica sullo stesso bersaglio e nelle stesse notti indica un limite della selezione iniziale. Il recupero di una posa futura non risolve le mancate rilevazioni iniziali.

### BKL-051 · Previsioni da quattro posizioni iniziali su sei

Abbiamo riesaminato entrambe le finestre già note delle due visite. Per ciascuna delle 15 combinazioni di quattro pose abbiamo stimato un moto lineare, richiedendo quattro riscontri iniziali univoci e due assenze entro 2 secondi d’arco. Le 2.837.182 ipotesi comprendono anche i controlli con ordine permutato.

Nella seconda finestra 1294985 una sola previsione concorda con JPL in tutte le quattro epoche. Le separazioni sono 0,214″, 0,191″, 0,166″ e 0,138″. Il catalogo fornisce tre riscontri univoci. Manca il terzo, nella posa 7171408. Nessuna previsione concorde con JPL soddisfa il requisito dei quattro riscontri.

Un secondo calcolo ha ricontrollato le distanze e i conteggi della sequenza concordante. Per le altre ipotesi ha verificato i totali per numero di riscontri, senza ricalcolare tutti gli scarti da JPL. Il confronto retrospettivo mostra che si può ricostruire il moto con due posizioni iniziali mancanti. Resta da selezionare la traccia corretta senza conoscere le effemeridi e confermarla in nuove osservazioni.

### BKL-051 · Confronto con il fondo celeste nelle tre pose mancanti

Per ogni traccia con quattro riscontri iniziali e tre futuri abbiamo campionato le due pose iniziali mancanti e quella futura mancante. Il punteggio è il minimo dei tre valori filtrati e normalizzati. Abbiamo poi sottratto a ciascun valore la mediana alla stessa posizione celeste nelle altre pose, con almeno sei riferimenti validi.

Nella seconda finestra 1294985 l’intensità da sola lascia 9.228 ipotesi su 10.495 con punteggio almeno pari al candidato TC4, incluso il candidato. Il confronto temporale esclude altre 107 ipotesi. A parità di campione, prima della sottrazione sono 9.142 su 10.388 e dopo rimane solo la traccia compatibile con TC4. Nessuna delle 10.255 ipotesi permutate valutabili raggiunge quel punteggio.

Il massimo del candidato è un risultato di ordinamento, non una significatività statistica. Il punteggio minimo è 6,900 e il massimo dei controlli è 1,211. L’audit sui primi tre percorsi della graduatoria congiunta riproduce nove campioni e nove differenze entro 1,78 × 10⁻¹⁵. Usa un kernel esplicito di 17 × 17 pixel, le stesse coordinate e la stessa scala globale. La maschera di 13 × 13 non copre i bordi del kernel. La graduatoria completa non è stata ricalcolata in modo indipendente. La visita era già nota e il quarto riscontro futuro resta assente.

### BKL-051 · Trasferimento su venti pose distinte di TC4

**Il risultato retrospettivo non si è ripetuto.** Abbiamo fissato protocollo e selezione delle immagini prima del trasferimento, poi salvato le previsioni e le graduatorie prima di consultare le nuove effemeridi. Le dieci pose del 19 settembre 2017 (1281475) aggiungono una notte. Le altre dieci dell’8 ottobre (1294985) provengono da una visita già esaminata. Il bersaglio è lo stesso.

| Visita | Pose iniziali con un picco entro 2″ da JPL | Ipotesi primarie in ordine temporale | Distanza da TC4 della prima traccia dopo sottrazione del fondo |
| --- | --- | --- | --- |
| 1281475 | 0 su 6 | 5.140 | 779,70–782,67″ |
| 1294985 | 1 su 6 | 3.828 | 619,94–626,79″ |

Nessuna delle 8.968 previsioni primarie in ordine temporale o delle 3.800 permutate supera il criterio completo. Tra le 667.058 ipotesi secondarie, controlli inclusi, nessuna concorda con JPL entro 3″ in tutte le quattro epoche future. La graduatoria non disponeva quindi di una traccia compatibile da selezionare. Un secondo calcolo ha verificato le separazioni degli otto primi classificati, prima e dopo la sottrazione e per entrambi gli ordini. La priorità passa alla verifica del segnale sulle immagini prima della selezione dei picchi.

### BKL-051 · Ricerca sul sensore prima della costruzione del catalogo

Nelle pose con inseguimento di TC4 abbiamo cercato segnali persistenti nelle stesse coordinate del sensore. Il primo tentativo combinava due filtri gaussiani e ordinava i pixel per il terzo valore più basso nelle prime sei immagini e il secondo nelle ultime quattro. I massimi iniziali cadevano sulla riga 27 in entrambe le visite. Nessuno dei primi cento picchi nelle due frazioni era entro 2″ da JPL alla rispettiva ultima epoca.

Abbiamo riesaminato gli stessi dati escludendo 64 pixel di bordo e confrontando ogni massimo locale con il fondo alla stessa posizione celeste nelle altre immagini della frazione. La selezione non usa le effemeridi, ma conoscevamo già le posizioni del bersaglio. È una prova retrospettiva.

| Visita | Pixel vincente nelle prime sei pose | Pixel vincente nelle ultime quattro | Errore massimo della previsione lineare |
| --- | --- | --- | --- |
| 19 settembre · 1281475 | (2747, 2077) | (2746, 2083) | 279,09″ |
| 8 ottobre · 1294985 | (2008, 2004) | (2008, 2004) | 0,786″ |

In ottobre i massimi sono unici. Proiettando il pixel vincente delle prime sei immagini con le rispettive soluzioni astrometriche, il modello lineare prevede le quattro posizioni successive con scarti di 0,402″, 0,516″, 0,643″ e 0,785″ da JPL. Il secondo calcolo su 28 separazioni riusa le soluzioni WCS e concorda entro 0,000001″.

La coincidenza spaziale da sola è ambigua. Entro cinque pixel troviamo 49 coppie fra gli elenchi di ottobre e 64 a settembre. I controlli traslati iniziali hanno meno di cento picchi e il loro WCS non segue la traslazione. Il metodo sfrutta l’inseguimento del bersaglio e non dimostra la scoperta di un oggetto sconosciuto. L’esito di settembre resta negativo. Restano necessari dati nuovi e la verifica dei singoli riscontri di catalogo.

### BKL-051 · Verifica temporale del metodo sul sensore

Abbiamo mantenuto il filtro precedente su venti pose distinte della stessa visita 1294985 dell’8 ottobre 2017, senza riutilizzare i sessanta fotogrammi già esaminati. In ciascuna finestra il massimo delle prime sei immagini ha fornito la previsione. Il massimo nelle quattro successive è stato calcolato separatamente. Le graduatorie e le previsioni sono state registrate prima di richiedere le effemeridi. Il sigillo è locale.

| Pose nella pagina LCO con offset 1400 | Distanza tra massimi | Scarto massimo dal riferimento sulle dieci pose | Errore massimo nelle quattro previsioni |
| --- | --- | --- | --- |
| 11–20 | 1 pixel | 0,780″ | 0,697″ |
| 21–30 | 2,24 pixel | 0,850″ | 1,380″ |

Entrambe le finestre rispettano i criteri diagnostici di massimo unico per gruppo, distanza entro 5 pixel, scarti entro 2″ e previsioni entro 3″. I controlli con traslazioni cicliche non li soddisfano. La verifica numerica di 28 separazioni riusa le soluzioni WCS. Il risultato riguarda TC4 con inseguimento nella stessa notte. Restano aperte la verifica su un’altra notte e la ricerca autonoma senza inseguimento del bersaglio. Il criterio primario di catalogo resta invariato.

### BKL-051 · Cambio di notte e strumento per TC4

**Il risultato dell’8 ottobre non si trasferisce alla camera kb82.** Il 10 ottobre 2017, visita 1296706, abbiamo usato le prime venti pose cronologiche in banda w della pagina LCO con offset 300. Le pose sono distinte da quelle già esaminate per la medesima visita. Il test mantiene il filtro sul sensore adattando le dimensioni a 1523 × 1020 pixel e registrando esplicitamente le selezioni vuote. Cambiano anche la cadenza e il tempo di esposizione, circa 5,94 secondi. Il confronto non isola l’effetto della camera.

| Finestra | Distanza tra massimi | Controllo traslato | Coppie entro 5 pixel fra i primi cento |
| --- | --- | --- | --- |
| 1–10 | 362,23 pixel | Selezione iniziale vuota | 11 |
| 11–20 | 496,70 pixel | Negativo | 12 |

Entrambe le distanze superano il limite di 5 pixel. L’audit riproduce 28 separazioni con lo stesso WCS. Il controllo vuoto non costituisce una conferma.

In una verifica successiva abbiamo ricalcolato il punteggio dei primi cento candidati per gruppo. Abbiamo escluso il pixel più luminoso entro due pixel dal massimo, stimato localmente il fondo e la dispersione e aggregato i valori con la mediana. Il candidato entro 2″ da JPL all’ultima epoca di ciascun gruppo scende dal 9º al 21º posto, dal 7º al 31º, dal 6º al 16º e dal 17º al 29º. Sono cambiate più componenti del punteggio. Il test non permette di attribuire il peggioramento alla sola esclusione del pixel più luminoso.

### BKL-051 · Controllo degli otto pixel vicini

Sulle prime venti pose kb82 della visita 1296706, sommare il profilo mediano entro tre pixel escludendo il massimo peggiora i ranghi dei candidati entro 2″ da JPL (9→22, 7→35, 6→17, 17→34). Alcuni picchi intensi hanno vicini deboli. Abbiamo quindi conservato l’ordine originale tra i primi cento, imponendo un centro sopra 2 e la media degli otto vicini sopra 1 e sopra il 20% del centro, in unità di rumore locale.

**Zero finestre su due superano il test sulle pose 21–40.** Nella prima lo scarto massimo da JPL raggiunge 2,046″ contro il limite di 2″. Nella seconda il massimo futuro dista 684 pixel dal massimo iniziale. Il secondo candidato futuro è a un pixel, osservazione retrospettiva che non cambia l’esito. Le previsioni lineari hanno scarti massimi di 1,301″ e 2,369″. Entrambi i controlli traslati sono vuoti. Nessuna validazione di scoperta su campo ignoto.

### BKL-046 · Ripresa Orion con verifica della firma in replica

Due riletture dopo l’uscita dell’emettitore effimero e 17 casi negativi respinti. La replica conserva il riferimento esterno in memoria. Restano da verificare la persistenza indipendente della chiave pubblica e dell’ultima impronta, la custodia continua e il lettore operativo. Nessuna iscrizione di produzione.

### BKL-051 · Associazione TC4 su cinquanta pose kb82

Le cinque finestre della pagina LCO 400 (visita 1296706, 10 ottobre 2017) superano i criteri su cinquanta pose distinte, cronologicamente precedenti alle quaranta della pagina 300. Il test conserva il filtro dei vicini, stima un centro subpixel sul profilo mediano e usa sei pose per prevedere le quattro successive. Richiede un unico candidato futuro entro 5 pixel dal centro di partenza e 3″ da ciascuna previsione. Le posizioni e le previsioni sono state registrate prima del confronto con JPL Horizons.

| Finestra | Scarto massimo sulle dieci posizioni (″) | Scarto massimo sulle quattro previsioni (″) |
| --- | ---: | ---: |
| 1 | 0,638 | 0,657 |
| 2 | 1,024 | 0,748 |
| 3 | 0,981 | 1,353 |
| 4 | 1,194 | 0,974 |
| 5 | 1,198 | 1,445 |

Le soglie rispetto a JPL erano 2″ e 3″. Il candidato futuro associato era sempre primo. I cinque controlli traslati erano vuoti in partenza. In un controllo supplementare retrospettivo, incrociando i gruppi con le quattro pose di altri orari, 20 candidati su 640 combinazioni passano il filtro spaziale e nessuno quello sulle direzioni previste per gli orari originali. Tolti i vincitori nelle cinque finestre corrette, nessuna delle 155 alternative supera il filtro spaziale. Questi dati riguardano un singolo oggetto inseguito in una visita. Restano da misurare specificità su altri campi e beneficio rispetto alla graduatoria per intensità.

### BKL-046 · Lettura Orion dopo uscita dello scrittore

In replica NTFS tre letture riuscite e sei rifiuti, inclusi sostituzione a byte invariati e ritorno alla generazione precedente. Il riferimento indipendente rimane nella memoria del padre. Il riavvio macchina e la custodia di produzione restano da qualificare.

### BKL-051 · Trasferimento alla fl15 del 7 ottobre

La procedura con centro subpixel fallisce sulla visita 1294345. Dalle pagine LCO 1500 e 1600 abbiamo escluso le venti pose già usate per i primi due gruppi e preso le prime dieci rimanenti in ordine cronologico. La posizione scelta nelle sei pose iniziali dista da 80,38″ a 80,86″ da JPL. Il divario di 39 minuti e 38 secondi prima delle quattro pose successive non spiega l’errore iniziale. Nessuna associazione valida.

La verifica retrospettiva ha riprodotto i primi cento candidati e ispezionato la graduatoria completa. Un picco compatibile con JPL in tutte le sei pose (massimo 1,988″) è al posto 155 su 808. Il suo punteggio di 3,256 è inferiore al 4,033 del centesimo. La selezione lo elimina prima del controllo sui vicini. La ricerca guidata da JPL lascia invariato il risultato negativo. Per misurare l’effetto del taglio occorre confrontare le associazioni con e senza limite su altri dati, contando anche gli abbinamenti spuri.

### BKL-051 · Semivarianza sulle 33 coppie F06

Per ogni differenza sinistra meno destra abbiamo sommato i quadrati delle differenze tra pixel a distanza 1, 2, 4, 8 e 16, separatamente per righe e colonne, e diviso per il doppio del numero di confronti validi geometricamente. Sul fotogramma intero la seconda implementazione ha riprodotto esattamente tutti i 330 totali interi tramite prodotti scalari.

Il rapporto orizzontale tra semivarianza a un pixel e a sedici pixel varia da 1,0302 a 1,0315 nelle cinque coppie bias e da 0,9948 a 0,9974 nelle ventotto coppie flat. Sono misure descrittive sui dati grezzi, senza rimozione di gradienti. Non isolano una causa fisica. La serie 04 su R15 è esclusa.

### BKL-051 · Effetto del limite di cento candidati

Il confronto retrospettivo ripete la selezione su tre gruppi di dieci pose fl15. Abbiamo incrociato due scelte indipendenti, mantenere i primi cento picchi o tutti i picchi e partire dal solo vincitore o da ogni candidato sopravvissuto al filtro dei vicini. Le quattro varianti superano tutte una sola visita su tre. Le finestre traslate non producono abbinamenti.

| Visita del 2017 | Risultato con tutti i candidati iniziali |
| --- | --- |
| 19 settembre | Sei abbinamenti entro soglia con il limite e otto senza. Nessuno concorda con TC4 secondo JPL. |
| 7 ottobre | Solo senza limite compare la coppia di ranghi 155 e 1. Distanza 2,707 pixel e scarto massimo delle posizioni da JPL 1,815″. Lo scarto fra previsione lineare e posizione associata arriva a 5,916″ contro il limite di 3″. |
| 8 ottobre | Una coppia valida in tutte le varianti. Scarto massimo delle posizioni da JPL 0,589″. |

Il 7 ottobre, usando come ingressi le prime sei posizioni ideali di Horizons, la previsione lineare si discosta dalle successive fino a 4,197″. Con le posizioni misurate della coppia 155 e 1 lo scarto massimo della previsione da JPL è 6,339″ e con un modello quadratico sale a 88,916″. Il confronto non giustifica la rimozione del limite né il cambio di modello. Nessuna promozione scientifica.

### BKL-046 · Verifica del riferimento esterno Orion

Il lettore della replica NTFS controlla la firma del riferimento e il legame con la generazione e l’uscita osservata. Tre letture riuscite e undici rifiuti prima dell’osservazione. I dati sono sintetici e il padre resta attivo. Restano aperti il deposito indipendente della generazione attesa, il riavvio macchina e la qualifica delle chiavi operative.

### BKL-051 · Moto atteso sul sensore e prova di 169 velocità

La distanza massima tra le posizioni di TC4 previste da JPL e proiettate con il WCS delle prime sei immagini è 14,98 pixel il 19 settembre, 3,70 il 7 ottobre e 1,74 l’8 ottobre 2017. Sulle dieci pose le distanze diventano 16,98, 4,31 e 2,14 pixel. Una direzione celeste fissa si sposta invece di 73,11, 282,42 e 95,80 pixel nelle tre finestre complete. Le coordinate previste descrivono la geometria del campo. Non sono misure di centroidi o del comando impartito alla montatura.

**Nessuna delle tre visite supera la variante sperimentale.** Il codice stima la velocità del centro campo dalle prime sei immagini, prova 169 velocità per picco e ordina i candidati per contrasto rispetto alla medesima posizione celeste nelle altre pose. Il confronto con JPL avviene sulla graduatoria salvata. Sono gli stessi tre gruppi fl15 già studiati.

- Il 19 settembre una corrispondenza entro 1,855″ dalle previsioni del candidato arriva fino a 635,806″ da TC4 nelle pose future.
- Il 7 ottobre il vincitore non trova una corrispondenza futura.
- L’8 ottobre due velocità dello stesso candidato ottengono il massimo. La soluzione conservata rispetta le soglie geometriche, ma la velocità non è univoca.

Nessun controllo traslato supera la prova. Resta in vigore il risultato precedente per il metodo originale. La variante non è promossa.

### BKL-051 · Inventario preliminare per la campagna confermativa S1

Il [piano S1](BKL-051-S1-CONFIRMATORY-CAMPAIGN-2026-10-15.md) richiede 59 controlli indipendenti. La ricerca ha utilizzato esclusivamente metadati pubblici della rete di telescopi di Las Cumbres Observatory ([crediti e condizioni CC BY-NC 4.0](https://lco.global/observatory/acknowledgments/)). Il campionamento considera la prima pagina di massimo cento esposizioni scientifiche rp di livello 91 ogni cinque giorni dal 3 gennaio 2022 al 23 aprile 2023. Non è un censimento completo.

Fra 9.600 record di 96 date risultano 66 triplette candidate su notti distinte. Le 198 immagini provengono da 20 camere e 42 programmi, con un massimo di cinque triplette dallo stesso programma. I centri dei campi di triplette diverse distano almeno 4,97°. Il controllo contro 327 file di sviluppo non ha rilevato coincidenze per nome o identificativo disponibile. Solo 321 file hanno un identificativo numerico ricavabile. L’inventario è parziale e il controllo non esclude ricodifiche.

**Zero triplette riservate o qualificate.** Per ciascun caso restano da documentare riferimento di assenza del fenomeno cercato, indipendenza, separazione dallo sviluppo, banda, calibrazione, incertezza e tempi. L’inventario non seleziona gli esiti e non alimenta il registro confermativo.

### BKL-051 · Campione esteso su programmi distinti

Il secondo inventario include il primo. Abbiamo aggiunto 96 date a intervalli di cinque giorni dal 1º settembre 2020 al 20 dicembre 2021, limitando questa seconda ricerca alla fascia 00–12 UTC. Le 192 date campionate forniscono 19.020 record. Fra 429 triplette possibili abbiamo selezionato 64 triplette, ognuna su un programma osservativo e una notte distinti. I due inventari non si sommano.

Le 192 immagini provengono da 25 camere, con un massimo di otto triplette per camera. I centri di campo di triplette diverse distano almeno 2,95°. Nessuna coincidenza per nome o ID disponibile nel perimetro di sviluppo censito. Il vincolo aggiuntivo sui programmi riduce il riuso, senza dimostrare indipendenza. Restano zero controlli riservati o qualificati. Il conteggio di 59 è un requisito di validazione, non un criterio per scartare risultati dopo l’esecuzione.

### BKL-046 · Rilettura Orion dopo uscita del padre

Il lettore ha accettato due volte la prova sintetica dopo l’uscita sia del padre sia dello scrittore e ha respinto un’impronta modificata prima dell’osservazione. I sei file sono rimasti invariati. Per verificare la stessa prova dopo un riavvio, conservare gli originali NTFS e controllare da un canale indipendente gli interpreti, il lettore e la seguente impronta SHA-256 del solo riferimento pubblico sintetico.

~~~text
9f22ca29c374d8f7d421bd446a4676b5b4e2e15e49f7790f27a9e1632a0d0c63
~~~

Questo riscontro non attesta un riavvio e non autorizza iscrizione, emissione di firme o avvii di produzione.

**Verifica successiva del 22 dicembre 2026.** Dopo il riavvio di DSG-Shared, il lettore Orion ha recuperato il riferimento dal commit GitHub indicato. Ha respinto l’impronta errata prima dell’osservazione e accettato quella attesa una volta. I sei file sintetici sono rimasti invariati. La custodia di produzione resta da qualificare.

### BKL-051 · TC4 su altre 100 immagini LCO

Tre prove distinte sullo stesso asteroide, con selezione delle immagini prima del download e risultati del rilevatore salvati prima del confronto con JPL. ARB e RQ hanno approvato la pubblicazione esplorativa.

1. **Trasferimento del filtro su 20 pose.** Nelle prime dieci pose per visita di 1296002 e 1296758 (fl15, rp), dopo il margine di 48 pixel rimangono due coppie e una. Una per visita concorda con JPL entro 3″ in tutte le proiezioni, con scarti massimi di 0,931″ e 0,909″. Usare WCS con o senza correzioni automatiche non cambia le 40 proiezioni confrontate, incluso il controllo rimasto. Questo confronto misura la compatibilità delle coppie, senza selezionare un vincitore autonomo.
2. **Primo candidato su 40 pose.** Per le pose 11–20 delle stesse visite e le prime dieci di 1296689 e 1296446, il metodo di classificazione usa due blocchi da sei e quattro immagini. Richiede un primo posto unico per blocco, distanza sul sensore entro 5 pixel, dieci proiezioni entro 2″ e quattro previsioni lineari dal primo blocco entro 3″. Il controllo traslato deve fallire. Passano le tre finestre rp. In 1296446 (fl06, ip) il primo picco è stabile ma dista oltre 733″ dal riferimento. Il secondo rango concorda entro 0,410″ solo nel confronto a posteriori. L’esito resta 3/4.
3. **Confronto morfologico su 40 pose diverse.** Due finestre consecutive di dieci pose per ciascuna richiesta 1296692 e 1296693 (fl03 e fl05, ip). Fra i primi 100 candidati si cerca il migliore ammissibile. Su ritagli validi 13 × 13 si sottrae il fondo mediano periferico e si divide il massimo per la somma dei residui positivi. La mediana per blocco deve essere al massimo 0,15. Rispetto alla regola originale, cambia solo la prima finestra di 1296692, dove viene selezionato il secondo rango in entrambi i blocchi. La variante supera 4/4 finestre contro 3/4. Nessun controllo traslato supera i criteri.

Le proiezioni per finestra derivano da due posizioni aggregate. Le quattro finestre del confronto morfologico appartengono alla stessa notte. Restano da verificare altri bersagli e campi negativi per misurare sensibilità e falsi positivi. Nessuna modifica alle soglie di produzione.

### BKL-051 · TC4 su due visite già esaminate

La fotometria forzata ha usato le posizioni JPL. Separatamente, la ricerca ha combinato le prime sei immagini e le ultime quattro di ogni visita sulla griglia del sensore. Ha salvato le coppie prima del confronto con JPL. Ogni confronto usa due centroidi proiettati con dieci soluzioni astrometriche. Una coppia è compatibile se tutte le separazioni sono entro 3″.

| Visita LCO | Coppie iniziali (compatibili) | Differenza di gaussiane (σ 2 e 12 px) | Dopo margine (compatibili) | Scarto massimo della coppia compatibile |
|---|---:|---:|---:|---:|
| 1294345 | 0 (0) | 224 | 39 (1) | 1,002″ |
| 1294985 | 59 (1) | 177 | 5 (1) | 0,667″ |

Il margine di 48 pixel è stato scelto dopo aver osservato l’accumulo ai bordi e applicato dopo l’associazione. Dei controlli traslati di 35 pixel sui due assi rimane una sola coppia, incompatibile con JPL. ARB e RQ hanno approvato la pubblicazione esplorativa. Il risultato non stima il tasso di falsi positivi e non modifica l’esito della prova originaria. Serve una verifica su visite distinte con parametri fissati in anticipo.

### BKL-051 · Riproducibilità numerica della previsione TC4

Per la visita 1294985 il calcolo scalare si è concluso dopo il congelamento delle previsioni vettoriali. A parità di dati, ogni percorso e grado del modello ha restituito le stesse associazioni nelle quattro epoche successive. Lo scarto angolare massimo tra le posizioni calcolate è inferiore a 2,05 × 10⁻¹⁰ secondi d’arco.

| Sequenza | Percorsi | Modelli per percorso | Confronti |
| --- | ---: | ---: | ---: |
| Cronologica | 7.720 | 2 | 15.440 |
| Permutata | 7.804 | 2 | 15.608 |

Il confronto respinge otto alterazioni introdotte appositamente e accetta un ordine diverso delle righe. Misura la riproducibilità del calcolo sugli stessi dati. Per il bersaglio resta una mancata associazione nella seconda delle quattro epoche. Il criterio scientifico richiede tutte e quattro. Le soglie restano invariate.

### BKL-046 · Verifica della riapertura di Orion nella sessione corrente

Il lettore ha rifiutato l’impronta errata prima di osservare la replica e ha eseguito una sola osservazione con l’impronta recuperata dalla revisione GitHub. Il controllo dedicato al riavvio ha respinto la sessione corrente perché il sistema era già avviato alla creazione della replica. Rimangono da verificare la riapertura dopo un avvio successivo e la fiducia di produzione.

### BKL-046 · Sensibilità della registrazione di NGC 1850 alla singola corrispondenza

La scelta tra WCS originale, traslazione mediana e traslazione media è stata ripetuta omettendo a turno ciascuna coppia di picchi di addestramento. A ogni omissione abbiamo ricalcolato la scelta sul solo campione rimasto, mediante convalida interna che esclude a turno una coppia. La verifica usa la media delle distanze mediane dal picco più vicino nei due versi, sulla metà opposta dell’immagine.

Delle 20 suddivisioni, nove hanno dati insufficienti fin dall’inizio. Altre due scendono sotto il minimo di quattro coppie di addestramento dopo l’omissione. Prima di questa esclusione, la coppia di visite 7–8 sul lato X negativo peggiorava di 0,756 pixel e la 9–10 sul lato Y positivo restava invariata.

Nelle nove suddivisioni rimaste, la scelta iniziale migliorava la distanza in nove casi. In otto il miglioramento persiste a ogni omissione, ma soltanto in sei rimane identico il modello scelto. Tornando al WCS originale quando la scelta cambia, si ottengono sei miglioramenti e tre risultati invariati. Per la coppia 9–10 sul lato X negativo la scelta cambia cinque volte su sei. Nella metà di verifica non ci sono corrispondenze reciproche entro tre pixel e il punteggio descrive soltanto la distanza tra insiemi di picchi.

Le suddivisioni sono sovrapposte. ARB e RQ hanno revisionato questa analisi retrospettiva per la pubblicazione diagnostica. La scelta automatica di una correzione globale resta da validare.

### BKL-051 · Dipendenze tra i controlli candidati S1

Il supplemento mirato considera 8.934 record di 96 date di [Las Cumbres Observatory](https://lco.global/observatory/acknowledgments/). La selezione aggiunge 29 triplette alle 64 precedenti senza sostituirle. La separazione minima tra centri appartenenti a triplette diverse supera 2,95 gradi. Nessuno dei nuovi identificativi o nomi coincide con quelli dei 327 file di sviluppo censiti. La verifica sui metadati lascia aperte le dipendenze da camera, calibrazioni e maschere condivise.

LCO ha [annunciato l’introduzione del piano ERR per aprile 2020](https://lco.global/news/teide-shut-down-banzai-update/). L’assenza del piano impedisce di assumere una mappa delle incertezze fornita dalla pipeline. Anche quando il piano è presente, resta da verificare la copertura del modello d’incertezza adottato. Questa procedura non riserva né qualifica triplette.

### BKL-046 · Custodia delle evidenze Orion su NTFS

Su sei file sintetici, due verifiche hanno respinto tutte le 12 aperture concorrenti in scrittura durante la custodia. Dopo il rilascio sono riuscite tutte e 12. Il lettore ha rifiutato ciascuno dei 18 casi di assenza, sostituzione a contenuto identico o alterazione. Restano da verificare la riapertura dopo riavvio e la catena operativa.

### BKL-051 · Dipendenze strumentali prima del congelamento S1

Abbiamo esaminato tutte le 37.820 selezioni di 59 terne tra le 62 che superano il controllo della durata. Le 62 terne usano 23 camere e 29 riferimenti nominali alle maschere. Fra terne distinte non abbiamo trovato riferimenti nominali comuni a bias, dark o flat.

| Coppie di terne con un riferimento comune | Su 62 terne | Minimo su 59 | Massimo su 59 |
| --- | ---: | ---: | ---: |
| Camera | 74 | 62 | 74 |
| Maschera | 57 | 47 | 57 |

Ottanta selezioni raggiungono entrambi i minimi. Le 47 coppie con maschera comune sono già comprese nelle 62 con camera comune. Il conteggio diretto delle coppie concorda con quello per molteplicità. ARB e RQ hanno revisionato il metodo. Nessuna selezione è stata congelata.

Per la revisione globale occorre verificare il contenuto effettivo delle calibrazioni e valutare gli errori condivisi per camera e maschera. I nomi da soli non dimostrano né indipendenza né correlazione degli errori. Il piano richiede 59 gruppi indipendenti, senza imporre 59 camere diverse.

### BKL-051 · Precisione delle date e confronto con i metadati dei grezzi

Con le ultime 45 immagini LCO il campione sale a 120 terne, 360 file distinti. Restano 91 terne dopo il controllo ERR, 83 dopo la configurazione delle ruote portafiltri, 62 dopo la copertura e ancora 62 dopo la verifica della durata.

Per tutte le 186 pose di queste 62 terne la differenza UTSTOP − UTSTART coincide con EXPTIME alla precisione registrata. La cifra meno significativa di MJD-OBS vale 8,64 ms. Anche concedendo un’intera unità più 1 ms, 185 pose superano la tolleranza diagnostica rispetto a DATE-OBS. In nessuna terna esiste uno scarto costante che soddisfi simultaneamente i tre intervalli. La risoluzione testuale non certifica l’accuratezza dell’orologio.

Il primo controllo su 150 pose di 50 terne riportava 72 concordanze con il grezzo. Il lettore riconosceva soltanto i nomi con trattino basso. Accettando anche DATE-OBS e MJD-OBS con trattino, e rifiutando alias discordanti, abbiamo recuperato le altre 66 letture disponibili. Per le ultime 12 pose il controllo aggregato si interrompeva su un collegamento HTTP 404. Separando il confronto delle intestazioni dalla verifica dei collegamenti, abbiamo riscontrato concordanza sui campi esaminati per tutte le 150 pose delle 50 terne. La concordanza riproduce lo scarto fra i due orari, senza risolverlo. Per 40 terne coincidono anche i quattro riferimenti nominali di calibrazione per nome, tipo, livello e camera.

Nelle 12 pose con collegamenti incompleti abbiamo verificato i riferimenti a bias, dark e flat. Manca la conferma della maschera. I tre identificativi irrisolti ricorrono rispettivamente in sei, tre e tre pose. Il codice 404 non permette di identificare il contenuto dei collegamenti. Archivio locale supplementare `clock-extra-split.zip`, SHA-256 `8d9bc239b2bab695c415741287c0fde644833afb95ab32ac2a51a2b52edbee62`.

Sulle 62 terne con durata coerente abbiamo stimato lo scarto mediano di ogni camera escludendo di volta in volta la terna esaminata. Nessuna delle 57 terne valutabili rientra in ±9,64 ms su tutte e tre le pose. Per cinque manca un confronto sulla stessa camera. Non abbiamo applicato correzioni. Un sondaggio separato del 2025 ha individuato otto terne su dodici date campionate. Anche queste presentano scarti superiori alla tolleranza diagnostica. Archivio locale `clock-alias-v2.zip`, SHA-256 `f67144f5b3c59e372f865fc697ee17f7ffcbc8dae3b351be3eb7371a2561699b`.

### Verifica delle calibrazioni LCO per S1

Sulle 40 terne con riferimenti nominali conformi abbiamo controllato 120 immagini scientifiche e 141 identificativi di calibrazione distinti, tre comuni ai due campioni. I prodotti correnti contengono 422 piani bidimensionali. In 27 terne ogni riferimento ha una sola versione pubblica rilevata, in otto variano solo le versioni delle maschere a pixel decodificati identici, in cinque cambiano i dati di calibrazione.

Nel supplemento di 21 terne, 19 hanno riferimenti a versione singola. In una terna le tre versioni della maschera hanno pixel identici, in un’altra le due versioni del dark hanno valori scientifici differenti. Nessuna attribuzione storica o qualifica S1. Archivio locale `supplement-v1.zip`, SHA-256 `16786ab9c814ab364022040d81ef7793f7881e1e63b74ef5e9b63c4ac92908b1`.

#### Primo campione di 19 terne

Per 19 terne abbiamo confrontato i 228 riferimenti nelle intestazioni di 57 immagini con i nomi dell’archivio. Rimangono 65 identificativi distinti, inclusi otto riferimenti a maschere. I dati correnti contengono 194 piani bidimensionali esaminati. Il confronto delle dimensioni tiene conto dell’ordine degli assi FITS rispetto agli indici NumPy. Le maschere grezze possono avere una geometria diversa e richiedono una verifica della trasformazione.

| Terne | Esito del confronto delle versioni pubbliche |
|---:|---|
| 8 | Una sola versione per ogni riferimento nel campione dell’archivio |
| 7 | Più versioni delle sole maschere, con gli stessi valori nei piani decodificati |
| 4 | Almeno una differenza nei dati di bias, dark o flat |

Abbiamo confrontato 21 versioni dei nove identificativi multiversione. In una terna la maschera delle tre immagini coincide con quella di una delle due versioni del flat e differisce dall’altra di un pixel. Questa coincidenza e le date di inserimento nell’archivio non provano quale versione sia stata applicata.

Secondo la [specifica FITS di LCO](https://lco.global/documentation/data/fits-headers/), DATE-OBS si riferisce all’apertura dell’otturatore e MJD-OBS dovrebbe esprimere lo stesso istante. La discordanza osservata richiede verifica della provenienza temporale. Non abbiamo applicato correzioni o riservato terne. Nessuna qualifica S1.

ARB e RQ hanno approvato la pubblicazione diagnostica. Archivio locale di script, metadati e riscontri senza immagini grezze `S1-calibration-content-v1.zip`, SHA-256 `b9badf52927c278ef4073fea030fc52961d4691c4654e2ab69d1bdfe88b7783b`.

### BKL-051 · Coerenza temporale dei candidati S1

Con altre 12 terne il campione diagnostico raggiunge 105 terne e 315 file distinti del [Las Cumbres Observatory](https://lco.global/observatory/acknowledgments/). Nessuna coincidenza con i 327 file di sviluppo controllati. I conteggi seguenti sono cumulativi.

| Controllo | Terne rimaste |
| --- | ---: |
| Presenza di ERR nelle tre immagini | 76 |
| Stessa ruota portafiltri | 68 |
| Copertura della griglia di 31 × 31 punti | 50 |
| Coerenza fra DATE-OBS, UTSTART e durata | 50 |
| Scarto assoluto fra DATE-OBS e MJD-OBS entro 1 ms | 0 |

La [documentazione LCO](https://lco.global/documentation/data/fits-headers/) indica che MJD-OBS deriva da DATE-OBS. In tutte le 50 terne lo scarto con segno varia di oltre 2 ms fra le pose. Una correzione costante per terna o per camera non basta a rispettare la soglia diagnostica di 1 ms. Nessuna correzione applicata. La causa resta aperta e nessuna terna è qualificata o prenotata.

### BKL-046 · Catena delle ricevute Orion

In replica, il verificatore ha controllato tre record concatenati con chiavi effimere e respinto 25 casi negativi. L’uso operativo richiede ancora che una fonte indipendente attesti la chiave e l’impronta dell’ultimo record valido, e che il lettore confronti i file reali con le identità verificate.

### BKL-046 · Verifica delle prove pubbliche Orion

Il verificatore diagnostico ha controllato cinque prove sintetiche due volte senza generare chiavi o firmare durante la verifica. Ha respinto 31 casi negativi. Un collaudo aggiuntivo ha ricostruito la catena di 22 record e respinto otto alterazioni del riepilogo. La ripresa operativa richiede ancora impronte attestate separatamente e custodia verificata.

## 22 dicembre · M31 e sensibilità alla griglia di registrazione

Alla posizione nota di [AT 2023yvj](https://www.wis-tns.org/object/2023yvj) abbiamo confrontato tre coppie di immagini LCO in banda rp. Per ogni coppia abbiamo misurato la variazione tra la posa successiva e la precedente, prima direttamente e poi per differenza tra le misure riferite alla stessa posa 66210883. Abbiamo usato aperture di raggio 5, 8 e 12 pixel e una corona di fondo da 16 a 21 pixel. Le misure usano la scala dei conteggi del riferimento. La verifica successiva ha invertito le immagini per cambiare la griglia, mantenendo la convenzione di segno temporale.

In tutti e nove i confronti la variazione è negativa con entrambi gli orientamenti e passando per il riferimento. Lo scarto massimo fra le due misure dirette è 253,48 unità. Il disaccordo fra metodo diretto e metodo con riferimento è maggiore nella coppia 66324867–66403902 a raggio 5.

| Raggio in pixel | Diretto meno via riferimento | Griglia inversa meno via riferimento | Controlli con scarto assoluto almeno pari, nei due versi |
| ---: | ---: | ---: | --- |
| 5 | −4.272 | −4.298 | 0/148 e 0/148 |
| 8 | −3.116 | −3.034 | 2/148 e 1/148 |
| 12 | −1.584 | −1.593 | 9/148 e 8/148 |

Per 66324867–66370087 a raggio 8 lo stesso conteggio cambia da 82 a 45 su 132. I controlli misurano il disaccordo fra metodi, non la probabilità di una scoperta. Le pose sono condivise, il bersaglio era noto e l’inversione della griglia è stata aggiunta dopo la prima analisi. ARB e RQ hanno approvato la pubblicazione esplorativa. Il record `m31GridClosure` riporta entrambi i versi senza selezionare il più favorevole.

## 22 dicembre · Controllo delle 33 coppie F06

Abbiamo ricalcolato dai campioni interi le statistiche registrate da PixInsight per 66 immagini distinte delle serie 00–03 e 05–09. Il confronto include l’intero sensore e nove regioni da 256 × 256 pixel per coppia. Per ciascuna regione abbiamo controllato media, varianza campionaria, minimo e massimo dei due ingressi e della loro differenza. Lo scarto assoluto massimo sui 3.960 valori normalizzati è 1,09 × 10⁻¹⁹ arrotondato per eccesso. Coincidono anche i 1.320 conteggi di campioni a zero e a fondo scala nei due ingressi.

### Correlazione tra pixel adiacenti

La tabella riporta la mediana per serie dei coefficienti di Pearson tra pixel contigui nella differenza sinistra meno destra a pieno formato. Il calcolo usa i campioni grezzi, senza rimozione delle tendenze. I due metodi di calcolo, con somme intere e con centratura in virgola mobile, concordano sui 660 coefficienti entro 1,39 × 10⁻¹⁷.

| Serie | Coppie | Orizzontale | Verticale |
| --- | ---: | ---: | ---: |
| 00 | 5 | -0,02995 | -0,00049 |
| 01 | 5 | 0,00405 | -0,00018 |
| 02 | 5 | 0,00383 | 0,00014 |
| 03 | 5 | 0,00432 | -0,00007 |
| 05 | 5 | 0,00352 | -0,00012 |
| 06 | 2 | 0,00367 | 0,00061 |
| 07 | 2 | 0,00369 | -0,00013 |
| 08 | 2 | 0,00374 | -0,00009 |
| 09 | 2 | 0,00370 | -0,00030 |

La correlazione orizzontale cambia segno tra la serie 00 di bias e i flat. Il confronto da solo non identifica una causa fisica. Le regioni si sovrappongono al fotogramma intero e le serie 06–09 contengono appena due coppie ciascuna. La serie 04 segue il percorso R15 separato. Restano aperte la stima della covarianza fisica e la validazione della calibrazione. Il record `f06Adjacent33` conserva le mediane senza arrotondamento e l’impronta dell’archivio.

### Serie 04 · Estensione storica R15

Abbiamo confrontato i tre record R4 dell’archivio R15 con il registro e verificato le due copie del risultato terminale. Le cinque coppie di flat L-Pro M51 aggiungono 600 statistiche, 200 conteggi agli estremi e 100 coefficienti. La mediana a pieno formato vale 0,00396 in orizzontale e −0,00006 in verticale. Nessuna nuova esecuzione di PixInsight.

Sulle dieci serie il confronto copre **38 coppie, 4.560 statistiche, 1.520 conteggi e 760 coefficienti**. Abbiamo verificato 80 file XISF distinti. Di questi, 76 partecipano alle coppie. Per ciascuna serie dalla 06 alla 09 un ingresso rimane fuori dalle coppie. Il record `f06R15Extension` mantiene l’estensione separata dal controllo sulle 33 coppie. ARB e RQ hanno approvato la pubblicazione diagnostica. Rimangono da qualificare la calibrazione su dati indipendenti e il pilota Eagle.

### Riproduzione nel software BKL-051

La funzione `adjacent_difference` in `tools/scientific_transients/adjacent_difference.py` accetta due sequenze di byte UInt16 little-endian senza intestazione, larghezza, altezza e rettangolo opzionale. Restituisce prima i dati orizzontali e poi quelli verticali. Il campo `pairs` conta le adiacenze valide all’interno del rettangolo. La proprietà `correlation` restituisce `None` con meno di due adiacenze o dispersione nulla a uno dei due estremi.

Sulle 38 coppie, i numeri di adiacenze coincidono in tutti i 760 confronti con il calcolo di riferimento. Lo scarto assoluto massimo sul coefficiente è circa 5,42 × 10⁻²⁰. I due percorsi condividono il lettore XISF. Il controllo riguarda il calcolo sui pixel decodificati. Il record `f06AdjacentParity` identifica il codice e il risultato archiviati. Il modulo pubblicato differisce dalla copia del collaudo solo per il terminatore di riga finale.

### BKL-046 · Interruzione dell’iscrizione Orion

La replica ha classificato dieci stati sintetici. Otto richiedono ispezione. Uno indica la possibilità di ricostruire la sola parte pubblica e uno richiede la verifica delle prove. Quattro anomalie aggiuntive, con processi simulati ancora attivi o rapporto alterato, hanno richiesto ispezione. La classificazione ha lasciato invariato l’inventario. Nessuna chiave generata e nessun servizio avviato. Restano da qualificare la custodia reale, l’archivio indipendente delle impronte e il recupero dopo la scadenza dell’attesa. Il record `orionRecoveryClassification` identifica l’archivio.

ARB e RQ hanno approvato la pubblicazione diagnostica di entrambi i controlli. La validazione scientifica e la messa in produzione restano aperte.

### BKL-046 · Uscita dei processi Orion in replica

Su DSG-Shared un custode dedicato ha seguito tre gruppi di processi sintetici Windows. Il primo ha completato la sequenza entro il limite. Negli altri due il custode ha registrato il superamento del limite mentre era attivo il figlio diretto (266 ms) oppure il discendente dopo l’uscita del figlio (813 ms). Sono tempi di osservazione specifici della replica. In entrambi i casi il custode ha conservato la scadenza anche dopo l’uscita con codice zero del figlio. Alla fine di ogni prova nel gruppo restava solo il custode.

La prima versione assumeva un numero fisso di membri e ha fallito. La terza ha identificato due processi di console aggiuntivi. Nella quarta rimane senza identificazione un membro del primo campione scaduto con figlio attivo. Gli elenchi nei due riscontri di scadenza coincidono con quelli riportati dai rispettivi rapporti finali. La prova non copre il blocco permanente, la perdita del custode o l’iscrizione reale. Il record `orionObserverTree` conserva il riferimento alle prove revisionate da ARB e RQ.

## 22 dicembre · Rilascio ordinario della serie 01g4

**BKL-051.** R4 ha ammesso la prova alle 09:05:15 UTC e ha registrato il rilascio alle 09:22:02 UTC. Dopo la verifica della console e della schermata, PixInsight si è chiuso con codice zero. Il supervisore ha osservato l’uscita del processo originale. La ricevuta del registro coincide con la copia della prova.

Sui dieci flat Blu di M51, le misure delle cinque coppie e i valori delle mappe di media e varianza coincidono con la precedente elaborazione degli stessi dati. Il confronto con il riferimento numerico ha verificato 600 statistiche in 50 regioni e 200 conteggi agli estremi. Lo scarto massimo sulle statistiche è 5,42 × 10⁻²⁰ circa. La ripetizione misura la riproducibilità del calcolo. Per qualificare la calibrazione occorrono ancora osservazioni indipendenti e la verifica dei criteri scientifici.

ARB e RQ hanno approvato la pubblicazione diagnostica. Il registro collega 17 risultati descrittivi a nove rilasci ordinari e otto disposizioni storiche. Le serie 00–03 e 05–09 hanno ora almeno un rilascio ordinario ciascuna, per 33 coppie complessive. Il conteggio esclude la 04 su R15 e i tentativi senza risultato terminale. Le 305 copie indicizzate coincidono con le impronte attese. Resta da attestare la completezza della selezione. Il record `nativeSeries01g4` identifica i due archivi di evidenze e controlli. I dati precedenti sulla preparazione restano storici.

**BKL-046.** In replica Orion ha verificato la richiesta PowerShell 7 confrontando il codice di uscita del processo originale con il valore previsto per la richiesta, l’identità dell’osservatore, il PID e l’ora di creazione. Il record `orionElevationReplica` conserva la sintesi. La prova non installa servizi e non qualifica la produzione.

## 22 dicembre · TC4 e Vesta su cinque sequenze LCO

**Esito delle due notti di verifica.** Per ciascuna visita abbiamo selezionato dieci pose, stimato il moto sulle prime sei e richiesto un unico riscontro entro 2″ e uno scarto dalle effemeridi JPL entro 3″ su ciascuna delle ultime quattro. Nessuna delle due visite supera il criterio. Le previsioni sono state salvate prima di interrogare JPL. Il programma di valutazione vettoriale non figurava nell’elenco iniziale delle impronte. Il confronto con il calcolo scalare della seconda notte resta aperto. ARB e RQ hanno approvato la pubblicazione esplorativa con queste riserve.

Il 7 ottobre 2017 (1294345) non emerge alcun percorso. L’8 ottobre (1294985) restano 7.720 percorsi, contro 7.804 permutando le pose intermedie. Il modello lineare trova quattro associazioni univoche per 34 percorsi e quello quadratico per 23. Il controllo permutato ne trova rispettivamente 19 e 22. Nessuno di questi percorsi soddisfa anche il requisito JPL. Per il bersaglio entrambi i modelli concordano con JPL ma trovano solo tre riscontri su quattro.

**Ottava posa, 7171375.** Il massimo entro 2″ dalla posizione JPL è a 0,537″ e vale 7,929σ dopo il filtraggio. Nelle finestre di 13 × 13 pixel centrate sul bersaglio e sul massimo non risultano maschere o saturazione. Cercando a posteriori un picco tra 7σ esclusi e 8σ inclusi nella sola posa mancante, il modello lineare ne trova 6 su 199 ipotesi e il quadratico 11 su 217. Anche il controllo permutato ne trova 4 su 226 e 6 su 212. Le ipotesi possono condividere picchi. La soglia rimane 8σ.

**Confronto retrospettivo.** Nella visita 1297641 TC4 percorre 562,59″ tra prima e sesta posa. Dopo aver osservato il limite di 90″ abbiamo esteso la ricerca a 900″. La previsione lineare sul bersaglio recupera una posa su quattro, quella quadratica quattro con errore massimo di 1,154″. La concentrazione del segnale è bassa anche per una pista discordante. Per Vesta, tutte le dieci immagini della richiesta 3862261 hanno WCSERR pari a 4. In 3897270 lo spostamento di 0,359″ è inferiore al minimo di 8″. Nessuna modifica alle soglie di produzione.

## 22 dicembre · Posizione sul sensore e concentrazione del segnale

**BKL-051, R08.** In 67 immagini di sette sequenze, 24 dei 31 percorsi restano sullo stesso pixel del piano scientifico SCI. Per sette percorsi manca una sezione del sensore identificabile, quindi la misura sulle coordinate del sensore riguarda 24 percorsi, di cui 18 fissi. Una soglia di due pixel sul diametro nelle prime sei pose segnalerebbe 21 dei 24, comprese due tracce compatibili con le effemeridi. La [PR #986](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/986) restituisce il diametro al quadrato sulle prime sei pose e sul percorso completo. Il chiamante verifica ordine temporale, geometria e unicità del percorso. Superati 49 test locali di moto e sei controlli CI.

Per ciascun picco misuriamo la frazione del segnale positivo contenuta nel pixel più luminoso dopo sottrazione del fondo locale, in una finestra di 13 × 13 pixel. Su 25 percorsi la mediana delle prime sei pose supera 0,15 e le previsioni discordano dal bersaglio JPL. Gli altri sei concordano entro 3″ in tutte le pose successive. La categoria di concentrazione resta invariata nelle pose successive. I dati sono già stati studiati e la discordanza con il bersaglio non dimostra un artefatto. Nessun candidato viene eliminato automaticamente.

**BKL-051, F06.** Il preparatore riutilizza le ricevute verificate in memoria e le confronta prima della scrittura. La ricostruzione delle impronte del piano e di CURRENT dagli ingressi della 06g4 coincide con i file storici. Il verificatore delle firme è condiviso. ARB e RQ hanno approvato la diagnostica offline. Questa verifica precede le quattro firme operative e la successiva ammissione 01g4.

## 22 dicembre · Associazioni e scelta della traslazione

**BKL-051.** Le PR [#982](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/982) e [#983](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/983) separano la previsione sulle prime sei pose dalla ricerca nelle successive. Su sette sequenze, per ciascuna delle 102 previsioni di 31 tracce si trova un solo picco entro 2″. Il confronto indipendente delle distanze sferiche restituisce gli stessi candidati. Anche le sei tracce estranee a TC4 trovano riscontro. Per identificare l’oggetto serve ancora il confronto con le effemeridi. I 47 test del modulo e delle funzioni di moto coprono anche assenze e ambiguità.

**BKL-046.** In NGC 1850 abbiamo escluso a turno una coppia di picchi dalla stima e minimizzato il residuo mediano sul lato di addestramento. Su 11 suddivisioni valutabili delle 20 esaminate, il selettore sceglie sei volte la traslazione mediana, quattro la media e una volta lascia invariata la posizione. Sul lato opposto si osservano nove miglioramenti, un peggioramento e un risultato invariato rispetto alla posizione iniziale. Il vantaggio sommato rispetto alla traslazione mediana fissa passa da +0,195708 pixel a −0,019135 escludendo le visite 9–10. Le suddivisioni si sovrappongono e il confronto è retrospettivo.

ARB e RQ hanno approvato la pubblicazione esplorativa. Restano aperte la verifica su dati indipendenti e la validazione nativa.

## 22 dicembre · BKL-051 e ricerca di asteroidi

**Il moto apparente e la persistenza non bastano a identificare un asteroide.** Per ciascuna visita abbiamo cercato tracce fra tutti i picchi delle prime sei immagini LCO. Abbiamo usato le posizioni topocentriche ICRF di JPL Horizons solo dopo aver salvato le previsioni. Una traccia richiede uno spostamento iniziale fra 8″ e 90″, un unico picco entro 2″ per ogni posa intermedia e residui massimi di 2″ dopo la stima del moto uniforme. Nelle pose successive abbiamo cercato un solo picco entro 2″ e confrontato separatamente ogni previsione con JPL entro 3″.

| Bersaglio e campione | Risultato |
| --- | --- |
| Apophis, due visite kb84 già studiate | Da 4.162 coppie iniziali emergono due tracce. Tutte le otto previsioni successive hanno un riscontro univoco e distano meno di 0,70″ da JPL. |
| Apophis, tre visite kb98, kb81 e fs01 | Delle 9.077 coppie iniziali, 22 producono tracce con riscontro univoco nelle tre pose successive. Solo tre concordano con JPL. Delle altre 19, 18 restano sullo stesso pixel del sensore. |
| 1998 OR2, richiesta LCO 2115475 | Una traccia. Le quattro previsioni successive concordano con JPL entro 0,14″. |
| 2012 TC4, richiesta LCO 1296706 | Nessuna delle sei tracce persistenti concorda con JPL. Solo due immagini su dieci mostrano un picco selezionato entro 1″ dalla posizione prevista. |

Per misurare la concentrazione abbiamo diviso il massimo segnale positivo per la somma dei segnali positivi in un ritaglio di 13 × 13 pixel dopo sottrazione del fondo locale. Nelle tre visite di trasferimento di Apophis, le mediane delle prime sei pose e delle ultime tre sono entrambe entro 0,15 solo per le tre tracce compatibili con JPL. Anche OR2 resta sotto la soglia e le sei tracce discordanti di TC4 la superano. Il campione è selezionato. Nessuna esclusione automatica.

### 2012 TC4 nelle immagini combinate

Conoscendo già il comportamento del bersaglio sul sensore, abbiamo eseguito una ricerca retrospettiva su tutto il campo. Abbiamo calcolato due immagini mediane nelle coordinate del sensore, una dalle prime sei pose e una dalle ultime quattro. Tra 101 e 124 picchi abbiamo trovato una sola coppia con concentrazione entro 0,15 e abbinamento univoco reciproco entro due pixel. I due centroidi, proiettati con la soluzione astrometrica di ciascuna esposizione, distano da 0,74″ a 1,65″ da JPL. Le dieci distanze condividono due misure. Spostando il secondo elenco di 35 pixel nei quattro versi degli assi si ottengono rispettivamente 1, 0, 0 e 0 coincidenze. Il risultato non misura il tasso di falsi positivi.

### Controlli F06 dopo il rilascio

Per 09g3 l’indice vincolato dalla firma del supervisore ha permesso di confrontare 211 file con le copie conservate, incluse le mappe di media e varianza. Le impronte coincidono. La completezza della selezione resta senza attestazione. Sullo storico dei dieci flat Blu M51, 200 conteggi confermano l’assenza di pixel ai codici 0 e 65535. Questo controllo non dimostra linearità o assenza di saturazione fisica. La ripetizione 01g4 richiede le firme operative e una nuova ammissione R4.

ARB e RQ hanno approvato la pubblicazione diagnostica. Il record motionTransferAndF06 contiene le impronte degli archivi. Restano aperte la validazione scientifica e la qualifica di produzione.

## 22 dicembre · BKL-051 e custodia delle evidenze grafiche

Per preparare la ripetizione 01g4 dei flat Blu di M51 abbiamo usato sei copie locali della 09g3. PowerShell ha mantenuto aperti in lettura la richiesta, la schermata, la console, i due record che identificano la finestra e la console e l’indice delle evidenze. Durante la custodia Windows ha impedito a PowerShell e a un processo Node separato di aprire ciascun file in scrittura o rinominarlo. I 24 tentativi sono falliti. Dopo la chiusura degli handle tutti e sei i file hanno consentito la riapertura esclusiva in scrittura.

Il controllo ha riprodotto l’impronta dell’ispezione 09g3 con l’orologio simulato e la ricevuta di acquisizione al posto del record attivo storico. Ha respinto nove variazioni dell’impronta. Il record `visualCustody01g4` identifica l’archivio della replica. Restano da verificare la custodia fino alla pubblicazione e la scadenza in tempo reale. La 01g4 attende le firme operative e una nuova ammissione R4. Nessuna decisione pubblicata in replica.

## 22 dicembre · BKL-046 e registrazione di NGC 1850

**Il cambio del picco più vicino non spiega i due peggioramenti osservati.** Abbiamo stimato la traslazione su una metà del campo e misurato sull’altra la distanza dal picco più vicino in entrambi i versi. Abbiamo poi ripetuto il calcolo mantenendo gli abbinamenti precedenti alla traslazione. La misura è la media delle due distanze mediane in pixel.

In 11 delle 20 suddivisioni c’erano abbastanza picchi per il confronto. Dei 651 abbinamenti direzionali, sei sono cambiati in quattro suddivisioni. Lo scarto massimo fra le due misure è stato di 0,0236 pixel. Entrambi i metodi indicano nove miglioramenti e due peggioramenti. Le altre nove suddivisioni restano senza esito.

ARB e RQ hanno approvato la pubblicazione esplorativa. Le suddivisioni condividono dati e gli abbinamenti geometrici non identificano fisicamente le stelle. Questa analisi a posteriori non autorizza una correzione globale. Il record ngc1850FixedNeighbors identifica dati e codice della replica.

## 21 dicembre · Verifiche su immagini scientifiche

### BKL-051 · Trasferimento dei flat alle immagini M27

**La scelta del flat dipende dalla misura usata.** Sulle 32 esposizioni M27 da 600 s della cartella del 1° settembre (31 agosto e 1° settembre UTC), il fondo è più uniforme con marzo in tutti e quattro i gruppi. La ripetibilità dei flussi nel rosso dà un risultato diverso. Non abbiamo selezionato un riferimento per la produzione.

Abbiamo verificato l’impronta di ogni XISF e separato le immagini per filtro e lato della montatura. A ciascuna posa abbiamo sottratto la mediana di dieci bias di ottobre. Per ogni filtro abbiamo confrontato questa base con due correzioni ottenute dai primi cinque flat per nome di file di marzo e settembre, normalizzati dopo la sottrazione del bias. Nessuna sottrazione del dark. La tabella riporta la mediana fra pose della dispersione spaziale del fondo, in percentuale. Per ogni posa abbiamo misurato lo scarto assoluto relativo delle mediane dei riquadri di 128 × 128 pixel dalla loro mediana, escludendo i centri entro 450 pixel dal centro del sensore.

| Filtro e lato | Pose | Solo bias | Marzo | Settembre |
|---|---:|---:|---:|---:|
| Blu Est | 8 | 2,702% | 0,790% | 0,861% |
| Blu Ovest | 4 | 3,015% | 1,036% | 1,222% |
| Verde Est | 10 | 2,713% | 0,389% | 0,537% |
| Rosso Est | 10 | 2,668% | 0,558% | 0,597% |

Anche il 95° percentile favorisce marzo. Gradienti e nebulosità possono influenzare il fondo. Il confronto sui flat grezzi della sezione successiva misura invece la capacità di correggere altri flat.

La prima registrazione privilegiava spesso massimi stazionari sul sensore ed è stata scartata. La revisione post hoc richiede picchi estesi su più pixel e stima la traslazione dai voti di tutte le coppie entro 300 pixel per asse. Abbiamo usato aperture di raggio 8 pixel, fondo locale a 11–15 pixel e normalizzazione per la variazione mediana del flusso rispetto alla prima posa. La tabella riporta la mediana fra picchi della deviazione assoluta mediana temporale relativa.

| Gruppo | Picchi comuni | Solo bias | Marzo | Settembre |
|---|---:|---:|---:|---:|
| Verde Est | 49 | 1,007% | 0,844% | 0,925% |
| Rosso Est | 58 | 1,178% | 1,070% | 1,042% |

Nel rosso settembre ha la mediana minore, ma migliora solo 27 picchi su 58 rispetto a marzo. Nel blu Est due pose restano prive di picchi idonei. Nel blu Ovest i tre picchi comuni sono sotto il minimo di dieci. Entrambi i gruppi restano senza confronto fotometrico temporale.

**Verifica spaziale post hoc.** Abbiamo suddiviso la prima posa in celle di 256 pixel, assegnate a quattro gruppi alternati. Ogni volta abbiamo escluso un gruppo dalla stima e cercato corrispondenze reciproche entro 2 pixel sui punti esclusi. Le opportunità comprendono anche le prove fallite. Il residuo riguarda solo gli abbinamenti riusciti.

| Gruppo | Prove riuscite | Corrispondenze / opportunità | Residuo mediano in pixel |
|---|---:|---:|---:|
| Blu Est | 20/28 | 1.151/2.170 | 1,000 |
| Blu Ovest | 12/12 | 145/633 | 1,118 |
| Verde Est | 36/36 | 2.263/4.707 | 1,000 |
| Rosso Est | 36/36 | 4.003/7.668 | 1,000 |

Spostando la soluzione di 30 pixel nei due versi di ciascun asse si ottengono da 0 a 16 corrispondenze per gruppo e direzione. La separazione riguarda solo il riferimento. Le rilevazioni bersaglio sono condivise e i controlli usano quelle rimaste dopo la stima. Le identità stellari e la soluzione astrometrica indipendente restano da verificare.

### BKL-051 · Sensibilità R07 al profilo delle sorgenti

Sulle terne LCO di M31 e M101 abbiamo mantenuto fissi i pixel di fondo, i cataloghi, le maschere, le posizioni e i sorteggi dei fotoni. Dei 324 siti per campo, 108 sono vuoti, 108 costanti e 108 simulano una nuova sorgente, con 36 siti per livello di 8.000, 10.000 e 12.000 conteggi equivalenti sul riferimento. Per il profilo empirico abbiamo combinato da 9 a 25 immagini stellari per esposizione. Il controllo post hoc applica a una gaussiana le stesse interpolazioni del profilo empirico.

| Campo e raggio di associazione | Gaussiana diretta | Gaussiana ricampionata | Empirico |
|---|---:|---:|---:|
| M31, 0,5″, 1″, 2″ e 3″ | 57 | 55 | 63 |
| M101, 0,5″ | 65 | 56 | 43 |
| M101, 1″, 2″ e 3″ | 67 | 58 | 45 |

Sono conteggi su 108 siti nuovi a ciascun raggio. Entrambe le rilevazioni devono cadere entro 1,5″ dal sito. Nessun recupero nei controlli vuoti o costanti. Le aggiunte hanno interessato anche pixel invalidi in cinque siti di M31 e due di M101, senza recuperi in quei siti. A 1″ in M101 la perdita netta di nove recuperi per la gaussiana ricampionata non identifica una quota causale della perdita di 22 con il profilo empirico. La tabella descrive la prima simulazione.

**Ripetibilità.** Variando solo il seme dei fotoni in tre repliche aggiuntive, a 1″, 2″ e 3″ i recuperi nelle quattro simulazioni sono 56–58, 54–56 e 59–63 per M31 e 67–71, 58–62 e 45–48 per M101, nello stesso ordine della tabella. A 0,5″ gli intervalli restano invariati per M31 e diventano 65–71, 56–61 e 43–46 per M101. Nessuna corrispondenza nei controlli vuoti o costanti. I campi, le posizioni e il rumore di fondo sono condivisi. Gli intervalli descrivono queste simulazioni e non stimano la sensibilità su nuove osservazioni. Servono verifiche su altre pose prima di fissare una soglia.

### BKL-046 · Direzione della traslazione in NGC 1850

Abbiamo mantenuto fissa la lunghezza della traslazione stimata e confrontato la direzione originale con 23 alternative a passi di 15°. La misura è la media delle mediane delle distanze al picco più vicino nei due versi. Su 20 casi, nove hanno dati insufficienti. Fra gli undici valutabili, nove migliorano rispetto alla soluzione senza traslazione e sei superano tutte le alternative. L’inversione di 180° migliora un solo caso. Per le visite 1–2 e 5–6 tutte le otto direzioni originali migliorano e tutte le inversioni peggiorano. Le due regressioni con la traslazione originale sono X negativa per 7–8 e Y positiva per 9–10. Questa verifica post hoc non seleziona un angolo né autorizza una correzione globale.

Le revisioni ARB e RQ riguardano la pubblicazione esplorativa. Il file di conoscenza riporta le impronte delle evidenze. Restano aperte la validazione scientifica e la messa in produzione.

## 21 dicembre · Quali flat utilizzare per settembre?

Nel campione 695A-M, a parità di quattro flat per riferimento, settembre ha dato residui inferiori in blu, verde e rosso. **Il numero di immagini cambia la scelta apparente del riferimento**. Con dieci flat di marzo contro quattro di settembre, marzo prevale in verde e rosso. Il blu continua a favorire settembre.

Per ogni filtro abbiamo diviso ciascuno dei cinque flat di settembre per un riferimento costruito con gli altri quattro oppure con flat di marzo. Ogni fotogramma è normalizzato sulla propria mediana a piena risoluzione. Il riferimento è la mediana per pixel. Dopo aver normalizzato il rapporto sulla sua mediana, misuriamo la mediana e il 95° percentile degli scarti assoluti da uno.

| Riferimento di marzo | Blu | Verde | Rosso |
| --- | --- | --- | --- |
| Tutti e dieci, immagine intera e due griglie | Settembre | Marzo | Marzo |
| Quattro su dieci, tutte le 210 combinazioni su due griglie | Settembre | Settembre | Settembre |

La tabella indica il riferimento con residui minori per entrambe le metriche e tutti i bersagli. Le griglie campionano righe e colonne ogni otto pixel dagli indici 4 e 0. I 12.600 confronti bilanciati condividono fotogrammi. Questa verifica esplorativa su flat grezzi, con esposizioni diverse e senza sottrazione di bias e dark, non dimostra un effetto causale dell’epoca. Prima di scegliere il riferimento occorre verificare la calibrazione su immagini scientifiche indipendenti.

### Sensibilità alla sottrazione del bias

Abbiamo ripetuto il confronto sulle due griglie sottraendo, prima della normalizzazione, la mediana per pixel di dieci bias da 1 ms acquisiti in ottobre con lo stesso guadagno e offset. Il riferimento preferito è rimasto invariato in tutti i 12.600 confronti bilanciati e nei 60 controlli con dieci flat di marzo. Un secondo calcolo ha verificato 180 valori, limitatamente alla prima e all’ultima combinazione e al controllo completo. Il bias comune proviene da un’altra epoca e può introdurre errori correlati. Manca ancora la sottrazione del dark.

### BKL-051 · Prova nativa 06g1

R4 ha ammesso la prova sui cinque flat blu di settembre. Le statistiche complessive includono cinque immagini e le differenze a coppie ne usano quattro. Il controllo numerico indipendente sui 5.944.320 pixel concorda entro 8 × 10⁻¹² ADU sulla media e 1,1 × 10⁻⁸ ADU² sulla varianza. Il supervisore si è fermato con F06_CONSOLE_CONTROL_COUNT. Dopo la chiusura controllata e la verifica delle uscite, la prenotazione è stata riconciliata sotto blocco con conservazione degli originali. Nessun rilascio ordinario. Occorre qualificare il riconoscimento della console prima di una nuova ammissione.

### BKL-046 · Stabilità della registrazione di NGC 1850

A picchi di verifica fissi abbiamo omesso due abbinamenti di stima alla volta, mantenendone almeno quattro. Sono valutabili 9 direzioni su 20. In 5.239 omissioni sovrapposte, otto direzioni delle visite 1–2 e 5–6 mantengono sempre il beneficio. Per le visite 9–10 nella direzione X negativa il segno cambia. L’analisi è post hoc e non giustifica una correzione globale.

## 20 dicembre · Chiusura ordinaria della serie 05g3

La 05g2 ha superato la finestra temporale del controllo visivo e ha richiesto il recupero straordinario. Nella 05g3 il supervisore ha acquisito la console della finestra originale. La verifica visiva ha confermato lo stato Ready senza immagini aperte né dialoghi. Dopo la chiusura ordinaria di PixInsight e l’uscita del processo padre con codice 0, R4 ha rilasciato la prenotazione bc20457f alle 21:32:03 UTC.

Le prove 05r3, 05g1, 05g2 e 05g3 hanno prodotto mappe identiche bit per bit e le stesse statistiche sulle cinque coppie. Per ciascuno dei 5.944.320 pixel dei dieci flat rossi M51 abbiamo calcolato la somma S e la somma dei quadrati Q in interi a 64 bit. Rispetto a S/10 e (10Q − S²)/90, gli scarti assoluti massimi delle mappe native riportate in unità del sensore sono 1,46 × 10⁻¹¹ ADU e 7,46 × 10⁻⁹ ADU² (limiti arrotondati per eccesso). Il confronto verifica il calcolo sugli stessi ingressi. Restano da validare la calibrazione su acquisizioni indipendenti e il suo effetto sulle rilevazioni.

## 19 dicembre · Ripetibilità della serie 05 e controllo della console

Le due esecuzioni sugli stessi dieci flat rossi hanno restituito valori identici nelle mappe di media e varianza. Abbiamo confrontato i dati numerici Float64 di 5.944.320 campioni per mappa, escludendo le intestazioni XISF. Coincidono anche i riferimenti agli ingressi e le statistiche di tutte e cinque le coppie. Il confronto misura la ripetibilità tecnica sui medesimi dati. La validazione scientifica resta aperta.

Il primo tentativo ha esaurito il tempo disponibile. Nel secondo il supervisore ha verificato le copie delle evidenze, ma Windows non esponeva alcun controllo della console tra i 96 elementi osservati. La schermata mostrava la scheda laterale chiusa. PixInsight è uscito con codice 0. Il registro conserva entrambi i tentativi come interruzioni, senza rilascio ordinario.

La variante 05g2 richiede a PixInsight di mostrare la console prima e dopo la chiamata di elaborazione. Dopo quattro firme operative e dieci scenari in replica, abbiamo installato e riletto 21 file sotto blocco R4. Il preflight è riuscito. Alla prossima ammissione occorre verificare sulla finestra originale che la console sia leggibile, che il supervisore completi la chiusura e che R4 registri il rilascio ordinario.

## 19 dicembre · Sensibilità della registrazione di NGC 1850

Abbiamo riesaminato due confronti in cui la traslazione peggiorava la distanza fra i picchi. Mantenendo fissi i picchi di verifica, abbiamo omesso a turno uno dei quattro abbinamenti usati per stimare la traslazione. Un beneficio positivo indica una riduzione della distanza, in pixel.

| Visite | Beneficio iniziale | Intervallo dopo le omissioni | Casi con miglioramento |
|---|---:|---:|---:|
| 7–8 | -0,756 | da -1,156 a -0,533 | 0/4 |
| 9–10 | -0,215 | da -0,089 a 0,328 | 2/4 |

Il peggioramento persiste per le visite 7–8. Per 9–10 la direzione dell’effetto dipende dagli abbinamenti impiegati. Queste omissioni condividono dati e riguardano due casi selezionati a posteriori. Manteniamo la correzione globale disattivata. ARB e RQ hanno approvato la pubblicazione descrittiva dei due confronti.

## Aggiornamento del 19 dicembre · Prove native e controlli indipendenti

| Prova F06 | Esito tecnico | Limite |
|---|---|---|
| Serie 03, dieci flat Hα da 27,33 s | Uscita ordinaria e rilascio R4 alle 13:54:47 UTC. Archivio di 656 file verificato. | Il confronto numerico supera le verifiche tecniche. La validazione scientifica resta aperta. |
| Serie 05, dieci flat rossi da 15 s | R4 ha ammesso la prova alle 15:15:58 UTC. La richiesta TICK è scaduta dopo 20 minuti. Il processo Python ha poi esaurito i 45 minuti complessivi. | Primo tentativo riconciliato come interrotto. Il secondo si è fermato alla verifica della console. |

Per ciascuna serie il confronto offline ha verificato 11.888.640 valori di media e varianza e 800 misure su cinque coppie. Per la serie 05 abbiamo riletto 193 file preliminari, confrontato le misure con gli eventi acquisiti e verificato che il confronto respinga una media alterata. Gli errori assoluti massimi sono 2,23 × 10⁻¹⁶ per la media e 1,74 × 10⁻¹⁸ per la varianza, arrotondati per eccesso. ARB e RQ ammettono l’uso diagnostico. Entrambe le prenotazioni sono state riconciliate sotto blocco R4. La prossima prova richiede una nuova ammissione. I flat sono distinti dalle 44 esposizioni scientifiche M51 ancora da importare.

**BKL-046 · NGC 1850.** Abbiamo mantenuto il raggio di 3 pixel per stimare la traslazione ed eliminato quel filtro nella verifica sul lato opposto. Delle 20 direzioni, 11 sono valutabili. La distanza simmetrica fra picchi si riduce in 9 e aumenta in 2. Tutti gli otto confronti delle visite 1–2 e 5–6 migliorano. Le due regressioni sconsigliano di applicare la traslazione a tutte le visite. ARB e RQ hanno revisionato questo controllo geometrico. Identità delle sorgenti e precisione astrometrica assoluta restano da verificare.

## BKL-051 · Dal blocco R14 al rilascio R15

R14 ha verificato le copie dopo circa 958 secondi. Il launcher aveva già interrotto l’attesa a 720 secondi. Dopo la chiusura controllata, R4 ha conservato una disposizione storica. R15 ha portato a 1.200 secondi la sola attesa di RETAIN, mantenendo un avvio e il limite complessivo di 2.700 secondi. Nove scenari simulati hanno verificato il comportamento ai limiti e il divieto di ripetizione automatica.

Dopo le revisioni ARB e RQ, l’emissione delle quattro ricevute e la verifica dei 21 file installati, R4 ha ammesso il ciclo alle 00.08.28 del 18 dicembre, ora italiana. Il supervisore ha acquisito la console e la finestra originale. La verifica visiva e la chiusura hanno ricevute distinte. Il processo originale e il padre sono usciti con codice zero. R4 ha registrato il rilascio alle 00.40.26. La durata di circa 32 minuti comprende un solo gruppo di flat. Il mantenimento del focus del desktop non è dimostrato.

| Verifica | Esito |
|---|---|
| Gruppo CAL-SERIES-04 | 10 flat QHY695A, 5 coppie, 9 regioni e fotogramma intero |
| Confronto delle statistiche spaziali | 800 valori e 5 impronte dei riferimenti riprodotti |
| Media e varianza campionaria | 5.944.320 pixel per mappa, 11.888.640 valori totali |
| Massimo rapporto fra errore e tolleranza | 0,005988 per la media e 0,0003265 per la varianza |
| Conservazione | 656 elementi verificati nello ZIP e seconda copia su storage fisico |

Le tolleranze quantificano errori numerici. Il controllo originale documenta i blocchi sulle sorgenti. Il ricalcolo successivo ha usato gli stessi dati senza ricostruire quei blocchi. Restano false sia `measurementAccepted` sia `scientificAcceptance`. Le ripetizioni sugli stessi flat non aumentano la numerosità osservativa.

Il 18 dicembre alle 08:42 CET il volume di uscita della VM aveva 11,33 GiB liberi, rispetto ai 3,07 GiB della rilevazione precedente. Sul volume locale del registro R4 rimanevano 4,30 MiB. Prima di ogni nuova prova occorre verificare lo spazio per le evidenze e il rilascio della prenotazione. Servono ancora gain fisico, rumore di lettura, controlli indipendenti e validazione strumentale. Seguono allineamento e sottrazione fra epoche, verifica astrometrica, associazione delle tracce, sensibilità e falsi positivi e negativi. Restano applicabili i criteri S1–S5.

## BKL-046 · Sensibilità temporale TESS

Per ciascuno dei quattro modelli sono stati esclusi blocchi contigui di 1, 3, 5, 7 e 11 cadenze fra le 22 tardive. I 352 casi si sovrappongono. Si mantengono fissi il modello della risposta strumentale, i pesi, il riferimento e la mediana delle altre cadenze. Nessuna esclusione cambia il segno entro lo stesso modello, ma i modelli concordano solo in parte. Il risultato non consente di attribuire la variazione alla sorgente. Restano da quantificare la dipendenza dal modello, le incertezze e i controlli reali, insieme alla qualifica MARS e alle sette famiglie scientifiche.

## Pianificazione e tracciabilità

La priorità resta BKL-051. Le stime indicative sono 10–18 giorni lavorativi di attività per BKL-051 e 20–35 per BKL-046 in parallelo, con capacità adeguata e dati disponibili. Sono escluse le attese per strumentazione e interventi amministrativi. Una sola durata tecnica non consente di fissare la data di rilascio o di aumentare la percentuale di accettazione scientifica.

- SHA-256 del manifest CURRENT R15 `27e4abf32151d3b59068ec2e6bf2d7e8ab21e8a3a289118e80001b79f10abcd2`
- SHA-256 dello ZIP R15 `87844bab00b3fcc94b9ef43588b3aa5db6cdd3c6d3ae5aeadf954a185977baac`
- SHA-256 della sintesi TESS `1a3216ec5e031b340be3b43f1d7c297094b99b0f7e7e1aba3bc783b2c2ca0d58`

## BKL-051 · Nove serie preparate offline

La serie 04 resta la sola del gruppo con ciclo tecnico R15 completato. Per le serie 00–03 e 05–09 sono pronti i riferimenti numerici e i manifest candidati. La prossima prova riguarda i dieci fotogrammi di bias della serie 00.

In replica, dopo ciascuna delle otto interruzioni simulate, il ripristino ha recuperato tutti i 21 file. La replica con permessi protetti ha superato il collaudo. Abbiamo verificato 36 ricevute operative ARB e RQ per nove serie, con due revisioni del pacchetto comune e due del launcher F06 per serie. Il manifest installato riguarda la sola CAL-SERIES-00. Ogni prova nativa richiede una propria ammissione R4.

## BKL-046 · Sensibilità del segnale TESS

Nel modello 9×9 il contrasto passa da +55,12 a −22,03 elettroni al secondo al variare della regolarizzazione. Abbiamo confrontato il target con sei sorgenti vicine in 38 finestre temporali disgiunte per modello. Nei quattro modelli il contrasto assoluto del target nella finestra di controllo eguaglia o supera quello osservato nel periodo finale in 17, 11, 4 e 10 finestre rispettivamente.

Le finestre possono essere correlate. Questi conteggi sono descrittivi e non forniscono probabilità di falso allarme. La correlazione assoluta con un vicino raggiunge 0,963. Il contributo stimato dei vicini resta inferiore al contrasto osservato, ma dipende dalle ampiezze stimate. L'attribuzione della variabilità alla sorgente rimane aperta.

## BKL-051 · Serie 00 e controlli prima della prova

Il registro R4 e CURRENT.json concordano. Il launcher ha verificato 23 file e rilevato la sessione dei servizi. Il supervisore ha superato 2 casi positivi e 48 rifiuti previsti in Python, oltre a 9 test Node. Queste prove hanno usato dati di laboratorio. Al momento dell’installazione il mandato Owner era ancora da emettere. Prima di avviare i dieci bias occorre verificare il mandato e il collegamento al supervisore, controllare lo spazio disponibile e ottenere una nuova ammissione R4.

Le 9 coppie che comprendono CAL-074 mostrano escursioni spaziali fra 11,22 e 13,56 DN. Per le altre 36 coppie l’intervallo è 0,29–2,67 DN. Conserviamo tutti i fotogrammi per verificare la causa prima di stimare il rumore di lettura.

I metadati storici M51 L-Pro raggruppano 44 esposizioni in due blocchi da 17 e 27. Servono ancora i pixel originali, una soluzione astrometrica e una verifica di indipendenza prima di confrontare le epoche.

## BKL-046 · Sensibilità congiunta di PSF e fondo in 30 Doradus

Sulle mappe MUSE abbiamo incrociato tre quantili di addestramento della PSF (0,25, 0,50 e 0,75) con tre anelli di fondo (1,2–1,8, 1,4–2,0 e 1,6–2,2 secondi d’arco). Delle 396 righe, 42 controlli hanno dati utilizzabili in tutte e nove le combinazioni. Il segno della variazione cambia per 20 controlli con raggio di 0,4 secondi d’arco e per 19 con raggio di 0,6. Con il metodo common, 17 controlli cambiano segno a entrambi i raggi, 3 solo a 0,4 e 2 solo a 0,6. I restanti 20 mantengono il segno. Il conteggio distingue origine delle coordinate e indici della sorgente, quindi più controlli possono riferirsi alla stessa sorgente. L’escursione mediana è rispettivamente 0,0158 e 0,0120 magnitudini.

Questa sensibilità alle scelte di elaborazione limita l’attribuzione della variabilità. Occorre stimare l’incertezza con controlli indipendenti. Nessun criterio scientifico aggiuntivo è stato chiuso. Le stime di lavoro restano invariate finché manca una misura dei tempi sulle nuove serie. L’attesa del consenso Windows è separata dai giorni di lavoro.

## BKL-051 · Controlli spaziali su bias e flat

Il confronto fra i bordi superiore e inferiore conferma una differenza sistematica nelle nove coppie in cui CAL-074 compare come primo fotogramma. Sottraendo il secondo fotogramma dal primo e confrontando le mediane sui due bordi, tutti i 144 contrasti sono fra 11 e 14 DN. Nelle altre 36 coppie il valore assoluto è al massimo 3 DN. Abbiamo verificato 720 contrasti. Le coppie condividono fotogrammi.

Nelle cinque coppie previste dal piano, la quota della variabilità spaziale fra nove fasce orizzontali è pari al 2,35% per CAL-074 e CAL-075. Nelle altre quattro rimane sotto lo 0,03%. Conserviamo tutti i fotogrammi. La causa resta aperta.

Su 33 coppie flat, un modello ricavato dagli altri fotogrammi della stessa serie riduce l’errore quadratico medio delle medie locali rispetto alla media di addestramento in 21 coppie con partizione a scacchiera e in 23 con divisione sinistra/destra. Il miglioramento ricorre in entrambe le partizioni per 21 coppie. In due casi cambia il segno del vantaggio. Le regioni sono correlate e il confronto non determina il guadagno fisico o il rumore di lettura.

La rilettura dell’archivio R15 ha confermato 656 corrispondenze su 656, compresi i tre record canonici R4. La verifica riguarda la prova precedente. La serie 00 ha ottenuto una prima ammissione, poi riconciliata.

## BKL-046 · Incertezza sull’origine delle coordinate

Abbiamo raggruppato i controlli per indice della sorgente e coppia di visite. Dei 22 abbinamenti, uno ha copertura insufficiente. Con PSF comune, 16 dei 21 abbinamenti completi presentano variazioni di entrambi i segni fra le due origini, i due raggi e le nove combinazioni di PSF e fondo. Variando solo l’origine a parità delle altre scelte, lo scarto massimo è 0,03714 magnitudini. Le due origini descrivono gli stessi dati. Prima di classificare la variabilità occorre misurare gli errori su controlli indipendenti.

Questi controlli non chiudono ulteriori criteri di accettazione. Percentuali e stime residue restano invariate.

## BKL-051 · Ripetibilità del segnale nei bias

Per ogni differenza fra due bias abbiamo diviso la varianza campionaria delle somme su blocchi di 16 × 16 pixel per 256 volte la varianza campionaria dei pixel coperti. Abbiamo spostato la griglia di 0–15 pixel su ciascun asse e ricalcolato il denominatore per ogni posizione.

| Coppie | Numero | Intervallo del rapporto su 256 posizioni |
| --- | ---: | ---: |
| Con CAL-074 | 9 | 4,582–7,715 |
| Senza CAL-074 | 36 | 0,715–1,061 |

Due implementazioni concordano su 11.520 rapporti. Le griglie e le coppie riutilizzano gli stessi pixel. Anche limitando il confronto ai sei bias con la stessa temperatura CCD registrata, i rapporti rimangono separati. CAL-074 è il primo dei dieci per data di acquisizione. Non conosciamo il momento di accensione della camera.

Nel campione storico di 3.118 intestazioni abbiamo identificato 18 record bias della camera, con 15 intestazioni distinte. Dodici presentano impostazioni diverse. Le altre tre coincidono con intestazioni già note. Le dieci copie locali corrispondono byte per byte ai bias esistenti. La verifica non copre i file fuori campione. Per valutare la ripetibilità serve una seconda sequenza indipendente con impostazioni corrispondenti e ordine di acquisizione documentato. Non abbiamo escluso fotogrammi o applicato correzioni.

Il riferimento numerico offline comprende 38 coppie e dieci aree per coppia. Sugli eventi PixInsight archiviati della sola serie 04, tutti gli 800 valori rientrano nella tolleranza. Il verificatore ha respinto 22 alterazioni per il motivo previsto. La serie 00 richiede un nuovo mandato Owner e una nuova ammissione R4.

## BKL-046 · Variazione di un solo fattore in 30 Doradus

Per ogni abbinamento con copertura completa abbiamo mantenuto fisse tre scelte e variato la quarta, usando il metodo a PSF comune. La tabella conta gli abbinamenti in cui il segno cambia almeno una volta.

| Fattore variato | Abbinamenti su 21 | Inversioni sul totale dei confronti |
| --- | ---: | ---: |
| Origine delle coordinate | 16 | 85 su 378 |
| Quantile di addestramento della PSF | 16 | 184 su 756 |
| Anello di fondo | 15 | 68 su 756 |
| Raggio di apertura | 14 | 37 su 378 |

Lo stesso abbinamento può contribuire a più righe. Le misure condividono dati e non dimostrano variabilità fisica. Rimangono necessari controlli indipendenti. Le stime residue restano invariate perché questi confronti non misurano il tempo di acquisizione e di validazione delle nuove serie.

### BKL-051 · Dove si concentra la differenza di CAL-074

Sulla griglia con origine (0,0) abbiamo suddiviso ogni immagine differenza in 135 righe e 172 colonne di blocchi da 16×16 pixel. Abbiamo separato la varianza delle medie dei blocchi nelle componenti tra righe, tra colonne e residua.

| Coppie BIAS | Numero | Quota tra fasce orizzontali |
| --- | ---: | ---: |
| Con CAL-074 | 9 | 88,24–91,36% |
| Senza CAL-074 | 36 | 8,94–36,41% |

La quota riguarda le medie dei blocchi. La misura precedente su nove fasce da 240 righe usa la varianza dei singoli pixel come denominatore e non è direttamente confrontabile. Il ricalcolo dai pixel originali ha verificato 180 valori con scarto assoluto massimo inferiore a 2,67 × 10⁻¹⁵.

ARB e RQ hanno approvato l’uso diagnostico. Le coppie condividono fotogrammi e il confronto non identifica la causa. Manteniamo tutti e dieci i bias. Il prossimo controllo richiede una sequenza indipendente che conservi il primo fotogramma e l’ordine di acquisizione.

### BKL-051 · Orari nei flat reali M51

Sono stati riletti 40 XISF con impronte verificate, dieci per filtro. I metadati indicano Celestron C8, focale 1260 mm, camera 695A-M e binning 1×1. Assumendo DATE-OBS come inizio, il residuo è DATE-AVG meno (DATE-OBS + EXPTIME/2).

| Filtro | Posa (s) | Residuo minimo (ms) | Residuo massimo (ms) |
|---|---:|---:|---:|
| Blu | 2,52041 | −1244,3663 | −1226,1415 |
| Green | 2,80102 | −1384,5020 | −1165,8065 |
| HA 7nm | 27,33291 | −121,8274 | −108,6307 |
| Red | 15 | −84,4942 | −64,4263 |

Nessun residuo rientra in ±1 ms, soglia descrittiva. ARB e RQ hanno verificato il calcolo. Per questi flat conservare entrambi i campi e non usare DATE-AVG come centro posa verificato. Il confronto interno non identifica la causa, la scala UTC o i tempi fisici dell’otturatore. Il risultato non si estende alle LIGHT o alla ToupTek.

I 40 campi SWCREATE dichiarano [N.I.N.A. 3.2.0.9001](https://github.com/isbeorn/nina/blob/2393eae581145ed5b8114bf07c48ca2580540fd5/CommonAssemblyInfo.cs#L52-L54). Nella [logica di acquisizione](https://github.com/isbeorn/nina/blob/2393eae581145ed5b8114bf07c48ca2580540fd5/NINA/ViewModel/ImagingVM.cs#L170-L178), EXPTIME proviene dalla sequenza. Il programma conserva il punto medio fornito dalla camera quando disponibile, altrimenti usa il [tempo attorno alla chiamata di acquisizione](https://github.com/isbeorn/nina/blob/2393eae581145ed5b8114bf07c48ca2580540fd5/NINA/ViewModel/ImagingVM.cs#L226-L242). Il [formato XISF](https://github.com/isbeorn/nina/blob/2393eae581145ed5b8114bf07c48ca2580540fd5/NINA.Image/FileFormat/XISF/XISFHeader.cs#L412-L424) registra questi valori in campi distinti.

Se gli estremi software condividono l’inizio registrato e il [calcolo del punto medio](https://github.com/isbeorn/nina/blob/2393eae581145ed5b8114bf07c48ca2580540fd5/NINA.Image/ImageData/ImageMetaData.cs#L156-L162) dimezza un numero intero di tick, la durata compatibile è 2Δ oppure 2Δ + 1 tick, con Δ = DATE-AVG − DATE-OBS in tick da 100 ns. Tutti i file conservano sette decimali. Nessuna delle due durate coincide con EXPTIME nei 40 casi. La divisione intera da sola non spiega il divario. Il confronto con il sorgente pubblico non identifica il binario o il driver effettivamente usato. Non correggere automaticamente gli orari dei file.

### BKL-051 · Integrità del lotto pilota F06

La replica ha prodotto 24 FITS sintetici distinti da 2752 × 2160 pixel. Per ciascuno dei sei tempi di posa ha usato due FLAT e due DARK. Il controllo anticipato ha respinto separatamente un piano di pixel identico in due FITS con intestazioni diverse, due pose sovrapposte e una posa terminata oltre la finestra. In questi tre casi non è comparsa una cartella finale. Le cartelle temporanee sono rimaste fino alla pulizia della replica.

La verifica in sola lettura ha scambiato il ruolo delle due copie già archiviate su volumi distinti dello stesso host. Entrambe le letture hanno confermato 24 piani distinti e riprodotto lo stesso rapporto. Questo controllo non dimostra resilienza alla perdita dell’host.

Il controllo temporale assume che DATE-OBS indichi l’inizio della posa. Prima del pilota reale occorre verificare questa convenzione e la scala temporale su Eagle. Il test non qualifica la QHY695A né autorizza una campagna scientifica.

### BKL-051 · Quale orario registra Eagle

Nelle revisioni pubbliche esaminate, [Advanced API](https://github.com/christian-photo/ninaAPI/blob/0396d9af71cdfb49bdb8718d43dafa9036994231/ninaAPI/WebService/V2/Equipment/Camera.cs#L49-L61) espone lo stato che [N.I.N.A.](https://github.com/isbeorn/nina/blob/d85f0ca44f0d2305756649b298400eda4b152fe7/NINA.WPF.Base/ViewModel/Equipment/Camera/CameraVM.cs#L748-L801) imposta prima della chiamata al driver. Il [percorso QHY](https://github.com/isbeorn/nina/blob/d85f0ca44f0d2305756649b298400eda4b152fe7/NINA.Equipment/Equipment/MyCamera/QHYCamera.cs#L1248-L1333) legge UTC subito prima di invocare il comando SDK. Lo stato software non misura direttamente l’apertura fisica dell’otturatore. I due scrittori [FITSHeader](https://github.com/isbeorn/nina/blob/d85f0ca44f0d2305756649b298400eda4b152fe7/NINA.Image/FileFormat/FITS/FITSHeader.cs#L521-L524) e [CFitsioFITS](https://github.com/isbeorn/nina/blob/d85f0ca44f0d2305756649b298400eda4b152fe7/NINA.Image/FileFormat/FITS/CFitsioFITS.cs#L111-L114) derivano DATE-OBS e MJD-OBS dallo stesso ExposureStart. Non sono due conferme indipendenti.

La replica F06 conserva la settima cifra decimale in unità di 100 ns. Questa è la risoluzione testuale. L’accuratezza del sensore resta da misurare. Il lettore rifiuta orari senza fuso né TIMESYS=UTC e offset non nulli in conflitto con TIMESYS=UTC. Non gestisce i secondi intercalari.

Su FITS sintetici con pose da 3 e 7 secondi e settima cifra fissata a 7, il verificatore ha distinto quattro casi. Nei due casi compatibili solo con l’inizio o solo con la fine, l’intervallo di scarto ammissibile è stato da 113,0006 a 137,0008 ms. Gli altri due casi sono risultati ambiguo e incompatibile. Il test ha riprodotto lo stesso risultato e respinto un’impronta FITS alterata. ARB e RQ hanno revisionato la replica.

Prima di usare il risultato su Eagle, verificare versione installata, driver effettivo, identità della camera e scala temporale del FITS originale. Conservare separatamente una misura indipendente delle finestre di esposizione con limiti documentati di latenza e deriva. Non assegnare UTC in base alla sola versione del programma. Il lettore operativo resta invariato.

### BKL-051 · Pilota Eagle

Il controllo preliminare interroga soltanto `GET /v2/api/version` e `GET /v2/api/equipment/camera/info` sull’origine configurata di N.I.N.A. Advanced API v2. La replica locale ha verificato il rifiuto dei reindirizzamenti e la distinzione tra esposizione segnalata, assenza segnalata e stato sconosciuto. L’assenza di esposizione segnalata non attesta che il sequenziatore sia inattivo.

Per il primo FITS confrontare l’identità della camera con una fonte indipendente e verificare le impostazioni del pilota. Per stabilire se DATE-OBS indica inizio o fine posa, confrontare almeno due durate diverse con finestre UTC indipendenti dagli header, documentando scarto e deriva degli orologi. Se entrambe le interpretazioni restano compatibili, la convenzione rimane aperta.

Il controllo per la coppia DARK alla posa più breve ha superato la prova su FITS sintetici e ha respinto tre anomalie relative ad archivio, camera e contenuto FITS. Il ricalcolo di 180 valori sui BIAS storici verifica la formula. Non sono stati acquisiti FITS reali da Eagle. Applicare il controllo solo dopo la verifica del pilota e delle impronte della camera e dello ZIP. I DARK non sostituiscono una sequenza BIAS indipendente.

### BKL-046 · Perché il segno stabile a 30 Doradus non basta

Il confronto supplementare su due aperture e quattro modelli conserva lo stesso segno per 5 dei 21 abbinamenti completi. Un altro abbinamento ha supporto insufficiente. Confrontando i due piani a lunghezza d’onda minore con i due a lunghezza maggiore in ciascuna banda, a PSF comune, si osservano 324 inversioni su 756 confronti in 20 abbinamenti. Questa verifica esplorativa riutilizza le stesse osservazioni. Solo C003/9 e C037/6 mantengono il segno nell’insieme ampliato.

Nel [catalogo fotometrico HTTP di Hubble](https://stdatu.stsci.edu/hlsp/http) abbiamo sommato i flussi delle voci entro 1″ dalle due posizioni, per entrambe le origini delle coordinate. La quota delle voci diverse dalla più brillante è identica selezionando il flag 1 o i flag 1 e 2.

| Banda del catalogo | Quota delle altre voci |
| --- | ---: |
| F555W | 38,53–54,30% |
| F658 | 14,50% |
| F775A | 48,51–60,82% |

La voce più brillante cambia in F658. Le quote descrivono il catalogo e non quantificano la contaminazione nelle immagini MUSE.

Nella ricerca di traslazioni entro ±5 pixel, il massimo cade sul bordo in 99 dei 136 confronti definiti e in 99 su 140 dopo filtro passa-alto. Solo 7 dei 26 massimi interni in entrambe le analisi concordano. Il recupero dello spostamento imposto sul modello verifica la convenzione degli assi. Nessuna correzione è stata applicata. Servono riferimenti astrometrici indipendenti, una stima della contaminazione e delle incertezze prima di attribuire la variazione a una sorgente.

ARB e RQ hanno approvato l’uso diagnostico. Restano aperte la validazione scientifica e le prove native.

### BKL-051 · R08, recupero di Apophis

Abbiamo analizzato otto esposizioni da circa 20 secondi del 15 marzo 2021, filtro w, nella [richiesta LCO 2417311](https://archive-api.lco.global/frames/?request_id=2417311). Abbiamo confrontato le posizioni con le [effemeridi topocentriche JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) di 99942 Apophis, soluzione 220, a metà posa. La soglia di confronto è 3″ in ciascuna esposizione.

| Dati | Traiettorie su quattro pose | Compatibili | Scarto massimo della compatibile |
| --- | ---: | ---: | ---: |
| Cataloghi LCO del primo gruppo | 1 | 1 | 0,430″ |
| Pixel calibrati del primo gruppo | 6 | 1 | 0,495″ |
| Pixel calibrati del gruppo intercalato | 6 | 1 | 0,571″ |

La ricerca sui pixel usa SCI, la maschera BPM e la soluzione astrometrica LCO. Abbiamo cercato spostamenti di 5–120″ fra gli estremi con tolleranza di 1,5″ nelle due pose interne. In ciascun gruppo le altre cinque traiettorie mantengono il picco sullo stesso pixel del sensore. Quattro posizioni ricorrono in entrambi i gruppi. Conserviamo il dato per la revisione senza escludere automaticamente i candidati.

ARB e RQ hanno approvato il solo uso diagnostico. Le esposizioni intercalate condividono campo, strumento e sessione. Il bersaglio era noto. Per stimare completezza e falsi positivi servono campi indipendenti e controlli negativi. Gli identificativi delle pose, gli scarti e le impronte degli archivi sono nel [file di conoscenza](evidence/BKL046-051-knowledge-20261218.json).

### BKL-051 · R08, verifica su altri sensori e iniezioni su M8

In altre sei richieste LCO, ciascuna con quattro immagini di uno strumento diverso, una traiettoria per richiesta concorda con Apophis entro 3″ in tutte le pose. Lo scarto massimo è 0,523″. Su 56 traiettorie, 49 hanno picchi fissi sul sensore, sei concordano con il riferimento e una resta da classificare. Scambiando le due pose interne a tempi invariati si perdono tutte le associazioni, anche quelle con picchi fissi. Questo controllo misura la sensibilità all’ordine temporale. Un veto sul diametro delle posizioni di picco fino a 1 pixel eliminerebbe uno dei sei recuperi corretti, fino a 1,5 pixel ne eliminerebbe tre. Nessun veto è stato attivato.

Su tre immagini ZTF di M8 abbiamo aggiunto sorgenti gaussiane simulate a flusso integrato noto e misurato i recuperi entro 1,5 pixel. La seconda griglia è traslata di 14 pixel su entrambi gli assi, con seme diverso.

| Posizioni ammissibili | 3.200 unità native | 6.400 | 12.800 |
| --- | ---: | ---: | ---: |
| 1.460 | 4 | 364 | 1.452 |
| 1.452 | 0 | 364 | 1.442 |

Abbiamo escluso le posizioni entro 5 pixel da rilevazioni preesistenti. Lo zero a flusso nullo deriva quindi dalla selezione. Il modello assume come larghezza a metà altezza in pixel il valore numerico SEEING e non aggiunge rumore fotonico. Le griglie riutilizzano le stesse immagini. ARB e RQ hanno approvato il solo uso diagnostico. Restano da misurare la completezza della catena scientifica e il tasso di falsi positivi.

### BKL-051 · R08, traiettorie simulate su immagini reali

Sulle sei sequenze LCO da quattro pose abbiamo simulato 900 traiettorie lineari con spostamenti di 10–35″ e 180 controlli a flusso nullo. Abbiamo usato una gaussiana con larghezza stimata dal catalogo di ciascuna posa, integrata sui pixel e lungo il moto, con rumore poissoniano e guadagno unitario. Per contare un recupero richiediamo una quadrupla entro 1,5″ dalla stessa traiettoria in ogni posa.

Con finestra 11×11, su 180 posizioni per livello, abbiamo recuperato rispettivamente 0, 0, 76, 170, 174 e 171 traiettorie ai flussi 0, 500, 1.000, 2.000, 4.000 e 8.000 in unità native. Tutte le 591 traiettorie con rilevazioni in quattro pose hanno superato l’associazione. Lo zero nei controlli riguarda soltanto le posizioni campionate.

| Finestra dei massimi | Recuperi su 900 | Quadruple miste aggiuntive rispetto a 11×11 | Altre quadruple aggiuntive senza riscontro nelle iniezioni |
| --- | ---: | ---: | ---: |
| 11×11 | 591 | 0 | 0 |
| 9×9 | 594 | 0 | 1 |
| 7×7 | 595 | 2 | 2 |

Le tre prove condividono immagini, posizioni e rumore simulato. Una quadrupla priva di riscontro nelle iniezioni può includere sorgenti del campo reale. Per scegliere una finestra servono campi indipendenti e una misura dei falsi positivi. Nessun parametro di produzione è cambiato.

### BKL-046 · 30 Doradus, confronto su campo intero

Abbiamo confrontato i modelli Hubble con le mappe MUSE filtrate cercando traslazioni intere entro ±18 pixel. Su 16 confronti, otto massimi cadono al bordo. Gli altri dipendono dalla banda o dal catalogo. I 64 ricalcoli diretti confermano la correlazione calcolata con la trasformata di Fourier nei punti verificati. Non abbiamo applicato alcuna correzione astrometrica.

ARB e RQ hanno approvato l’uso diagnostico di entrambe le analisi. Le impronte degli archivi sono nel [file di conoscenza](evidence/BKL046-051-knowledge-20261218.json). Restano aperti il collaudo nativo e la validazione scientifica.

### BKL-051 · Transienti in M101 e M31

Per ogni campo abbiamo confrontato esposizioni LCO dello stesso strumento in filtro rp. Il codice allinea le immagini mediante stelle comuni, stima la scala dei flussi e convolge ciascuna immagine con una gaussiana ricavata dalla larghezza stellare dell’altra. Cerca i massimi positivi nel quadrato di 1.101 pixel di lato centrato sul rilevatore del riferimento. La soglia è otto volte la dispersione robusta di campo. Il punteggio non è una significatività statistica calibrata.

- [SN 2023ixf in M101](https://www.wis-tns.org/object/2023ixf/discovery-cert). In ciascuna delle due pose del 21 maggio 2023, con entrambi i riferimenti del 14 aprile e del 13 maggio, il massimo più intenso cade entro 0,40″ dalla posizione nota. Nella sottrazione fra i riferimenti, nessuno dei 37 massimi cade entro 3″.
- [AT 2023yvj in M31](https://www.wis-tns.org/object/2023yvj). Con riferimento del 3 dicembre 2023, il 6 e il 7 dicembre il massimo vicino alla nova è al posto 13 su 47 e 26 su 42, a 0,205″ e 0,183″. L’8 dicembre non compare un massimo entro 3″. Nel controllo successivo entro cinque pixel il punteggio massimo è 7,29, con 75 pixel validi su 75. Il risultato non dimostra che la sorgente sia scomparsa. Quattro immagini in filtro w con WCSERR pari a 4 sono state escluse.

Per ogni raggio, conserviamo solo coppie in cui ciascun picco ha un unico vicino nell’altra posa. Ordiniamo le coppie per il minore dei due punteggi, dal più alto al più basso. Le coordinate TNS entrano solo nella verifica della graduatoria del ritaglio centrale.

| Raggio | Posizione della nova fra le coppie del 6 e 7 dicembre |
| --- | ---: |
| 0,5″ | 1 su 1 |
| 1″ | 1 su 2 |
| 2″ | 11 su 22 |
| 3″ | 10 su 20 |

Invertendo il segno delle differenze, 142 dei 236 picchi positivi hanno un negativo a meno di 6″. Le coppie di vicini reciproci sono 108. Nei sei recuperi dei bersagli noti il negativo più vicino dista almeno 33,15″. Nessun veto è stato applicato.

La supernova resta prima a tutti e quattro i raggi con entrambi i riferimenti. ARB e RQ hanno approvato l’uso diagnostico retrospettivo. Gli eventi erano già noti e le sottrazioni condividono immagini. Prima di scegliere un raggio operativo servono campi indipendenti, controlli negativi e una verifica dei falsi positivi. Il [file di conoscenza](evidence/BKL046-051-knowledge-20261218.json) riporta identificativi LCO e impronte degli archivi.

### BKL-051 · Associazione riproducibile di due cataloghi

Il modulo Python `tools/scientific_transients/peak_pairs.py` funziona offline con la libreria standard. Dalla radice del repository eseguire `python -m unittest tools.scientific_transients.test_peak_pairs`. Non occorrono servizi o credenziali.

`associate(reference, first, second, left, right, radius_arcsec)` riceve tre identificativi di immagini distinti, interi positivi inferiori a 2⁵³. Ogni catalogo è una lista di dizionari con i soli campi `position` (lista di ascensione retta e declinazione in gradi) e `score` (numero positivo). Il chiamante verifica riferimento condiviso, ordine temporale, sistema di coordinate e comparabilità dei punteggi. Il raggio è inclusivo e va da un milionesimo a 3.600 secondi d’arco. Oltre 4.096 righe per catalogo o un milione di confronti la funzione solleva `ValueError` senza fornire risultati parziali.

`edges` conta tutte le vicinanze entro il raggio. `isolated` conserva solo coppie univoche in entrambi i sensi. `ranks` indica le righe originali a partire da uno. La distanza è in secondi d’arco. Le coppie sono ordinate per punteggio minimo decrescente e poi per indici di riga. L’associazione non stabilisce identità fisica. Il componente non attiva PixInsight, classificazione o invio esterno.

Sette test sintetici coprono anche i poli, il passaggio tra 360° e 0°, le ambiguità e i limiti. Con gli archivi esterni di M31 e M101 e le asserzioni Python abilitate abbiamo riprodotto le 207 occorrenze di coppie in 28 confronti. Le stesse sorgenti possono contribuire a più raggi.

### Prova con sorgenti simulate sulle immagini di M31 e M101

Abbiamo mantenuto fissi cataloghi, maschere e scale. Ogni campo comprende 108 sorgenti nuove presenti in entrambe le pose successive, 108 costanti e 108 posizioni vuote. Per i due modelli stellari abbiamo condiviso conteggi poissoniani e scarti gaussiani standardizzati. I pixel risultanti differiscono. A 1″ entrambi i modelli recuperano le stesse posizioni.

| Flusso equivalente sul riferimento | Recuperi su 72 |
| --- | ---: |
| 8.000 | 11 |
| 10.000 | 48 |
| 12.000 | 69 |

Nei 432 siti di controllo non si osservano associazioni a 1″. Le immagini e i siti sono condivisi. Non si può dedurre un tasso generale di falsi positivi. ARB e RQ hanno approvato l’uso diagnostico. Restano da qualificare la sensibilità su campi indipendenti e la catena operativa.

## BKL-051 · Ricerca del moto su quattro esposizioni

Il modulo offline `tools/scientific_transients/motion_quads.py` conserva anche le associazioni ambigue. La funzione `search` riceve quattro cataloghi di righe con identificativo univoco e coordinate intere, tempi crescenti in microsecondi, limiti dello spostamento e tolleranza. Le distanze sono in microsecondi d’arco. Prima dell’uso occorre verificare provenienza, tempi, indipendenza delle esposizioni e proiezione su uno stesso piano tangente.

Sul campione LCO di Apophis abbiamo ripetuto l’estrazione dai 24 file FITS con la proiezione locale approssimata del confronto originale. Con spostamenti da 5 a 120″ e tolleranza di 1,5″ abbiamo ritrovato le stesse 56 associazioni. Scambiando i cataloghi intermedi e lasciando fissi i tempi non ne rimane nessuna. Questo controllo misura la sensibilità all’ordine delle immagini. Le associazioni richiedono ancora una verifica astrometrica e il controllo degli artefatti del sensore.

Eseguire `python -m unittest tools.scientific_transients.test_motion_quads` dalla radice del progetto. I cinque test includono un confronto esaustivo su 200 casi sintetici. Se i limiti di ricerca vengono superati, la funzione segnala un errore senza restituire risultati parziali. ARB e RQ hanno approvato la pubblicazione diagnostica separata dal motore operativo.

## BKL-046 · Allineamento di 30 Doradus

In tutte le 16 combinazioni di visita, banda MUSE e filtro HTTP le due metà del campo indicano spostamenti diversi entro la finestra di ±45 pixel. Le metà condividono la preparazione e il riferimento. Il controllo sintetico ritrova lo spostamento imposto in tutti i 32 casi. Nessuna correzione globale è stata applicata.

Per le 362 posizioni Gaia abbiamo cercato i vicini reciproci entro 0,3″ nel catalogo HST del progetto HTTP. I controlli spostano Gaia di 10″ nelle quattro direzioni cardinali.

| Filtro | Coppie | Separazione mediana | Nord | Est | Sud | Ovest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| F555W | 228 | 0,084″ | 58 | 43 | 45 | 57 |
| F775A | 84 | 0,101″ | 51 | 50 | 59 | 58 |

Il calcolo diretto delle distanze sulle coordinate cartesiane unitarie ha confermato i conteggi e le mediane dei dieci confronti. Il confronto fra cataloghi non misura lo scarto delle immagini MUSE. ARB e RQ hanno approvato l’uso diagnostico. Per stimare una trasformazione servono riferimenti puntuali affidabili sulle immagini e controlli su stelle escluse dalla stima.

## BKL-051 · Confronto tra camere durante esposizioni sovrapposte

La funzione `compare` in `tools/scientific_transients/camera_overlap.py` confronta due traiettorie brevi di quattro posizioni ICRS ciascuna. Ogni riga contiene tempo in microsecondi interi su scala comune, ascensione retta e declinazione in gradi. Il chiamante verifica indipendenza delle camere, sincronizzazione e parallasse relativa trascurabile. La funzione interpola linearmente i versori fra campioni adiacenti, li normalizza e restituisce tempo e separazione in secondi d’arco negli istanti osservati comuni all’intervallo. Non estrapola e non applica soglie di esclusione.

| Richieste LCO | Sovrapposizione | Coppie | Istanti per coppia | Minimo degli scarti massimi campionati | Secondo valore |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2417312 e 2417313 | 457,5955 s | 464 | 6 | 0,405″ | 46,512″ |
| 2419567 e 2419568 | 61,996 s | 1 | 2 | 0,229″ | Nessuna alternativa |

Il confronto ha incluso tutte le combinazioni dei due gruppi. Le etichette JPL sono state consultate dopo il calcolo. In entrambi i gruppi la coppia con il valore più basso coincide con il riferimento di Apophis. Il campione era già noto e nel secondo gruppo manca un confronto fra alternative. Il risultato non misura la sensibilità né il tasso di falsi positivi.

Eseguire `python -m unittest tools.scientific_transients.test_camera_overlap` dalla radice. La riproduzione sui dati osservativi richiede anche l’archivio LCO indicato nel file di conoscenza e Python con asserzioni attive. Il controllo con NumPy e Astropy ha confermato le 2.786 separazioni entro 0,0000001″. Questa tolleranza riguarda il calcolo numerico. ARB e RQ hanno revisionato il solo uso diagnostico.

## BKL-051 · Ripetibilità del profilo di riga su colonne disgiunte

Per ciascuna delle 45 differenze fra dieci bias QHY695A abbiamo diviso le 2.752 colonne in quattro fasce contigue. Abbiamo centrato le 2.160 medie di riga di ciascuna fascia sottraendone la media complessiva. Le due fasce esterne sono state confrontate in entrambe le direzioni, così come le due interne. La previsione utilizza la retta stimata sulla prima fascia oppure il suo intero profilo di riga.

La tabella indica la riduzione dell’errore quadratico medio sull’altra fascia rispetto alla previsione zero. Valori negativi indicano un peggioramento.

| Coppie | Confronti direzionali | Retta | Profilo completo | Mediana del profilo |
| --- | ---: | ---: | ---: | ---: |
| 9 con CAL-074 | 36 | 48,74–63,67% | 88,27–93,29% | 90,89% |
| 36 senza CAL-074 | 144 | −0,17–38,77% | −49,60–33,98% | −6,80% |

Il secondo calcolo con somme intere e rapporti esatti ha verificato 1.080 valori con scarto assoluto massimo inferiore a 6,4 × 10⁻¹⁴. Le fasce condividono righe ed esposizioni. La struttura è riproducibile su colonne distinte, ma la causa resta aperta. ARB e RQ hanno revisionato il risultato diagnostico. Tutti i bias restano nel campione. Prima di correggere i dati serve una verifica su acquisizioni indipendenti.

## BKL-046 · Allineamento relativo di due visite MUSE a 30 Doradus

Nella metà sinistra utilizzata per stimare lo spostamento troviamo una sola posizione Gaia utilizzabile per immagine. Fra i 40 riferimenti HST F555W più luminosi che rispettano le maschere di controllo troviamo solo uno o due abbinamenti reciproci entro tre pixel. Non raggiungiamo i tre necessari per tentare la stima prevista con quei cataloghi.

Per confrontare le visite fra loro proiettiamo i picchi della seconda immagine sulla griglia della prima con le coordinate WCS. Abbiamo usato la differenza tra due filtri gaussiani con sigma di 1 e 8 pixel, massimi locali sopra la mediana di cinque dispersioni robuste e centroidi su 7 × 7 pixel. La stima utilizza la mediana per asse degli scarti tra vicini reciproci entro tre pixel sulla sinistra. Una fascia di 12 pixel per lato separa le due parti del campo. A destra manteniamo gli abbinamenti iniziali anche dopo la traslazione simulata.

| Riferimento e visita proiettata | Banda | Coppie di stima | Migliorate su verificate | Mediana iniziale in pixel | Mediana simulata in pixel |
| --- | --- | ---: | ---: | ---: | ---: |
| A818 e A785 | Blu | 45 | 13/13 | 0,469 | 0,133 |
| A818 e A785 | Rossa | 45 | 12/12 | 0,451 | 0,109 |
| C003 e C037 | Blu | 32 | 11/13 | 0,297 | 0,133 |
| C003 e C037 | Rossa | 32 | 9/14 | 0,330 | 0,232 |

Spostando di 25 pixel le coordinate di verifica nelle quattro direzioni si ottengono da zero a una coppia per controllo. I bordi possono ridurre la copertura di questi controlli. La seconda implementazione ha ricalcolato abbinamenti, traslazioni e distanze dalle coordinate dei picchi. Le bande condividono le visite e il campione di verifica è limitato agli abbinamenti vicini già prima della stima. ARB e RQ hanno valutato il solo risultato diagnostico. Nessuna immagine è stata corretta. Restano da verificare il riferimento assoluto e l’effetto sulle misure fotometriche.

## BKL-046 · Fotometria relativa di 30 Doradus dopo la traslazione simulata

Abbiamo mantenuto le 52 coppie di verifica della prova geometrica e misurato i flussi su griglie centrate con interpolazione bilineare. Per ogni visita e banda il fondo è la mediana nell’anello fra 7 e 10 pixel inclusi. Nella seconda visita abbiamo confrontato la posizione originale con quella prevista dalla traslazione, prima ricentrando anche l’anello e poi mantenendo il valore del fondo originale.

Misuriamo lo scarto assoluto fra il logaritmo naturale del rapporto dei flussi e il valore di riferimento del gruppo. Quest’ultimo è la mediana dei logaritmi dei rapporti alle posizioni osservate sui picchi di stima, mantenuta fissa per ciascuna combinazione di visite, banda e raggio. Tre coppie di stima hanno copertura incompleta. Le quattro combinazioni conservano rispettivamente 43, 44, 32 e 32 coppie di stima.

| Raggio in pixel | Mediana iniziale | Fondo ricentrato | Fondo fisso | Migliorate con fondo ricentrato | Migliorate con fondo fisso | Esiti cambiati |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2 | 0,02908 | 0,02476 | 0,02163 | 34/52 | 34/52 | 2 |
| 3 | 0,03114 | 0,02813 | 0,02463 | 33/52 | 40/52 | 7 |
| 5 | 0,02917 | 0,02444 | 0,02712 | 31/52 | 33/52 | 10 |

Il controllo con traslazione invertita e anello ricentrato restituisce mediane di 0,07068, 0,04835 e 0,03043. Una seconda implementazione ha ricalcolato 3.057 valori di flusso. Il rapporto tra scarto assoluto e massimo fra 1 e il valore assoluto del flusso resta sotto 1,74 × 10⁻¹⁵. È una verifica numerica. Le bande condividono le visite e i tre raggi utilizzano gli stessi picchi. Il campione non stabilisce un raggio ottimale né dimostra variabilità.

ARB e RQ hanno approvato la pubblicazione diagnostica. Per la riproduzione, i tre programmi nella sottocartella HTTP-MAST-v2 usano i dati e i JSON nella cartella padre. L’archivio richiede le immagini MUSE e il runtime del confronto precedente. Nessuna correzione è stata applicata alle immagini.

## BKL-051 · Prima ammissione della serie 00

Il 18 dicembre R4 ha ammesso la serie di dieci bias dopo l’attivazione del mandato Owner. Il driver ha rifiutato il percorso in `PREPARE` con `PREPARATION_PATH`. La sequenza si è fermata prima di `START`. PixInsight non è stato avviato e non ci sono misure per questa serie.

La prenotazione è stata riconciliata sotto blocco esclusivo dopo l’uscita dei processi. La disposizione storica conserva l’interruzione senza registrare un rilascio ordinario. Le impronte della disposizione, del pacchetto successivo della serie interrotta e dell’archivio sono in `series00FirstAdmission` nel file di conoscenza.

La correzione serializza i percorsi assoluti del piano e dell’approvazione con barre oblique, come richiesto dal driver. Il controllo statico ha verificato 23 file e due firme. Per la prossima prova servono una directory separata, un nuovo mandato, il supervisore attivo e una nuova ammissione. Restano aperte la validazione dei bias e la calibrazione strumentale.

## BKL-046 · Sensibilità alla scala fotometrica di 30 Doradus

Per ciascuna visita e banda abbiamo ricalcolato la mediana dei rapporti logaritmici di flusso escludendo un riferimento alla volta. Traslazione, aperture e stima del fondo sono rimaste fisse. Sulle 52 coppie di verifica abbiamo confrontato lo scarto assoluto dalla scala prima e dopo la traslazione simulata.

| Raggio in pixel | Coppie che migliorano con ogni esclusione e con tutti i riferimenti | Coppie che cambiano esito |
|---|---:|---:|
| 2 | 33 | 1 |
| 3 | 33 | 0 |
| 5 | 31 | 0 |

Un secondo calcolo con statistiche d’ordine ha verificato 1.951 confronti per raggio. I 16 cambi di esito riguardano tutti la stessa coppia a 2 pixel. I 5.853 confronti condividono dati e riferimenti. La prova non stabilisce un raggio ottimale né dimostra variabilità. Nessuna correzione è stata applicata.

Per riprodurre il controllo usare i due JSON di ingresso del pacchetto indicato in `relativePhotScaleSensitivity`, in una cartella separata senza il JSON di risultato. Eseguire `relative-phot-loo-v2.py` e poi `loo-check-v2.py`. ARB e RQ hanno approvato la pubblicazione diagnostica.

## BKL-051 · Seconda ammissione della serie 00

Dopo un nuovo mandato Owner e una nuova ammissione R4, il driver ha superato `PREPARE` e avviato PixInsight su DSG-Shared. La console e il diagnostico nativo concordano sull’errore `CALIBRATION_BINDING_M51_REVIEW_SCOPE` durante `READ_CALIBRATION_BINDING`. Il codice richiedeva ancora i dieci flat L-Pro da 2 secondi della serie 04. La serie 00 contiene dieci bias da 0,001 secondi. Nessuna coppia misurata.

Tutte e nove le serie residue facevano riferimento allo stesso controllo nativo. Le nuove candidate offline vincolano ciascuna serie ai rispettivi parametri e alle impronte ordinate degli ingressi. Nella replica con dati di ingresso simulati sono passati 9 casi nominali, 72 scambi fra serie e 63 alterazioni. La serie 00 richiede un nuovo identificativo di operazione. Prima di ulteriori avvii occorrono la chiusura del tentativo interrotto, la ricostruzione delle impronte, le revisioni dei pacchetti e nuove autorizzazioni R4.

## BKL-051 · Chiusura della seconda prova e verifica R2

Dopo la scadenza del tempo di prova, PixInsight è uscito con codice 0 a seguito di una sola chiusura ordinaria. Il driver e il launcher residui sono stati arrestati in modo mirato. Il custode è uscito autonomamente con codice 0. Dopo ARB e RQ, la riconciliazione sotto blocco esclusivo R4 ha preservato i record originali. Una verifica separata ha confermato la disposizione storica. Nessun rilascio ordinario, nessuna misura accettata.

Il controllo R2 ha riletto i 70 file reali delle nove serie e verificato in memoria il passaggio dal piano Python al controllo JavaScript con un contesto di acquisizione simulato. Ogni serie ha respinto sia la precedente registrazione di ingresso sia gli ingressi in ordine inverso. La prova non verifica l’esecuzione in PixInsight. La prova successiva è descritta di seguito.

Le impronte di riconciliazione e replica sono in `series00SecondAdmission` e `seriesR2Offline` nel file di conoscenza.

## BKL-051 · Serie 00 R2 e correzione R3

Verificate 36 ricevute operative sulle nove serie, installato il manifest R2 della serie 00 e verificati i 21 file e i 132 record storici. Dopo una nuova ammissione R4, PixInsight ha elaborato 10 BIAS. Il controllo della finestra ha rifiutato la nuova operazione perché conservava il riferimento di una prova precedente. Anche il controllo della console richiedeva quel riferimento. La prova si è fermata senza rilascio ordinario.

Il ricalcolo offline sui dati conservati ha verificato 11.888.640 valori di media e varianza e 800 valori su cinque coppie entro le tolleranze previste. Questo riscontro riguarda solo l’aritmetica. Non certifica la calibrazione strumentale.

Le nove candidate R3 associano i controlli grafici alle rispettive operazioni. ARB e RQ hanno approvato i launcher offline. Le clausole isolate hanno accettato 18 casi validi e respinto 288 casi negativi. I controlli offline del coordinatore hanno superato 675 casi Python e Node.

## BKL-046 · Effetto congiunto del fondo e della scala su 30 Doradus

Per le traslazioni simulate tra visite MUSE abbiamo confrontato il fondo fisso e quello ricentrato. Per ogni banda e visita abbiamo considerato tutto l’intervallo tra le scale fotometriche estreme ottenute con tutti i riferimenti e omettendone uno alla volta. Per il fondo fisso il dato archiviato conserva solo lo scarto assoluto. Il controllo adotta il risultato peggiore fra i due segni possibili.

Dei 52 abbinamenti, lo scarto assoluto dal rapporto logaritmico atteso si riduce per almeno 31, 32 e 25 abbinamenti ai raggi di 2, 3 e 5 pixel. Il miglioramento è garantito per 15 abbinamenti comuni ai tre raggi nelle condizioni esaminate. Le misure condividono sorgenti e riferimenti. Questo confronto non determina il raggio ottimale e non dimostra variabilità.

ARB e RQ hanno verificato il calcolo diagnostico. Per riprodurlo eseguire `joint-sky-scale-v1.py` accanto ai due JSON di ingresso e confrontare il risultato con `joint-sky-scale-v1.json`. Le impronte sono in `jointSkyScale30Dor`. Nessuna correzione applicata.

## BKL-046 · Sensibilità a due esclusioni nella scala fotometrica di 30 Doradus

Estendendo l'intervallo della scala mediana a tutte le esclusioni fino a due riferimenti, il miglioramento è garantito per 25, 30 e 22 dei 52 abbinamenti ai raggi di 2, 3 e 5 pixel. Dieci abbinamenti migliorano in tutti e tre i raggi, contro 15 nel controllo con una sola esclusione. I gruppi di stima contengono 32, 43 o 44 riferimenti e nessun caso è privo di supporto. Si mantengono le due ipotesi di segno per il fondo fisso e la traslazione simulata. I conteggi condividono sorgenti, aperture e riferimenti. Nessuna correzione applicata e nessuna accettazione scientifica.

## BKL-051 · Installazione R3 della serie 00

La disposizione storica R2 è stata verificata con i record originali intatti. Il collaudo del testimone grafico R3 ha accettato 18 casi e respinto 146 richieste difformi. Sono state verificate 36 ricevute ARB e RQ firmate riferite alle nove candidate; il collaudo del ripristino ha superato nove interruzioni e un caso terminale. Dopo l'installazione sono stati verificati 21 file e preservati 136 record storici. Il controllo statico successivo ha verificato 23 file.

Dopo l’installazione, la verifica del mandato Owner e dei 28 percorsi interni ha preceduto l’attivazione del supervisore. Il 18 dicembre alle 19:30:40 UTC R4 ha ammesso una nuova prova. La ricevuta del coordinatore e la copia del launcher hanno la stessa impronta SHA-256. PixInsight è stato avviato nella VM dopo l’ammissione. Questa verifica documenta l’avvio. L’accettazione scientifica resta aperta.

### Esito diagnostico R3

I prodotti della serie 00 sono stati conservati. Sono stati verificati 11.888.640 valori delle mappe e 800 confronti sulle coppie. Il broker usava ancora il riferimento alla finestra della prova R15, quindi il tempo per verificare la console R3 è scaduto. Non è stato registrato un rilascio ordinario R4. La validazione scientifica rimane aperta.

### BKL-051 · Verifica offline R3b

La diagnostica numerica R3 ha confrontato 11.888.640 valori delle mappe e 800 valori su cinque coppie. La frazione massima della tolleranza usata nei confronti di coppia è stata dello 0,596% circa. Il risultato riguarda i prodotti conservati di R3. Non documenta un rilascio ordinario R4 o un’accettazione scientifica.

Per la candidata R3b sono stati controllati offline 23 file e 6 collegamenti, con 18 casi respinti. Il controllo riguarda il riferimento alla finestra. Non dimostra il funzionamento della console in una nuova prova nativa e non attiva la candidata in produzione.

### BKL-046 · Sensibilità spaziale della scala fotometrica di 30 Doradus

Abbiamo verificato a posteriori quanto la scala mediana dei flussi dipenda dalla posizione dei riferimenti. Le traslazioni simulate restano fisse e il confronto comprende entrambi i trattamenti del fondo. I 52 confronti ripetuti usano gli stessi dati e non rappresentano 52 sorgenti indipendenti.

| Esclusioni considerate nella stima | 2 pixel | 3 pixel | 5 pixel | Migliorano a tutti i raggi |
|---|---:|---:|---:|---:|
| Fino a due riferimenti | 25 | 30 | 22 | 10 |
| Anche un quadrante alla volta | 18 | 29 | 9 | 2 |
| Anche una metà orizzontale o verticale alla volta | 17 | 24 | 4 | 1 |

Una formula indipendente ha riprodotto i conteggi sugli stessi dati. La sensibilità alla distribuzione spaziale dei riferimenti limita la generalizzazione del miglioramento. Nessuna correzione è stata applicata e la validazione scientifica rimane aperta.

## BKL-051 · Prova nativa R3b della serie 00

Il tentativo R3 è stato riconciliato dopo l’uscita del processo, senza rilascio ordinario. Per R3b, il 18 dicembre 2026 R4 ha ammesso una nuova prova alle 20:47:07 UTC. PixInsight ha elaborato dieci fotogrammi nella VM. Alla chiusura la finestra risultava assente e il processo originale era uscito con codice 0. I controlli sul primo piano hanno rilevato un cambiamento del focus. Anche il processo padre è uscito con codice 0. Il coordinatore ha registrato il rilascio ordinario alle 21:07:04 UTC.

La ricevuta di rilascio archiviata coincide byte per byte con quella del registro R4. Sono state verificate le impronte dell’archivio e delle sue 656 voci. Il ricalcolo offline ha confrontato 11.888.640 valori delle mappe di media e varianza. Sulle cinque coppie, gli 800 confronti hanno utilizzato al massimo lo 0,596% della tolleranza. Il ricalcolo numerico da solo non autentica la sessione originale. Le evidenze di chiusura e rilascio sono state verificate separatamente. La prova conferma il completamento tecnico della serie 00. L’accettazione scientifica e le altre serie restano aperte.

## BKL-046 · NGC 1850, prova di registrazione relativa

Il protocollo è stato fissato prima delle misure. ARB e RQ hanno approvato la diagnostica. Il campo è indipendente da 30 Doradus, ma le visite erano già state usate per altri studi. Nella banda 517–519 nm abbiamo mantenuto fissi gli abbinamenti reciproci entro tre pixel, stimando la traslazione sulla sinistra del campo e verificandola sulla destra. Gli scarti sono in pixel sulla griglia della prima visita. La traslazione è simulata.

| Visite | Stima | Migliorate su valutate | Mediana WCS | Mediana simulata |
|---|---:|---:|---:|---:|
| 1–2 | 52 | 8/8 | 2,024 | 0,321 |
| 3–4 | 3 | 0/1 | 2,102 | 2,974 |
| 5–6 | 63 | 14/14 | 0,889 | 0,098 |
| 7–8 | 4 | 0/1 | 1,028 | 2,419 |
| 9–10 | 6 | 0 valutabili | — | — |

La mediana migliora in due coppie, peggiora nelle due con un solo riferimento di verifica e resta non valutabile nella quinta. Questa osservazione non fissa una soglia minima per l’uso della traslazione. La selezione entro tre pixel limita la verifica agli abbinamenti iniziali. Le stelle possono ripetersi tra visite.

Ai raggi 2, 3 e 5 pixel migliorano nominalmente 6/7, 6/7 e 6/7 rapporti nella prima coppia. Restano migliorati in tutte le esclusioni spaziali 5/7, 4/7 e 3/7. Nella terza coppia i rispettivi conteggi sono 7/12, 8/12 e 11/12, poi 6/12, 6/12 e 11/12. Per le altre tre coppie il test spaziale non è valutabile. La misura in una sola banda di continuo non verifica la calibrazione assoluta o la stabilità del colore. Nessuna accettazione scientifica.

La ripetizione del calcolo ha riprodotto esattamente il JSON dei risultati. Le stelle possono ripetersi tra visite e il vincolo di tre pixel esclude gli scarti iniziali più grandi. I due esiti positivi non bastano a giustificare una correzione automatica.

## BKL-051 · Ingressi delle otto serie successive e protezione del rilascio

Per le serie 01, 02, 03, 05, 06, 07, 08 e 09 è stato verificato offline il calcolo di media e varianza a partire dai dati interi di 60 fotogrammi. Si formano 28 coppie. Nelle quattro serie da cinque fotogrammi rimane un fotogramma per serie escluso dal confronto in coppia.

La candidata precedente è stata esclusa perché non copriva tutte le operazioni da proteggere. Nelle otto nuove configurazioni il controllo statico ha confermato lo stesso insieme di 13 operazioni soggette a rilascio protetto, inclusa quella della serie 00 R3b. Ogni configurazione seleziona la propria operazione. Le firme ARB e RQ del pacchetto comune aggiornato sono state verificate. Questa verifica offline non avvia PixInsight e non attesta l’accettazione scientifica.

## BKL-051 · Sensibilità della dispersione al numero di flat

Per ogni pixel dei 60 flat abbiamo tolto a turno un fotogramma e ricalcolato la media. Abbiamo contato una sola volta ogni posizione in cui almeno una rimozione riduce di oltre il 90% la somma degli scarti quadratici dalla media. Due calcoli indipendenti, basati sui momenti interi e sulle differenze a coppie, concordano sui conteggi delle otto serie.

| Gruppo | Posizioni sopra soglia su 5.944.320 |
| --- | ---: |
| Serie 01, 02, 03 e 05 da dieci flat | 1.641–1.755 |
| Serie 06–09 da cinque flat | 410.938–411.761 |
| Serie da dieci suddivise per posizione pari o dispari nel contratto | 411.457–413.009 |

La suddivisione riproduce l’effetto con gli stessi dati. Le metà riutilizzano le osservazioni e non costituiscono una validazione esterna. Per misure gaussiane indipendenti e identicamente distribuite nel tempo, la frazione rimossa per indice prefissato segue una distribuzione Beta con parametri 1/2 e (n−2)/2. Le frazioni sommano a n/(n−1), quindi per cinque o dieci flat al massimo una supera il 90%. Moltiplicando la probabilità di coda per n e per il numero di pixel si ottengono circa 411.550 posizioni per cinque flat e 1.695 per dieci.

La numerosità condiziona fortemente il conteggio. Usare la stessa soglia per confrontare la qualità delle serie porterebbe a conclusioni fuorvianti. La concordanza con il modello non dimostra gaussianità e non identifica difetti. ARB e RQ hanno approvato la diagnostica offline. Maschere e criteri scientifici restano invariati.

## BKL-051 · Serie 01 interrotta e preparazione della serie 02

Il 18 dicembre R4 ha ammesso la serie 01 con C13 installato. Dopo la verifica delle copie, il supervisore non ha individuato il controllo della console di PixInsight. Il confronto numerico successivo ha verificato 11.888.640 valori delle mappe e 800 valori su cinque coppie. Mancano la verifica grafica finale e la prova dei codici di uscita. Le misure restano diagnostiche.

Il 19 dicembre R4 ha registrato la riconciliazione storica sotto blocco esclusivo, conservando i record originali. Non è stato registrato un rilascio ordinario. La verifica passiva della visibilità della console va eseguita prima della richiesta firmata e non sostituisce la lettura del contenuto.

Per la serie 02 sono stati verificati offline gli ingressi (72 casi), il supervisore con chiusura simulata (42 casi) e i controlli del mandato con orologio e cartelle simulati (15 casi). ARB e RQ hanno approvato questi componenti per la preparazione offline. Questi risultati precedono la prova nativa descritta di seguito.

Per BKL-046 restano aperte le verifiche indipendenti descritte sopra. Questi collaudi di BKL-051 non modificano i criteri di accettazione o le stime di BKL-046.

## BKL-051 · Effetto della scelta delle coppie di flat

Il 19 dicembre abbiamo confrontato il piano con tutte le 3.840 partizioni possibili all’interno delle otto serie C13. Con dieci flat si formano cinque coppie disgiunte. Con cinque flat si formano due coppie e si varia anche il fotogramma escluso. Per ogni coppia calcoliamo la metà della varianza campionaria della differenza dei pixel a pieno campo, sottraendo la media della differenza. Per ogni partizione riportiamo la media delle coppie in ADU². L’ampiezza percentuale è la differenza tra massimo e minimo divisa per la media di tutte le partizioni della serie, moltiplicata per cento.

| Serie | Flat | Partizioni | Minimo | Piano | Massimo | Ampiezza % |
|---|---:|---:|---:|---:|---:|---:|
| 01 | 10 | 945 | 118580,81 | 118632,67 | 118705,86 | 0,1054 |
| 02 | 10 | 945 | 119768,05 | 119814,23 | 119875,03 | 0,0893 |
| 03 | 10 | 945 | 109713,43 | 109790,41 | 109813,02 | 0,0907 |
| 05 | 10 | 945 | 135119,21 | 135206,71 | 135235,25 | 0,0858 |
| 06 | 5 | 15 | 118623,25 | 118690,76 | 118763,86 | 0,1185 |
| 07 | 5 | 15 | 122548,11 | 122595,02 | 122674,12 | 0,1028 |
| 08 | 5 | 15 | 121525,17 | 121586,41 | 121642,46 | 0,0965 |
| 09 | 5 | 15 | 113085,69 | 113223,54 | 113223,54 | 0,1218 |

Per la serie 02 il piano è vicino alla mediana, con 465 valori inferiori su 945. Nella serie 09 raggiunge il massimo. Le partizioni riusano i fotogrammi e i ranghi non misurano la significatività statistica. Una seconda enumerazione ha riprodotto i risultati dagli stessi numeratori. I 28 abbinamenti previsti coincidono con i momenti interi di riferimento. La struttura del campo e l’illuminazione possono influire sulla statistica. Il piano resta invariato. Guadagno e rumore di lettura fisico restano da qualificare.

## BKL-046 · NGC 1850, inversione delle zone di verifica

Abbiamo ripetuto il confronto di registrazione sulle stesse dieci visite MUSE. Per ciascun asse, entrambi i centroidi devono distare più di 12 pixel dal centro sullo stesso lato. Il segno + indica che stimiamo la traslazione mediana con almeno tre abbinamenti sul lato delle coordinate inferiori e la verifichiamo sul lato opposto. Il segno − inverte i lati. La tabella riporta lo scarto mediano in pixel prima e dopo la traslazione simulata. Tra parentesi compare il numero di sorgenti di verifica. Il trattino indica copertura insufficiente.

| Visite | X+ | X− | Y+ | Y− |
|---|---|---|---|---|
| 1–2 | 2,024 → 0,321 (8) | 2,266 → 0,455 (52) | 2,113 → 0,558 (25) | 2,293 → 0,512 (30) |
| 3–4 | 2,102 → 2,974 (1) | — | — | — |
| 5–6 | 0,889 → 0,098 (14) | 0,866 → 0,111 (63) | 0,909 → 0,105 (32) | 0,837 → 0,116 (35) |
| 7–8 | 1,028 → 2,419 (1) | — | — | 1,918 → 1,724 (2) |
| 9–10 | — | — | — | 0,491 → 0,214 (1) |

Le visite 1–2 e 5–6 sono le sole coppie valutabili in tutti e quattro i confronti e mostrano un miglioramento in ciascuno. I due peggioramenti riguardano verifiche su una sola sorgente. Per le visite 7–8 il risultato cambia segno tra le due partizioni valutabili. Il secondo calcolo condivide estrazione e proiezione WCS con il primo. I campioni si sovrappongono. Nessuna correzione è stata applicata.

ARB e RQ hanno approvato l’uso descrittivo di entrambe le analisi. Le impronte dei protocolli, degli script e dei risultati sono nel file di conoscenza. Restano aperte le validazioni scientifiche. Queste analisi offline non misurano la durata delle prove native residue.

## BKL-051 · Serie 02 di M51, 19 dicembre 2026

Dopo il collaudo del rollback e le revisioni ARB e RQ, il preflight ha verificato il mandato Owner e il launcher. R4 ha ammesso una sola esecuzione su DSG-Shared (prenotazione 435e1240-ec2a-44e2-800f-41e2e5d66fdd). Il supervisore ha acquisito la console della finestra originale durante la verifica. PixInsight è uscito con codice zero prima del rilascio ordinario R4.

Il ricalcolo offline sui dieci flat verdi ha confrontato 11.888.640 valori nelle mappe di media e varianza. Gli errori assoluti massimi sono rispettivamente 2,22 × 10⁻¹⁶ e 1,76 × 10⁻¹⁸. Le cinque coppie hanno superato 800 confronti. Lo scarto massimo per le statistiche con tolleranza è stato lo 0,686% del limite, arrotondato per eccesso.

Il campo BKL051.series02Native nel file di conoscenza registra le impronte del piano, del registro, dell’archivio di 656 file e del rapporto. Il ricalcolo verifica i valori senza autenticare retroattivamente la sessione originale. Restano aperti la serie 01 interrotta, le altre serie residue e la validazione fisica della calibrazione.

## 19 dicembre · BKL-051, preparazione della serie 03

ARB e RQ hanno approvato per uso offline due controlli aggiuntivi. L’archiviatore v3 ha riletto 656 file della serie 02, confrontando la richiesta iniziale, le evidenze grafiche, l’indice delle copie e i file sorgente. Ha respinto 12 alterazioni simulate delle impronte. L’ispettore visivo v2 ha respinto 11 casi negativi sullo storico R15. Per l’uso in diretta richiede anche il confronto con la prenotazione R4 attesa.

Queste verifiche non autenticano retroattivamente le firme e non autorizzano la chiusura di PixInsight. Il pacchetto offline v2 contiene 36 voci, compreso l’indice. La serie 03 ha poi superato il collaudo di rollback sulla replica.

ARB e RQ hanno approvato gli ingressi offline e il collaudo in replica. I 40 casi Node comprendono i controlli dello storico R4, del piano e dei riferimenti di revisione. PowerShell 5.1 ha accettato quattro casi e respinto i 49 casi negativi previsti con registro simulato. Il controllo conserva la disposizione storica della serie 01 e verifica separatamente il rilascio ordinario della 02. Dopo il rollback sulla replica e le revisioni abbiamo installato la serie 03, ottenuto il mandato Owner e superato il preflight. R4 ha ammesso e rilasciato la prova.

## 19 dicembre · BKL-046, sensibilità al raggio di abbinamento in NGC 1850

Su cinque coppie di visite MUSE, due assi e due versi, abbiamo confrontato la distanza mediana prima e dopo una traslazione stimata su almeno tre sorgenti dalla parte opposta del campo. Il margine centrale è di 12 pixel per lato. Le celle indicano quanti confronti migliorano sul totale valutabile.

| Raggio massimo tra vicini reciproci | Verifica allo stesso raggio | Verifica fissa a 2 pixel |
|---|---|---|
| 2 pixel | 7/7 | 7/7 |
| 3 pixel | 10/12 | 9/11 |
| 4 pixel | 13/18 | 9/13 |

Solo sette confronti sono disponibili a tutti i raggi. Le due inversioni di segno tra 3 e 4 pixel interessano le visite 7–8 e 9–10, con una sola sorgente di verifica a 3 pixel. A verifica fissa entrambe scompaiono. Il raggio cambia quali sorgenti entrano nel confronto e seleziona direttamente gli scarti iniziali. I campioni si sovrappongono.

Il secondo calcolo ha verificato 60 righe usando una matrice delle distanze e mediane su array. Condivide estrazione e proiezione WCS con il primo. ARB e RQ hanno approvato l’uso esplorativo. Nessuna correzione applicata, nessun raggio ottimale stabilito. Le impronte sono in BKL046.ngc1850RadiusSensitivity e BKL051.series03Offline.

## 19 dicembre · BKL-051, cadenza delle esposizioni di M51

Abbiamo contato terne senza esposizioni in comune entro ciascun blocco di 17 e 27 immagini. La finestra include entrambi gli estremi e misura il tempo fra il primo e il terzo DATE-OBS. Ogni riga ricalcola gli abbinamenti sugli stessi dati.

| Finestra massima per terna | Terne disgiunte complessive |
| --- | ---: |
| 10 minuti | 0 |
| 15 minuti | 13 |
| 20, 30, 45 o 60 minuti | 14 |

A 20 minuti, prima finestra campionata che raggiunge il massimo, le 31 e 38 terne possibili nei due blocchi ne offrono rispettivamente 5 e 9 disgiunte. Eliminando una qualsiasi delle 44 esposizioni e ricomponendo le terne ne restano almeno 13. Il confronto con una ricerca esaustiva su 1.860 casi sintetici ha verificato il conteggio massimo. Per valutare il moto servono ancora le posizioni misurate nelle immagini e i controlli astrometrici.

## 19 dicembre · BKL-046, influenza dei singoli abbinamenti in NGC 1850

Con raggio di 3 pixel abbiamo rimosso ogni volta un abbinamento dalla stima e uno dalla verifica. Abbiamo ricalcolato la traslazione mediana per coordinata mantenendo fissi gli altri abbinamenti. Il beneficio misura la riduzione della distanza mediana sulle stelle di verifica rimaste.

Solo 8 direzioni su 20 disponevano di almeno quattro abbinamenti di stima e due di verifica. Il beneficio resta positivo nelle 6.336 combinazioni correlate, tra 1,542 e 1,846 pixel nelle visite 1–2 e tra 0,713 e 0,829 nelle visite 5–6. Le altre tre coppie di visite restano senza valutazione per questa prova. Il risultato dipende dalla selezione iniziale per distanza e non misura l’accuratezza assoluta.

ARB e RQ hanno approvato entrambe le analisi per uso esplorativo. Nessuna correzione applicata alle immagini, accettazione scientifica ancora aperta.

## M31 e NGC 1850, verifiche esplorative del 19 dicembre

Su M31 abbiamo confrontato tre coppie che condividono le epoche di osservazione. Con un raggio di 1″, su 36 siti per livello abbiamo ritrovato in tutte le coppie 0 sorgenti simulate a 5.000, 26 a 20.000 e 33 a 80.000. I controlli vuoti e costanti non hanno prodotto recuperi. La terza epoca era già nota.

A 5.000, 22 siti su 36 conservano un intorno valido di 9 × 9 pixel nelle tre epoche. Il controllo retrospettivo dei picchi su 7 × 7 pixel non equivale alla corrispondenza angolare e non permette di attribuire le perdite alla maschera.

Su NGC 1850 abbiamo esteso la prova a tutte le direzioni mantenendo fissi i picchi di verifica e omettendo a turno un abbinamento di stima. Delle 20 direzioni, 11 hanno dati sufficienti. In 9 il beneficio resta positivo, in una resta negativo e in una cambia segno. Le omissioni sono correlate. Il risultato negativo riguarda le visite 7–8 e quello variabile le visite 9–10 sull’asse Y.

ARB e RQ hanno approvato la pubblicazione esplorativa. Entrambe le validazioni scientifiche restano aperte.

## BKL-051, verifica astrometrica esplorativa di M27 del 21 dicembre

Dal [catalogo Gaia DR3 dell’ESA](https://gea.esac.esa.int/archive/) abbiamo selezionato 10.907 sorgenti con G < 17, RUWE < 1,4 e moti propri disponibili. Abbiamo propagato le posizioni linearmente all’epoca 2026,665. Prima della stima affine abbiamo riservato 2.799 sorgenti alla verifica, selezionando gli identificativi decimali il cui SHA-256 ha primo byte inferiore a 64.

Dopo aver congelato le soluzioni ed escluso i picchi usati nella stima, abbiamo trovato da 29 a 205 abbinamenti reciproci per posa su 30 delle 32 immagini. Due pose blu Est avevano picchi insufficienti. I quattro controlli traslati di 30″ lungo ciascun asse nei due versi hanno dato al massimo sette abbinamenti per controllo. La verifica con Astropy WCS e matrici complete delle distanze ha riprodotto gli abbinamenti.

Le mediane delle quattro pose blu Ovest vanno da 1,25″ a 1,71″. I residui riguardano solo gli abbinamenti entro 3″. La selezione limita la coda della distribuzione e impedisce di dedurre l’accuratezza assoluta. La causa della differenza resta aperta. ARB e RQ hanno approvato la pubblicazione esplorativa. Restano aperte la validazione fotometrica e quella scientifica.

## BKL-051, sottrazione temporale e moto simulato su M27 del 21 dicembre

Per ciascun filtro verde e rosso abbiamo sottratto dalle ultime cinque pose un riferimento comune ricavato dalla mediana delle prime cinque. Abbiamo usato il bias di ottobre e il flat di marzo, senza dark. La convoluzione incrociata applica a ciascuna immagine il profilo stellare globale stimato sull’altra. Con questa correzione il 90° percentile dei massimi residui assoluti presso le stelle di verifica è diminuito anche dopo normalizzazione per la dispersione robusta, in 8 confronti su 8 valutabili. Due pose verdi avevano solo 12 e 11 stelle utili contro le 15 richieste.

### Ricerca di tracce nelle cinque pose rosse da 600 secondi

Abbiamo simulato una sola velocità di (+0,60, +0,30) pixel al minuto. Il modello gaussiano integra lo spostamento durante la posa senza rumore aggiuntivo. Su 120 posizioni della griglia, 86 avevano copertura completa, incluse 23 di controllo. Abbiamo confrontato i risultati della ricerca a coordinate note con quelli del collegamento che usa solo i picchi e i tempi. I totali di recupero coincidono per livello.

| Conteggi integrati simulati | Traiettorie idonee | Sottrazione semplice | Convoluzione incrociata |
|---|---:|---:|---:|
| 10.000 | 22 | 3 | 20 |
| 30.000 | 20 | 19 | 19 |
| 90.000 | 21 | 21 | 21 |

Il collegamento cerca moti lineari da 0,15 a 2 pixel al minuto su almeno quattro pose, con residui fino a 3 pixel. Abbiamo valutato le tracce rispetto alle coordinate simulate solo dopo il collegamento. A 30.000 conteggi i due metodi hanno recuperato 18 traiettorie in comune.

Senza iniezioni il collegamento ha prodotto 280 tracce con la sottrazione semplice e 81 con la convoluzione incrociata. Con le iniezioni ne ha prodotte rispettivamente 321 e 147. Le tracce senza classificazione richiedono un controllo indipendente. Il riferimento condiviso, la soglia globale di 7 sigma stimata dalla MAD, il singolo moto e la selezione delle posizioni limitano il confronto. Non abbiamo misurato un tasso di falsi positivi accertati né la completezza su asteroidi reali. ARB e RQ hanno approvato la pubblicazione esplorativa.

### Persistenza e sensibilità al moto simulato

Abbiamo riportato le 328 rilevazioni delle 81 tracce nelle coordinate del sensore. Nessuna traccia resta interamente entro due pixel dalla propria mediana sul sensore. Per 48 tracce almeno il 75% delle rilevazioni cade entro 5″ da una sorgente Gaia, anche diversa tra le pose. Tra i 119 ordinamenti temporali alternativi, 28 producono almeno 81 tracce. Il confronto è descrittivo.

In 233 delle 328 posizioni troviamo un picco entro tre pixel nelle cinque pose precedenti, oltre sette volte la dispersione robusta locale sopra il fondo. Segnalando a posteriori le tracce con almeno tre posizioni persistenti, 21 delle 81 restano senza segnalazione. Sul primo moto simulato la regola conserva tutti i 60 recuperi su 63 iniezioni idonee.

Abbiamo fissato la regola prima di quattro ulteriori prove, spostando la griglia e variando insieme velocità, distribuzione dei flussi e rumore di Poisson a guadagno unitario. Sulle stesse cinque immagini rosse i recuperi passano da 205 a 204 su 246. La perdita riguarda il moto (+0,25, −0,45) pixel al minuto a 30.000 conteggi. Nessun abbinamento negli 86 controlli a flusso nullo. A 10.000 conteggi i recuperi variano da 2/22 a 19/21. Il fondo comune e le variazioni simultanee impediscono di isolare la causa. Manteniamo la persistenza come segnalazione senza esclusione automatica. ARB e RQ hanno approvato la pubblicazione esplorativa.

## BKL-051, previsione della quarta posa di Apophis

Abbiamo riletto 24 immagini LCO nelle richieste 2417312, 2417313, 2417314, 2419463, 2419567 e 2419568. Per ogni sequenza abbiamo stimato il moto lineare dalle prime tre pose. Il confronto con le effemeridi topocentriche archiviate di [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/) è avvenuto dopo aver congelato le previsioni.

Su 92 previsioni, 56 individuano un solo picco entro 3″ nella quarta posa, 36 nessuno. In ogni sequenza una traiettoria è compatibile con Apophis entro 3″ in tutte le pose. Lo scarto fra posizione prevista ed effemeride alla quarta posa va da 0,055″ a 0,427″. Le altre 50 associazioni univoche richiedono classificazione.

Tre delle sei traiettorie compatibili e tutte le altre 50 restano entro due pixel dalla posizione iniziale sul sensore. Scartare i picchi solo per questo criterio farebbe perdere tre recuperi reali. Nei ritagli di 13 × 13 pixel la quota di segnale positivo concentrata nel pixel più luminoso, dopo sottrazione del fondo e prendendo la mediana delle quattro pose, varia da 0,035 a 0,076 per le sei compatibili e da 0,305 a 0,932 per le altre. Il campione retrospettivo su campi noti non convalida una soglia di esclusione.

## BKL-046, trasferimento fra quadranti di NGC 1850

Abbiamo stimato la traslazione in un quadrante e valutato quello diagonalmente opposto, escludendo una fascia di 12 pixel per lato su ciascun asse. Solo cinque dei venti confronti hanno copertura sufficiente. Nelle coppie di visite 1–2 e 5–6 migliorano entrambi i versi valutabili. Nella coppia 9–10 il solo confronto valutabile peggiora di 0,17 pixel. Per 3–4 e 7–8 mancano dati sufficienti. I versi reciproci condividono le osservazioni. Nessuna correzione applicata.

ARB e RQ hanno approvato la pubblicazione esplorativa di entrambi i controlli. La validazione scientifica resta aperta.

## BKL-051, fotometria differenziale alla posizione di AT 2023yvj

Per le tre esposizioni LCO in filtro rp abbiamo misurato il flusso alla posizione nota della nova, mantenendo fisso il centro anche in assenza di un massimo rilevato. Le somme sono corrette per il fondo locale in un anello da 16 a 21 pixel e riportate alla scala di conteggi della posa del 3 dicembre 2023. I valori sono arrotondati.

| Raggio in pixel | 6 dicembre | 7 dicembre | 8 dicembre |
|---:|---:|---:|---:|
| 5 | 23.449 | 9.142 | 2.806 |
| 8 | 38.424 | 15.699 | 4.907 |
| 12 | 45.754 | 19.257 | 6.643 |

Per ogni apertura, 119 dei 184 controlli hanno copertura valida nelle tre epoche. In ciascun confronto fra date consecutive, al massimo uno dei 119 controlli mostra un calo almeno altrettanto marcato. I controlli condividono immagini e riferimento, e le aperture sono correlate. I ranghi descrivono il campo senza fornire una significatività statistica. La misura dell’8 dicembre alla posizione nota non implica il superamento della soglia di rilevazione autonoma. Nessuna calibrazione in magnitudini. ARB e RQ hanno approvato la pubblicazione esplorativa.

## BKL-051, verifica della fotometria su SN 2023ixf in M101

Abbiamo mantenuto le aperture e l’anello di fondo usati su M31. Delle 184 posizioni di confronto, 48 sono valide in tutte le cinque sottrazioni. Il 21 maggio 2023, nelle esposizioni da 120,228 e 15,233 secondi, il segnale differenziale alla posizione nota supera tutti i controlli in ciascuna apertura con entrambi i riferimenti.

| Riferimento | Rapporto seconda/prima posa del 21 maggio | Intervallo osservato omettendo una stella alla volta |
|---|---:|---:|
| 14 aprile | 1,196–1,234 | 1,189–1,240 |
| 13 maggio | 1,186–1,195 | 1,176–1,195 |

Per ciascun riferimento abbiamo individuato 21 stelle comuni alle due esposizioni, escludendo quelle entro 50 pixel dalla supernova. I 126 rapporti ottenuti con le omissioni singole a registrazione e profili fissi misurano la sensibilità della normalizzazione. Gli estremi non sono intervalli di confidenza.

**Anomalia aperta.** Nella differenza del 13 maggio rispetto al 14 aprile il residuo vale −390, −770 e −1.259 conteggi sulla scala di aprile per raggi di 5, 8 e 12 pixel. A 8 pixel è inferiore a tutti i 48 controlli. Le scale ricavate dalle stelle fra le due esposizioni del 21 maggio differiscono di circa un ordine di grandezza. I confronti condividono immagini e non dimostrano un aumento calibrato della luminosità. ARB e RQ hanno approvato la pubblicazione esplorativa.

### BKL-046 e BKL-051, verifica del residuo di M101

Abbiamo invertito il ruolo dei due riferimenti e confrontato la mediana dell’anello con un piano stimato sugli stessi pixel. Rimangono 46 controlli comuni dei 48 iniziali. Le due direzioni, i due fondi e i tre raggi danno 12 misure correlate, tutte negative alla posizione nota. Da zero a quattro controlli su 46 hanno un residuo altrettanto basso o inferiore, secondo la configurazione.

Il prodotto delle scale diretta e inversa è 1,000000996. Per riportare la differenza inversa sulla scala di aprile abbiamo cambiato segno e diviso per la scala diretta. La conversione è approssimata per le diverse griglie di interpolazione. Il segno persiste, mentre il rango varia. La causa resta aperta. ARB e RQ hanno approvato la pubblicazione esplorativa senza applicare correzioni.

Le funzioni offline per [previsione del moto](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/895) e [fotometria differenziale](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/896) sono integrate in main. Non avviano PixInsight e non rilasciano autorizzazioni scientifiche.

### M101, sensibilità alla registrazione e alla forma delle stelle

Per la differenza di maggio rispetto ad aprile abbiamo omesso una stella alla volta su 100 abbinamenti. Abbiamo poi combinato le mediane iniziali e gli estremi osservati per i due spostamenti e le due larghezze gaussiane. Le 81 combinazioni sono prove di sensibilità locale. Non rappresentano 81 osservazioni indipendenti né intervalli di confidenza. Il residuo a 8 pixel resta fra −772 e −768 conteggi e inferiore a tutti i 48 controlli.

Abbiamo ricavato un profilo empirico da 25 stelle per immagine. Le maschere più estese lasciano 43 controlli confrontabili fra i due metodi. A 8 pixel il residuo alla posizione nota passa da −770 conteggi con profili gaussiani a −612 con profili empirici. La mediana dei residui assoluti sui controlli passa invece da 268 a 275 conteggi. L’attenuazione locale non giustifica una preferenza su tutto il campo. La causa del residuo resta aperta. ARB e RQ hanno approvato la pubblicazione esplorativa.

### BKL-051 · M27 · sensibilità della traccia 57 ai pixel del sensore

Su 16 pose di verifica, 757 delle 774 posizioni selezionate nelle prime 16 ricorrono almeno 12 volte e 674 ricorrono sempre. Nell'area comune ricorrono 743 posizioni su 760 e zero in ciascuno dei quattro controlli traslati di 11 pixel. Delle 328 osservazioni, 16 su 11 tracce distano al massimo 2 pixel dalla mappa.

Abbiamo scelto a posteriori la traccia 57 perché le sue quattro osservazioni sono vicine a tre posizioni distinte. Dopo aver riprodotto i picchi e gli 81 collegamenti, abbiamo sostituito in memoria i tre pixel nelle ultime cinque pose rosse con la mediana dei quattro vicini assiali dopo la sottrazione del bias. Abbiamo ricalcolato la soglia per ogni variante. Nessuno dei quattro picchi resta entro 3 pixel e scompare solo la traccia 57. Nei quattro controlli traslati restano gli 81 collegamenti e i quattro picchi originali.

ARB e RQ hanno approvato la pubblicazione esplorativa. Il confronto misura la sensibilità alla sostituzione congiunta. La causa fisica resta da identificare. Nessuna maschera permanente o accettazione scientifica.

### BKL-051 · M27 · confronto appaiato prima e dopo la sostituzione

Ciascuno dei sette sottoinsiemi non vuoti dei tre pixel elimina solo la traccia 57. Sostituendo in memoria tutti i 774 siti della mappa congelata si perdono 11 collegamenti preesistenti e ne compaiono 4. Restano 74 tracce contro 81 iniziali. La natura delle tracce resta indeterminata.

Abbiamo simulato il passaggio sui siti alla terza esposizione prima della correzione. Delle 233 traiettorie, 176 rispettano i criteri di copertura e saturazione. Nessuna coincidenza nei 49 controlli a flusso zero o nei confronti senza iniezione.

| Flusso simulato | Valutabili | Recuperi senza sostituzione | Recuperi con sostituzione | Perse | Guadagnate |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 000 | 42 | 36 | 37 | 2 | 3 |
| 30 000 | 42 | 41 | 40 | 1 | 0 |
| 90 000 | 43 | 43 | 43 | 0 | 0 |

I due rami recuperano 120 segnali su 127 ciascuno, 117 in comune. Quattro sfuggono a entrambi. Il confronto esplorativo revisionato da ARB e RQ usa un solo vettore di velocità, siti selezionati sulla mappa, nessun rumore aggiunto e soglie ricalcolate. I totali uguali non dimostrano equivalenza o completezza generale. La maschera rimane esclusa dalla procedura operativa.

### BKL-046 · M101 · distribuzione dei controlli fotometrici

Dei 43 controlli comuni alle tre aperture, 23 si trovano a nord-ovest, 16 a sud-ovest, 4 a nord-est e nessuno a sud-est del bersaglio. Escludere il sud-est ripete quindi il campione completo.

Per ciascun controllo abbiamo sottratto il valore assoluto del residuo gaussiano da quello empirico. Un valore negativo indica un residuo minore con il profilo empirico. La tabella riporta la mediana delle differenze appaiate.

| Raggio in pixel | Tutti | Senza nord-ovest | Senza sud-ovest | Controlli migliorati su 43 |
| --- | ---: | ---: | ---: | ---: |
| 5 | −1,97 | −6,35 | +3,35 | 23 |
| 8 | +1,16 | −9,52 | +15,62 | 20 |
| 12 | +5,01 | −4,89 | +12,63 | 19 |

Il segno della mediana dipende dalla regione esclusa. La distribuzione dei controlli limita la possibilità di scegliere un profilo per tutto il campo. Revisione ARB e RQ limitata alla pubblicazione diagnostica.

### BKL-051 · M27 · sensibilità al moto e prova a velocità nota

Le cinque simulazioni condividono 123 segnali e 47 controlli a flusso zero. Ogni traiettoria attraversa una posizione della mappa congelata alla terza esposizione. Le prove riutilizzano lo stesso fondo e gli stessi siti, senza aggiungere rumore. Direzione e velocità variano insieme in parte dei confronti.

| Moto in pixel/minuto (x, y) | Tracce su 123 senza sostituzione | Con sostituzione di 774 siti |
| --- | ---: | ---: |
| (+0,6, +0,3) | 116 | 116 |
| (−0,6, −0,3) | 108 | 116 |
| (−0,3, +0,6) | 116 | 113 |
| (+0,2, 0) | 116 | 115 |
| (0, −1,6) | 79 | 79 |

Nello scenario veloce entrambi i rami recuperano 0/41 a 10 000 unità, 40/42 a 30 000 e 39/40 a 90 000. Per i 41 segnali deboli nessuna traiettoria presenta picchi entro 3 pixel in almeno quattro pose nel ramo originale. Il collegamento richiede almeno quattro osservazioni. Nessuna coincidenza di traccia nei controlli.

Abbiamo quindi mediato le immagini differenza senza sostituire i pixel, traslandole secondo il moto noto verso la terza epoca. A 10 000 unità ci sono 36 coincidenze su 41, di cui 6 già presenti senza iniezione. Nella media senza iniezione ci sono 1 193 picchi e 6 coincidenze sui 47 controlli a flusso zero. Omettendo una posa alla volta, a supporto comune e soglia ricalcolata, le nuove coincidenze deboli sono rispettivamente 31, 30, 11, 29 e 27.

Il risultato dipende dalla posa in cui il passaggio sui siti è imposto. Questa prova a velocità nota, scelta dopo aver visto i risultati, non misura la completezza di una ricerca alla cieca. ARB e RQ hanno approvato la sola pubblicazione esplorativa.

### BKL-051 · M27 · prova lontano dalle posizioni ricorrenti

Su 540 posizioni iniziali, 380 centri distano oltre 15 pixel dai 774 siti della mappa congelata in tutte le pose. Rimangono 308 posizioni valide. A moto (0, −1,6) pixel/minuto, il collegamento fra singole pose non recupera nessuno dei 79 segnali da 10 000 unità. Nella somma lungo il moto, contiamo una coincidenza nuova quando un picco compare entro 3 pixel dalla posizione prevista solo dopo l'iniezione. Sulle stesse immagini confrontiamo la media delle cinque pose con quella dei quattro valori minori per pixel.

| Flusso | Siti | Moto esatto, media | Moto esatto, senza massimo | Otto moti, media | Otto moti, senza massimo |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 75 | 0 | 0 | 0 | 0 |
| 10 000 | 79 | 26 | 72 | 29 | 75 |
| 30 000 | 75 | 69 | 72 | 68 | 71 |
| 90 000 | 79 | 79 | 79 | 76 | 77 |

Le ultime due colonne riportano l'unione degli otto moti con errori di ±0,1 o ±0,2 pixel/minuto lungo un asse alla volta, escluso il moto esatto. Una corrispondenza in qualunque controllo della stessa unione esclude il sito dal conteggio delle nuove coincidenze. Nel gruppo debole, togliendo il massimo si aggiungono 46 siti senza perdite in entrambi i confronti. A 30 000 si perde invece un sito e se ne guadagnano quattro.

Con moto esatto i picchi senza iniezione passano da 1 187 a 599 e le coincidenze preesistenti da zero a due. Nell'unione restano sei coincidenze preesistenti per metodo, distribuite diversamente. Le soglie sono ricalcolate e le otto ricerche sono correlate. Il confronto a posteriori sullo stesso campo non misura il tasso generale di falsi positivi. ARB e RQ hanno approvato la pubblicazione esplorativa. Nessuna scelta operativa.

### BKL-051 · Apophis · confronto a posizione nota su 24 immagini LCO

Per ogni visita abbiamo allineato quattro pose alle posizioni topocentriche JPL calcolate a metà esposizione. La griglia di 48 controlli segue lo stesso moto con scarti di 35 secondi d'arco fra posizioni adiacenti. Abbiamo escluso le aperture e gli anelli di fondo con campioni mancanti o mascherati. Dopo la normalizzazione alla dispersione robusta di ciascuna immagine e la sottrazione del fondo locale abbiamo confrontato la media di quattro valori e quella dei tre minori per pixel.

Il segnale entro 3 secondi d'arco supera tutti i controlli validi in ogni visita con entrambi i metodi. Il contrasto è lo scarto dalla mediana dei controlli diviso per la loro deviazione assoluta mediana moltiplicata per 1,4826. Non è una misura di significatività statistica.

| Visita | Controlli validi | Contrasto medio su quattro pose | Contrasto senza massimo |
| --- | ---: | ---: | ---: |
| 2417312 | 39 | 75,75 | 54,73 |
| 2417313 | 40 | 48,69 | 48,98 |
| 2417314 | 45 | 57,92 | 69,33 |
| 2419463 | 41 | 91,31 | 77,20 |
| 2419567 | 43 | 115,18 | 113,24 |
| 2419568 | 47 | 83,62 | 76,10 |

Escludere il massimo riduce il segnale di Apophis in tutte le visite e migliora il contrasto in due. Una seconda implementazione con proiezione gnomonica inversa e interpolazione SciPy conferma gli stessi controlli e valori di apertura entro 2,2 × 10⁻⁸ unità normalizzate. ARB e RQ hanno approvato la pubblicazione esplorativa. Il confronto mirato su quattro pose non convalida la ricerca alla cieca né il modulo a cinque pose della PR #899.

### BKL-051 · Apophis · controllo del 14 marzo 2021 su due strumenti

Dalla prima pagina dell'[archivio LCO](https://archive-api.lco.global/frames/?OBJECT=Apophis&REDUCTION_LEVEL=91&start=2021-03-14&end=2021-03-15&limit=100) abbiamo selezionato, in ordine temporale per richiesta, le pose agli indici 0, 5, 10, 15 e 20. Questi dati precedono di un giorno le sei visite usate per studiare la forma. Le due serie provengono dallo stesso sito e sono quasi simultanee.

Le prime tre pose determinano la previsione lineare. Sulle prime quattro calcoliamo la mediana della frazione di segnale positivo nel pixel più luminoso di un ritaglio di 13 × 13 pixel dopo sottrazione del fondo. La soglia fissata prima della misura è 0,15. Il quinto punto era escluso sia dalla previsione sia dal filtro di forma. Gli abbinamenti geometrici della quinta posa erano già calcolati quando abbiamo congelato il catalogo prima di consultare [JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html).

| Richiesta | Strumento | Ipotesi con quarto e quinto punto univoci | Selezionate per forma | Scarto quinta misura da JPL |
| --- | --- | ---: | ---: | ---: |
| 2416588 | kb98 | 13 | 1 | 0,096″ |
| 2416591 | kb81 | 9 | 1 | 0,285″ |

Tutte le 22 ipotesi hanno un quinto abbinamento entro 3″ dalla previsione. Solo le due selezionate sono entro 3″ dalle effemeridi topocentriche in tutte e cinque le pose. In 19 delle 20 ipotesi escluse il picco occupa lo stesso pixel del sensore nelle cinque pose. Questo controllo a posteriori lascia le 20 ipotesi senza classificazione. Il campione mirato e la soglia derivata da osservazioni precedenti limitano la generalizzabilità. ARB e RQ hanno approvato la sola pubblicazione esplorativa.

### BKL-051 · R08 · campionamento delle due traiettorie su cinque pose

Abbiamo applicato il modulo della PR #899 alle due ipotesi selezionate per forma. La traiettoria lineare usa le prime tre misure. Gli scarti fra previsione e quinta misura sono 0,577″ e 0,493″. Questi scarti confrontano la previsione interna con la misura, mentre la tabella precedente confronta la misura con JPL.

Dopo la registrazione su una griglia di 1″ per pixel abbiamo confrontato la media di cinque pose con la media dei quattro valori minori per pixel. Il segnale è misurato entro 3″, con fondo locale fra 9″ e 13″. Il controllo numerico con SciPy riproduce il supporto valido e le intensità combinate entro 1,5 × 10⁻¹⁴ unità normalizzate.

| Richiesta | Controlli validi | Segnale medio | Massimo dei controlli | Segnale senza massimo | Massimo dei controlli dopo esclusione |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2416588 | 48 | 35,62 | 225,07 | 33,77 | 7,76 |
| 2416591 | 41 | 51,00 | 255,63 | 49,16 | 3,46 |

Con la media semplice lo stesso controllo (indice 23, 35″ a ovest) supera il bersaglio in entrambe le visite. Escludendo il massimo per pixel diminuisce anche il segnale di Apophis, ma nessun controllo lo supera. Il confronto riguarda due sequenze già esaminate e una selezione mirata. Nessuna scelta automatica del metodo.

### BKL-051 · Riproducibilità della concentrazione del picco

Su 32 immagini FITS (quattro per ciascuna delle otto visite), il modulo della PR #902 riproduce le 312 misure delle 78 ipotesi senza scarti. Le mediane concordano entro 1e-12. Il confronto verifica la riproducibilità del calcolo. Resta da validare la classificazione su dati indipendenti.

### BKL-046 · Interruzione dell'iscrizione MGC

Con SCM simulato, i quattro ruoli hanno respinto 16 casi con file preesistenti (richiesta, conferma, disponibilità e prova) prima di avviare il ruolo interessato. In altri tre casi la prova ARB è stata respinta per un ruolo diverso. In tutti i casi la replica ha rimosso le registrazioni in ordine inverso e ha segnalato la necessità di riconciliazione. ARB e RQ hanno approvato la diagnosi offline. La qualifica del servizio reale resta separata.

### BKL-051 · R08 · Trasferimento su COJ fs01 in banda ip

Il 12 marzo 2021 l'archivio LCO registra 22 pose di Apophis senza numero di richiesta. Abbiamo usato le pose agli indici cronologici 0, 5, 10, 15 e 20. Gli identificativi sono nel file di conoscenza. Abbiamo fissato i candidati prima del confronto con le effemeridi topocentriche JPL Horizons (99942, ICRF, centro esposizione).

Delle 121 triple, tre hanno un quarto punto univoco entro 3″. Tutte e tre superano il filtro di concentrazione mediana ≤ 0,15. Fra queste, solo una trova il quinto punto entro 3″ dalla previsione ottenuta dalle prime tre pose. Gli scarti da JPL sono 0,0680″, 0,2564″, 0,0691″, 0,0426″ e 0,0142″. Le altre due restano senza classificazione.

La ripetizione sugli stessi FITS ha prodotto JSON identici. ARB e RQ hanno approvato la pubblicazione diagnostica. In questa sequenza il filtro di forma da solo non discrimina le tre ipotesi. La prova mirata non misura il tasso generale di falsi positivi.

### BKL-051 · R08 · Pose intermedie e rischio di esclusione di una sorgente reale

Per ogni visita abbiamo mantenuto le previsioni lineari dalle prime tre misure originali e cercato un solo punto entro 3″ nelle pose agli indici 2, 7, 12 e 17. Queste immagini appartengono alle stesse visite, ma non hanno contribuito al calcolo delle traiettorie.

| Visita | Ipotesi | Quattro abbinamenti univoci | Anche compatibili con JPL in tutte le pose | Controlli traslati coperti |
| --- | ---: | ---: | ---: | ---: |
| 2416588 | 13 | 12 | 1 | 544 |
| 2416591 | 9 | 9 | 1 | 411 |
| COJ fs01 | 3 | 1 | 1 | 109 |

Su 100 previsioni si contano otto mancate corrispondenze e nessuna ambiguità. Le tre traiettorie che superano sia il filtro di forma sia le quattro verifiche intermedie coincidono con quelle associate ad Apophis. Nessuno dei 1.064 controlli traslati coperti ha quattro abbinamenti univoci. I controlli spaziali non escludono artefatti correlati al sensore.

**Criterio di regressione.** Nella visita 2416588 il massimo associato ad Apophis cade sullo stesso pixel intero nelle prime quattro pose originali. Una regola che lo scarti per questo solo motivo fallisce il caso di regressione. Conservare posizione sul sensore, profilo e corrispondenze astrometriche come evidenze distinte. ARB e RQ hanno approvato la pubblicazione offline dopo il riesame delle misure. La ripetizione ha prodotto risultati identici.

### BKL-046 e BKL-051 · Sensibilità del flusso di SN 2023ixf al profilo stellare

Dopo aver riprodotto il confronto precedente all'evento, abbiamo usato le stesse impostazioni per quattro coppie di M101. Le percentuali misurano il cambiamento del flusso differenziale al bersaglio passando dal profilo gaussiano a quello empirico, diviso per il valore assoluto della misura gaussiana. Le ultime tre colonne contano le posizioni con residuo assoluto minore su 41 controlli comuni alle dodici combinazioni.

| Riferimento | Osservazione | 5 px | 8 px | 12 px | Migliorati a 5 px | a 8 px | a 12 px |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 60748941 | 60973896 | +17,53% | +4,96% | +0,63% | 19 | 19 | 21 |
| 60748941 | 60976741 | +20,75% | +5,64% | +0,68% | 16 | 16 | 16 |
| 59851304 | 60973896 | −4,73% | −2,45% | −0,45% | 28 | 27 | 29 |
| 59851304 | 60976741 | −4,32% | −2,32% | −0,34% | 31 | 26 | 25 |

La variazione cambia segno fra il riferimento di maggio (60748941) e quello di aprile (59851304). A 12 pixel il flusso al bersaglio cambia meno, ma in una combinazione migliorano solo 16 controlli su 41. Il riuso delle immagini limita il confronto alla sensibilità del metodo. ARB e RQ hanno approvato la pubblicazione offline. Nessuna selezione automatica del profilo.

### BKL-051 · R08 · Proiezione su epoche escluse dal calcolo

La PR #903 calcola le posizioni a partire dalle tre misure iniziali senza consultare il catalogo della posa di verifica. Sulle 25 ipotesi e quattro pose intermedie per ipotesi, le 100 liste coincidono con quelle del calcolo precedente (92 univoche, otto vuote). Lo scarto numerico massimo arrotondato di 1,119 microsecondi d'arco misura la concordanza dei calcoli. Per valutare l'accuratezza astrometrica serve il confronto separato con JPL.

### BKL-051 · F06 · Controlli prima delle firme 06g2

Il controllo offline ricostruisce in memoria il piano 06g1 con identica impronta, verifica dodici casi negativi e respinge il gruppo di ricevute 06g1 nel contesto 06g2. Al controllo mancavano le nuove ricevute. Nessun piano emesso e nessuna ammissione richiesta.

Nel testimone Qt 6.8.3 la scheda verticale consente la selezione, ma non espone ExpandCollapse. Su una scheda disabilitata da Qt, Windows UI Automation riporta IsEnabled vero e Select cambia comunque la selezione. Nei casi con scheda già selezionata, duplicata, PID atteso errato o scadenza superata il testimone non cambia scheda. Nel caso ordinario si verifica una transizione e il testo in sola lettura contiene il codice univoco atteso.

**Decisione.** Escludere la selezione automatica che si affida a IsEnabled per stabilire se la scheda sia abilitata. Il testimone misura un limite della replica e non dimostra il comportamento di PixInsight, il cui file Qt6Core riporta 6.8.9.0. La candidata resta invariata. ARB e RQ hanno riesaminato la diagnosi offline.

### BKL-051 · F06 · Controllo aritmetico e sensibilità delle coppie 06g1

Il tentativo resta STOPPED_NO_RETRY. Le richieste e le risposte conservate nei cinque scambi coincidono tra le due copie archiviate. Le risposte attestano la conservazione dei record e mantengono falsa l'accettazione dell'esecuzione.

Per le coppie CAL-062/063 e CAL-064/060 abbiamo confrontato il fotogramma intero e nove zone da 256 × 256 pixel. CAL-061 rimane nella serie completa. Per ciascuna regione abbiamo ricalcolato media, estremi e varianza campionaria per immagine sinistra, destra e differenza con segno. La libreria della PR #905 usa somme e quadrati interi su tutti i pixel e converte le frazioni esatte solo per il confronto finale. Medie ed estremi coincidono. Su 60 varianze normalizzate, 47 coincidono e 13 corrispondono al valore rappresentabile immediatamente adiacente in doppia precisione.

Per misurare la sensibilità alla scelta delle coppie, abbiamo enumerato le dieci coppie possibili e i 15 modi di formarne due disgiunte lasciando fuori un'immagine. Per ogni configurazione abbiamo calcolato la media delle due varianze spaziali delle differenze, in ADU². La configurazione originale vale 237.381,51 sull'immagine intera. Le 15 configurazioni vanno da 237.246,50 a 237.527,71, con mediana 237.385,19. Il rapporto fra escursione e valore originale è 0,1185% sul fotogramma e varia da 0,6479% a 1,4730% sulle nove zone. La libreria ha riprodotto i 150 valori ricavati con NumPy.

ARB e RQ hanno approvato la pubblicazione offline. Le immagini ricorrono in più configurazioni e le zone fanno parte del fotogramma. Il confronto non stima guadagno, rumore di lettura o incertezza della calibrazione. Nessun cambiamento del piano originale.

### BKL-046 e BKL-051 · M31 · Copertura insufficiente per il confronto dei profili

Il trasferimento del confronto M101 alla posizione nota di AT 2023yvj richiede che il bersaglio e almeno 30 controlli restino validi in tutte e tre le esposizioni e per i tre raggi. Sono disponibili 107 controlli comuni. Nell'esposizione 66370087 cinque pixel con codice BPM 8, finiti e non saturi, interessano 12 posizioni dopo interpolazione. Con la protezione di 41 × 41 pixel, 56 posizioni dell'anello di fondo vengono escluse. Il nucleo entro 12 pixel rimane integro.

Esito INSUFFICIENT_COVERAGE. Non abbiamo ridotto la protezione o escluso l'epoca. Il confronto non consente di scegliere fra profilo empirico e gaussiano. Il limite riguarda questa prova con maschera estesa e non modifica le precedenti misure con il protocollo originale. ARB e RQ hanno approvato la pubblicazione dell'esito negativo.

### BKL-051 · F06 · Verifica incrociata di sei serie archiviate

Il campione comprende i dieci tentativi con record terminale delle coppie conservato nelle directory `F06-sNN-*` e `F06-series-*` sul volume O. Abbiamo verificato le impronte degli ingressi, confrontato le copie di lavoro con quelle conservate e collegato ogni operazione alla propria prenotazione R4.

| Serie | Tentativi | Rilasci ordinari | Disposizioni storiche | Varianze identiche | Varianze adiacenti |
| --- | ---: | ---: | ---: | ---: | ---: |
| 00 | 3 | 1 | 2 | 95 | 55 |
| 01 | 1 | 0 | 1 | 109 | 41 |
| 02 | 1 | 1 | 0 | 115 | 35 |
| 03 | 1 | 1 | 0 | 106 | 44 |
| 05 | 3 | 1 | 2 | 117 | 33 |
| 06 | 1 | 0 | 1 | 47 | 13 |

Le ultime due colonne contano una volta sola ciascuna serie. La libreria della PR #905 verifica le varianze spaziali delle coppie rispetto alle frazioni esatte arrotondate in doppia precisione. Su 810 confronti, 589 coincidono e 221 distano un solo valore rappresentabile. Contando anche le ripetizioni, i valori sono 1.013 e 397 su 1.410.

Per ciascuna delle 20 mappe abbiamo ricalcolato tutti i 5.944.320 pixel dagli ingressi della serie completa. Gli scarti massimi assoluti sono inferiori a 1,46 × 10⁻¹¹ ADU per le medie e 1,06 × 10⁻⁸ ADU² per le varianze campionarie. Le ripetizioni delle serie 00 e 05 producono mappe con gli stessi pixel e record di misura delle coppie coincidenti. Restano 12 contenuti di mappa distinti.

ARB e RQ hanno approvato la pubblicazione diagnostica. Un rilascio ordinario riguarda il ciclo di esecuzione. La concordanza aritmetica non modifica le sei disposizioni storiche e non certifica la calibrazione scientifica.

### BKL-051 · F06 · Riferimenti per le serie 07, 08 e 09

Per ogni filtro (Green, L-Pro e Red) abbiamo calcolato le dieci coppie possibili fra cinque flat seguendo l'ordine della proposta. Nella serie 07 CAL-069 precede CAL-065. Per confrontare una prova futura occorre verificare le impronte delle sorgenti e rispettare l'ordine dei due ingressi, che determina il segno della differenza.

Per ciascuna coppia abbiamo misurato l'intero fotogramma e nove riquadri di 256 × 256 pixel. Due implementazioni numeriche concordano su media, varianza campionaria, minimo e massimo normalizzati per il primo ingresso, il secondo e la loro differenza. Condividono la decodifica XISF e la proposta. Le 900 combinazioni di coppia, regione e asse sono riferimenti offline. Il confronto con PixInsight resta aperto.

Archivio F06-oracle-070809-20261221. Il file verification.txt riporta il comando di verifica e l'esito per serie.

### BKL-046 · MGC · Identità del processo in uscita

In replica, per ciascuno dei ruoli ARB, RQ, deployment e operatore, abbiamo verificato la prova valida prima di variare un solo campo del record di uscita. Le modifiche a PID, istante di creazione, impronta del record ready e codice di uscita hanno prodotto 16 rifiuti su 16. Il simulatore ha rimosso i servizi in ordine inverso e ha mantenuto la richiesta di riconciliazione nel registro di prova.

Archivio MGC-original-exit-20261221. SCM simulato con chiavi effimere. La qualifica del servizio reale resta separata. ARB e RQ hanno approvato la documentazione diagnostica dei due esperimenti.

### BKL-051 · R07 · Quanto incide la scelta del riferimento

Abbiamo riutilizzato dieci immagini in filtro w delle visite 2416588 e 2416591 di Apophis. Per ogni visita abbiamo sottratto a ciascuna delle pose 3 e 5 i riferimenti 1 e 2, ottenendo quattro cataloghi. Abbiamo confrontato le due pose prima con lo stesso riferimento e poi incrociando i riferimenti nei due ordini. La tabella somma le associazioni univoche delle due visite. Una sorgente può contribuire più volte.

| Raggio | Coppie con riferimento comune | Coppie con riferimenti diversi | Gruppi nei quattro cataloghi di controllo | Gruppi nei quattro cataloghi M101 |
| --- | ---: | ---: | ---: | ---: |
| 0,5″ | 13 | 0 | 0 | 1 |
| 1″ | 14 | 0 | 0 | 1 |
| 2″ | 17 | 1 | 0 | 1 |
| 3″ | 18 | 6 | 1 | 1 |

Una traslazione stimata su 79 e 100 stelle comuni lascia invariate le 32 tabelle di associazione fra pose delle due visite. I residui mediani fra le stelle dopo la correzione sono 0,084″ e 0,086″. A 1″ le 14 associazioni con riferimento comune si perdono tutte incrociando i riferimenti. Questo risultato suggerisce di verificare la dipendenza dal riferimento prima di interpretare la persistenza.

La funzione compare_references in tools/scientific_transients/reference_stability.py riceve quattro cataloghi in ordine AX, AY, BX, BY, dove A e B sono i riferimenti e X e Y le osservazioni. Ogni riga contiene ref, obs e peaks. Il chiamante verifica provenienza, ordine temporale e registrazione. Il modulo richiede un vicino unico in entrambe le direzioni per ciascuna delle sei coppie e controlla che i sei abbinamenti descrivano lo stesso gruppo. Gli indici partono da 1. La prova a quattro usa le coordinate originali.

In M101, con le quattro sottrazioni in filtro rp descritte sopra, il gruppo è sempre composto dai primi classificati. La separazione massima interna è 0,111″ e le distanze dalla posizione nota di SN 2023ixf vanno da 0,313″ a 0,392″. Nel controllo 2416591 a 3″ compare un gruppo con separazione massima 2,468″. La sua natura resta indeterminata.

Il controllo separato con Astropy ha confermato i sei confronti e i gruppi per ciascun raggio e campo. I controlli contengono un oggetto mobile e condividono esposizioni fra le sottrazioni. Mancano etichette complete delle sorgenti. Questi dati non misurano il tasso di falsi positivi e non fissano una soglia di produzione. ARB e RQ hanno approvato la pubblicazione diagnostica. Archivi R07-control-20261221 e R07-reference-stability-20261221.

### BKL-051 · F06 · Candidata 06g3 prima delle firme

La 06g3 aggiunge una diagnosi per quattro rifiuti di Open-Panel (finestra in secondo piano, numero di pannelli inatteso, identità del pannello non conforme o funzione di espansione assente). Se le due letture concordano, il codice di errore riporta numero, tipo, stato e funzioni disponibili dei controlli denominati Process Console. In caso di incertezza restituisce UNKNOWN. La scadenza esterna può interrompere la diagnosi. Non registra il testo della console in questo codice e non aggiunge comandi alla finestra. In 16 simulazioni il launcher ha conservato il rifiuto senza acquisizione o nuovo tentativo.

Un testimone separato con le librerie Qt 6.8.9 della VM espone il controllo simulato CWConsole solo a pannello aperto. Il pulsante della replica offre Toggle e non ExpandCollapse. Windows segnala come abilitata anche una scheda disabilitata da Qt. Non è stato introdotto alcun uso automatico di Toggle o Select. Il comportamento della finestra reale resta da osservare dopo ammissione R4.

ARB e RQ hanno consentito il passaggio alla revisione operativa. Verificati 23 file del launcher, 128 moduli Python e 15 file comuni. Le ricevute della 06g1 vengono respinte. Restano aperti le quattro firme operative, la prova di ripristino, l'installazione e l'ammissione. La 06g2 resta una candidata storica separata.

### BKL-051 · R07 · Gruppo del controllo 2416591 a 3″

Nelle cinque pose la distanza minima fra i quattro picchi e le cinque posizioni previste di Apophis dalle effemeridi JPL archiviate è 414,275″. Per ciascuna posa i quattro picchi hanno la stessa sorgente più vicina nel catalogo CAT dell'immagine, entro 1,986″. Le cinque posizioni di catalogo differiscono fra loro al massimo di 0,169″.

Per ogni sottrazione abbiamo invertito il segno e cercato il picco negativo più vicino al positivo. L'angolo è misurato alla sorgente CAT del riferimento. Per il rapporto di flusso abbiamo escluso la sorgente dal calcolo della scala mediana fra le due pose. Il rango ordina gli scarti assoluti dall'unità dal maggiore al minore e include la sorgente.

| Riferimento | Posa | Distanza dal negativo | Angolo | Rapporto normalizzato | Rango |
| --- | --- | ---: | ---: | ---: | ---: |
| 38832734 | 38832797 | 2,796″ | 32,8° | 0,9857 | 59/96 |
| 38832734 | 38832874 | 2,660″ | 39,1° | 1,0020 | 89/93 |
| 38832759 | 38832797 | 2,909″ | 174,9° | 0,9862 | 67/99 |
| 38832759 | 38832874 | 2,833″ | 131,2° | 1,0048 | 79/95 |

Gli angoli dipendono dal riferimento. I controlli cambiano fra le coppie e contribuiscono alla propria scala. I ranghi sono descrittivi. Il risultato non dimostra un dipolo sistematico o una stabilità fotometrica e non autorizza un veto automatico. ARB e RQ hanno approvato la diagnosi retrospettiva. Archivi R07-control-dipole-20261221 e R07-control-flux-20261221.

### BKL-046 · Registro Orion e recupero dopo interruzione

Il confronto aggiuntivo tra il piano dell’installatore Orion e il primo record della replica ha rilevato 13 discrepanze. Una prova inverte l’ordine dei quattro servizi. Le altre cambiano separatamente ruolo, nome o comando di avvio per ciascun servizio. Questo controllo appartiene al collaudo offline. L’installatore storico non incorpora ancora il nuovo registro di ripristino.

| Stato osservato dopo il guasto simulato | Casi | Azione |
| --- | ---: | --- |
| Record in sospeso | 44 | Rifiutare la lettura come prova completa |
| Sequenza parziale pubblicata | 21 | Riconciliare prima di proseguire |
| Record finale pubblicato prima dell’errore | 1 | Conservare la prova e riconciliare prima di ogni nuovo tentativo |

I 66 casi coprono tre punti di interruzione per ciascuno dei 22 record. Nei tre guasti sull’ultimo record restano quattro registrazioni simulate. Un errore del processo non dimostra che l’iscrizione sia assente.

In un collaudo NTFS separato, l’arresto del processo prima della rinomina finale ha lasciato un record in sospeso. Dopo la rinomina, due lettori indipendenti hanno trovato la sequenza completa con riconciliazione ancora richiesta. La prova non copre la perdita di alimentazione.

ARB e RQ hanno approvato la pubblicazione offline. Il file di conoscenza riporta le impronte dei tre rapporti nella voce mgcOrionJournal. Restano da verificare i servizi operativi e l’ammissione R4.

### BKL-046 · Lettore del registro Orion in replica

Il lettore sperimentale confronta il primo record con il tentativo e i quattro servizi del piano atteso, nello stesso ordine. Il chiamante deve detenere il blocco e fornire le impronte da una fonte indipendente. Anche un registro completo richiede riconciliazione.

Il collaudo ha respinto 20 casi negativi e superato i sei scenari di regressione con quattro interruzioni di processi di prova. ARB e RQ hanno approvato la replica offline. Nessun servizio operativo è stato modificato. La voce mgcOrionBoundReader identifica il rapporto archiviato.

### BKL-051 · Dispersione spaziale dei flat blu della 06g3

Le proposte 06g1 e 06g3 selezionano gli stessi cinque flat blu QHY695A, da CAL-060 a CAL-064. La verifica offline ha riletto e controllato le impronte di tutti i file. Le dieci coppie condividono esposizioni e non costituiscono dieci osservazioni indipendenti.

Il modulo pair_spatial_dispersion.py della PR #911 riproduce le dieci frazioni di riga e le dieci frazioni di colonna in aritmetica esatta. Per ogni differenza tra due frame abbiamo sottratto la media globale e ripartito la somma dei quadrati tra effetti additivi di riga, di colonna e residuo. Un secondo calcolo con interi Python ha verificato tutte le 59.443.200 differenze. Gli intervalli indicano gli estremi osservati tra coppie.

| Componente | Quota della dispersione spaziale |
| --- | ---: |
| Riga | 0,0362–0,0387% |
| Colonna | 0,0457–0,0489% |
| Residuo | 99,9130–99,9181% |

Il residuo include eventuali strutture non additive. Da queste percentuali non si può dedurre il rumore di lettura. ARB e RQ hanno approvato la pubblicazione diagnostica offline. La voce f06BlueAxes06g3 del file di conoscenza contiene le impronte. L’accettazione scientifica resta aperta.

### BKL-046 · ZTF M20 · Fondi e rumore sulle stesse coppie

Su 28 coppie di visite, 14 superano entrambi i criteri di copertura al 95% di massa valida del kernel. Tre ulteriori coppie consentono di misurare soltanto il rumore. Il confronto usa gli identificativi delle visite nello stesso ordine e il gruppo osservativo. I punti dell’immagine utilizzati dalle due misure possono differire.

| Massa valida | Gruppo | Coppie comuni | Contrasto robusto mediano prima e dopo (DN²) | Coppie con contrasto assoluto ridotto | Variazione assoluta mediana del fondo (DN) |
| --- | --- | ---: | ---: | ---: | ---: |
| 95% | Luna alta | 11/21 | +48,08 → +3,00 | 10/11 | 0,485 |
| 95% | Controllo | 3/7 | −11,94 → −1,70 | 3/3 | 0,860 |
| 90% | Luna alta | 13/21 | +56,18 → +3,36 | 12/13 | 0,478 |
| 90% | Controllo | 4/7 | −12,73 → −1,27 | 4/4 | 0,462 |

Il contrasto confronta le differenze di varianza a due e a un pixel, prima e dopo la convoluzione incrociata con i modelli stellari locali di raggio 5″. Le mediane mantengono il segno. Il conteggio delle riduzioni confronta i valori assoluti per ciascuna coppia. Al 90% cambia il campione. Al 99% manca la misura del rumore. Questi dati non individuano una soglia ottimale.

I tre rapporti della [bozza #666 al commit verificato](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/32e81f659bbb20687834261eeb84d05b4758189c/docs/project) riguardano il modello su stelle escluse, la convoluzione del fondo e il rumore dopo il filtro. Le impronte e i risultati sono nella voce m20JointSupport. ARB e RQ hanno approvato la diagnosi offline. Nessuna prova nativa o accettazione scientifica.

### BKL-051 · R08 · Scarti di Apophis rispetto alle effemeridi JPL

Il confronto riguarda tre visite LCO del 12 e 14 marzo 2021. La preselezione di 25 traiettorie richiedeva già un’associazione univoca sulla quarta posa originale. Per ciascuna visita una sola traiettoria ha tutte e tre le posizioni iniziali entro 3″ dalle effemeridi topocentriche JPL di (99942) Apophis. L’identificazione non usa le dodici pose di verifica.

La proiezione usa solo le tre posizioni iniziali. Sulle quattro pose di verifica per visita, sei interpolate e sei estrapolate in totale, ogni previsione ha un’associazione univoca entro 3″. Abbiamo verificato sito e orari delle effemeridi e ricalcolato le separazioni sferiche con un secondo metodo.

| Distanza angolare su 12 pose | Mediana | Massimo |
| --- | ---: | ---: |
| Previsione rispetto a JPL | 0,225″ | 0,533″ |
| Centroide osservato rispetto a JPL | 0,273″ | 0,615″ |
| Previsione rispetto al centroide | 0,178″ | 0,439″ |

Lo scarto massimo della previsione da JPL è 0,353″ sulle sei interpolazioni e 0,533″ sulle sei estrapolazioni. Le misure riguardano un oggetto noto e un campione retrospettivo. Non stimano la completezza della ricerca o il tasso generale di falsi positivi. ARB e RQ hanno approvato la pubblicazione esplorativa. La voce r08ProjectionJPL conserva risultati per visita e impronte.

### Apophis su un altro sensore LCO

Abbiamo applicato lo [screening della PR 916](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/916) a due visite del sensore kb84 con filtro air a Sutherland. Per ciascuna visita abbiamo ordinato dieci pose dell’[archivio LCO](https://archive.lco.global/) per orario. Partendo dall’indice zero, le pose 0, 2 e 4 definiscono la traiettoria. La posa 6 richiede un’associazione univoca entro 3″. Le pose 1, 3, 5 e 7 contribuiscono alla selezione. Le ultime due verificano l’estrapolazione senza contribuire alla scelta.

| Marzo 2021 | Richiesta LCO | Triple | Quarta univoca | Selezionate | Scarto mediano | Massimo |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 5 | 2408802 | 99 | 7 | 1 | 0,405″ | 0,481″ |
| 6 | 2409777 | 5 | 1 | 1 | 0,693″ | 0,747″ |

Abbiamo salvato i candidati prima di interrogare [JPL Horizons](https://ssd.jpl.nasa.gov/horizons/). Gli scarti misurano la distanza angolare tra il centroide osservato e la posizione topocentrica ICRF di Apophis su dieci pose per visita. Le quattro pose finali di controllo, due per visita, hanno tutte un’associazione univoca. Sei delle sette quarte univoche del 5 marzo non corrispondono ad Apophis e sono state escluse dallo screening.

ARB e RQ hanno approvato la pubblicazione diagnostica. Due visite dello stesso oggetto noto non bastano per stimare l’accuratezza generale. La voce r08Kb84 conserva identificativi, scarti e impronte. La calibrazione nativa resta aperta.

### BKL-051 · Controlli prima della firma operativa 06g3

Il primo modello di preflight puntava ancora al manifest del launcher 06g1. ARB ha sospeso la revisione. Dopo la correzione il caricatore della 06g3 ha verificato 23 moduli e respinto entrambe le impronte di controllo, quella storica e quella alterata. Il test esige esattamente 23 moduli.

La 06g1 ha una disposizione storica straordinaria. Il modello di attivazione verifica dieci impronte del tentativo precedente, compresa la ricevuta R4 che collega il mandato alla prenotazione. Il frammento PowerShell ha respinto 13 casi negativi in replica. Per ciascuno dei due modelli, preparazione e preflight, nove mutazioni sono state respinte prima della verifica di CURRENT.

ARB e RQ hanno approvato la preparazione offline. Restano le firme operative, le impronte definitive CURRENT, PLAN e STATIC, la verifica completa e l’ammissione R4. Nessuna prova nativa deriva da questi controlli. La voce f06GuardAndLoader conserva le impronte.

### BKL-046 · Interruzioni gestite durante l’iscrizione Orion

La replica ha simulato quattro ruoli in sequenza, ARB, RQ, distribuzione e operatore. Per ciascuno abbiamo iniettato un’eccezione durante la preparazione del worker, il collegamento al processo, la conferma dell’uscita, la verifica della prova e la chiusura del collegamento.

Tutti e 20 i casi hanno rimosso in ordine inverso le registrazioni simulate create nel tentativo. Il lettore ha restituito `reconcile_only` anche dopo la rimozione. Il controllo ordinario ha conservato quattro registrazioni e restituito `enrolled_evidence`. ARB e RQ hanno approvato la pubblicazione diagnostica. La prova non copre arresti improvvisi né l’iscrizione sui servizi Windows reali. La voce orionStagedRollback riporta casi e impronte.

### BKL-051 · Iniezioni prima del ricampionamento

Abbiamo inserito sorgenti gaussiane nelle immagini SCI in memoria prima del ricampionamento e della sottrazione. Per ogni visita abbiamo usato la prima posa come riferimento comune per la terza e la quinta. Un recupero richiede in entrambe le immagini un unico centroide entro due pixel dalla posizione prevista. A flusso zero i cataloghi coincidono con quelli originali.

| Visita LCO | Siti comuni | Flussi 0, 250 e 500 | 1.000 | 2.000 | 4.000, 8.000 e 16.000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2416588 | 78 | 0 | 65 | 78 | 78 |
| 2416591 | 79 | 0 | 18 | 78 | 79 |

Ogni valore nelle colonne raggruppate vale per ciascun flusso indicato. A 1.000 unità SCI la differenza tra le visite rende poco informativo il solo totale. I sensori sono diversi e lo stesso flusso numerico può corrispondere a magnitudini diverse. I cataloghi di calibrazione restano fissi e non abbiamo aggiunto rumore fotonico.

Un controllo separato inserisce i profili direttamente nelle mappe normalizzate. Su 160 siti comuni i recuperi sono 0, 0, 55, 153 e 157 alle ampiezze z di 0, 6, 8, 10 e 12. Le due scale non sono intercambiabili. ARB e RQ hanno approvato la pubblicazione esplorativa di entrambe le prove. La completezza scientifica resta da misurare.

Il controllo storico ha verificato quattro ricevute della 06g1. Il verificatore della 06g3 ha respinto il gruppo precedente. Servono ancora le firme della nuova candidata e una nuova ammissione R4. La voce r07InjectionsAndHistoricalReview conserva conteggi e impronte.

### BKL-046 · Processi testimone Orion

Quattro processi Windows nella sessione interattiva hanno completato la sequenza di controllo con 22 registrazioni. In quattro prove separate il lettore ha richiesto la riconciliazione per ruolo errato, identificativo del processo incoerente, uscita con codice 19 o prova di un altro ruolo. Il registro conserva le impronte delle prove accettate. Le prove sono sintetiche e il gestore dei servizi è simulato. Resta aperta la qualifica operativa in sessione 0. Le impronte sono in orionProcessWitness.

### BKL-051 · Confronto a flusso relativo su 77 posizioni

Per confrontare le visite LCO 2416588 (kb98) e 2416591 (kb81) abbiamo abbinato da 49 a 55 stelle per coppia di pose nel filtro w. Nella terza e nella quinta posa il rapporto mediano dei conteggi kb81/kb98 vale rispettivamente 1,5800 e 1,5717. Abbiamo moltiplicato per questi fattori il flusso delle sorgenti gaussiane inserite nelle immagini kb81 prima del ricampionamento. Il controllo copre 77 coordinate celesti comuni, diverse dalla griglia a conteggio fisso.

| Flusso SCI riferito a kb98 | Recuperi kb98 | Recuperi kb81 | Recuperi in entrambe le visite |
| --- | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 |
| 500 | 0 | 1 | 0 |
| 750 | 3 | 62 | 3 |
| 1.000 | 65 | 77 | 65 |
| 1.250, 1.500, 2.000 e 4.000, ciascuno | 77 | 77 | 77 |

Il recupero richiede un centroide univoco entro due pixel in ogni posa di confronto. Visita e sensore cambiano insieme. Il riferimento condiviso, i cataloghi fissi e l’assenza di rumore fotonico aggiunto limitano il risultato alla diagnostica. Restano da misurare la sensibilità in magnitudine e la completezza.

### BKL-051 · Protezione della pubblicazione 06g3 su NTFS

Su O: la sola lettura degli attributi usata da R17 consentiva di rinominare due cartelle vuote. La replica ha aperto le directory anche per elencarne il contenuto, senza consentire la condivisione per eliminazione. Entrambe le rinomine sono state respinte. Durante la pubblicazione sintetica di dieci file, Windows ha respinto 85 aperture concorrenti dopo le sincronizzazioni. Il controllo su nove ingressi e quattro directory ha respinto 22 anomalie preliminari. Un’aggiunta tardiva è stata rilevata dopo la scrittura, con tutti i dieci file trattenuti.

I file del caso di errore prima dell’ultima sincronizzazione avevano le stesse impronte del caso riuscito. In sette prove con processo figlio solo il caso ordinario ha fornito uscita regolare, risposta correlata e contenuti integri. Nessuna garanzia di atomicità o persistenza dopo riavvio.

Il verificatore ha respinto il mandato storico scaduto e otto alterazioni. PowerShell e Node concordano sui cinque istanti verificati. Per il mandato di un’ora devono restare più di 46 minuti alla verifica. Il limite di 14 minuti dall’emissione è escluso. Restano necessari i documenti operativi 06g3 e una nuova ammissione R4. La voce relativeFluxAndNtfs riporta risultati e impronte.

### BKL-046 · Recupero Orion con rimozione negata

Il codice di gestione dei servizi ha usato API Windows simulate e prove sintetiche. Su 21 casi, uno ha completato l’iscrizione in replica e 20 hanno richiesto riconciliazione. Quando la rimozione è stata negata a turno per ARB, RQ, distribuzione e operatore, è rimasta trattenuta la sola registrazione interessata. Le altre tre sono state rimosse in ordine inverso. La voce orionAssemblyReplica riporta le impronte. ARB e RQ hanno approvato la diagnostica offline. Resta aperta la qualifica sui servizi reali.

### BKL-051 · Forma dei segnali sui pixel originali

La [PR #922](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/922) aggiunge un controllo per coppie già associate sul cielo. Per ciascun ritaglio SCI di 13 × 13 pixel il modulo divide il massimo eccesso positivo rispetto al fondo per la somma degli eccessi positivi. Se almeno una frazione raggiunge 0,30, il caso richiede revisione. Una posa mancante, mascherata, satura o senza eccesso misurabile mantiene la coppia irrisolta e conserva eventuali segnalazioni dell’altra posa.

Abbiamo rieseguito la prova sulle visite 2416588 e 2416591 usando il codice archiviato in Git. Su 157 siti a flusso sintetico 4.000, il confronto temporale non distingue le gaussiane dagli impulsi di un pixel ripetuti alla stessa posizione celeste. Il controllo di forma segnala tutti i 157 impulsi e nessuna delle 157 gaussiane. Nessuna coincidenza per gli impulsi isolati o fissi sul sensore, con spostamento di 24 righe e 20 colonne. La prova non misura il tasso di falsi positivi su una popolazione reale.

#### Un caso isolato nella posa 38832797

Su 373 rilevamenti di catalogo, uno è rimasto non misurabile e uno dei 372 misurabili ha superato la soglia. Il 14 marzo 2021 il segnale della posa 38832797 ha larghezza di catalogo 1,73 pixel contro 1,86–3,42 per le 40 sorgenti di confronto. Gli otto pixel sopra cinque dispersioni del fondo rientrano invece nell’intervallo osservato per il gruppo.

Nelle altre nove esposizioni, entro quattro pixel dalla posizione prevista, il massimo resta sotto quattro dispersioni robuste del fondo. La posa 38832802 del secondo sensore copre soltanto gli ultimi 8,479 secondi dei 20,288 osservati dal primo. Un evento breve rimane possibile. Il caso resta da riesaminare senza classificazione fisica.

### BKL-051 · Associazione e fotometria forzata in M31 e M101

Abbiamo cercato una corrispondenza univoca entro due pixel dalle coordinate note, escludendo dal calcolo della traslazione le sorgenti vicine al bersaglio. Il raggio è stato scelto dopo l’ispezione iniziale delle distanze. Le due coppie associate non presentano segnalazioni di forma.

| Campo | Pose associate | Separazione sul riferimento | Posa senza riscontro nel catalogo filtrato |
| --- | --- | ---: | --- |
| M31 | 66324867 e 66370087 | 0,070 pixel | 66403902 |
| M101 | 60973896 e 60976741 | 0,109 pixel | 60748941 |

Le quattro combinazioni che includono una posa senza riscontro restano irrisolte. La fotometria forzata misura comunque il flusso alla posizione prevista. Per ciascun campo abbiamo calcolato le sei differenze tra quattro immagini, con 119 controlli comuni per M31 e 48 per M101. Le differenze riutilizzano le pose.

In M31 le somme differenziali diminuiscono tra le tre pose del 6, 7 e 8 dicembre 2023 alle aperture di 5, 8 e 12 pixel. In M101, fra le due pose del 21 maggio 2023, la differenza a raggio 8 varia da circa 35.791 a 118.605 unità della prima posa al variare della scala. La stima mediana è 70.392. I quattro confronti selezionati mantengono il segno ai quantili 10, 50 e 90 dei rapporti stellari. Questi quantili non sono intervalli di confidenza.

ARB e RQ hanno approvato la pubblicazione diagnostica. La voce r07ShapeAndEpochs raccoglie i risultati e le impronte. Restano aperte la validazione nativa e la misura delle prestazioni su dati indipendenti.

## Trasferimento F06 e iscrizione Orion in replica

### BKL-051 · Serie 06g3

Il passaggio da Node a Python ha respinto cinque casi prima della pubblicazione dei file di prova. Il processo ha restituito un codice di errore, scritto sul canale degli errori, superato il limite di output, restituito un risultato vuoto o superato il tempo disponibile. Nel caso positivo la replica ha riletto dieci file sintetici.

In un controllo separato, il trasferimento in memoria ha conservato i 61.140 byte di dieci file storici della 06g1. Il confronto con le impronte ha respinto una modifica per ciascun file. La 06g3 si è fermata in assenza di `static-inputs.json`. Questa verifica precede la prova nativa descritta di seguito.

### BKL-046 · Orion

Il backend di iscrizione ha seguito quattro processi Windows reali con il token della sessione interattiva. La replica ha simulato le API del gestore dei servizi e usato prove sintetiche. Il caso positivo ha prodotto 22 record nel registro e 112 eventi API. Un ruolo errato, un PID diverso, il codice di uscita 19 e una prova associata al ruolo sbagliato hanno richiesto la riconciliazione. In ciascun caso la replica ha rimosso le registrazioni simulate in ordine inverso. La qualifica del servizio in sessione 0 rimane aperta.

Il file di conoscenza riporta le impronte nelle voci `f06ProcessTransfer06g3` e `orionProcessBackend`. Nessuno di questi collaudi ha richiesto l’ammissione R4.

### BKL-051 · Prova nativa 06g3 del 21 dicembre 2026

Dopo le quattro firme operative, nove prove di ripristino e una verifica terminale, il controllo di installazione ha confermato 21 file e 172 record storici. R4 ha ammesso la prova con prenotazione `70c6fd60`. PixInsight ha osservato cinque fotogrammi e misurato le coppie CAL-062/CAL-063 e CAL-064/CAL-060.

Il supervisore ha acquisito schermata e console. La verifica visiva non si è conclusa nei 60 secondi previsti. Il driver si è fermato con `CONSOLE_GATE_TIMEOUT`. Durante il recupero PixInsight è uscito con codice 0 dopo una sola richiesta di chiusura ordinaria. I due custodi sono stati arrestati e il coordinatore è uscito spontaneamente.

La disposizione storica, approvata da ARB e RQ e verificata sotto blocco R4, conserva gli originali. Le due misure restano escluse dalla validazione scientifica. La voce `native06g3Disposition` contiene le impronte delle evidenze. Per la prossima operazione occorre predisporre la verifica visiva prima dell’avvio e ottenere una nuova ammissione.

### BKL-051 · Preflight 06g4b del 21 dicembre 2026

Il registro R4 conserva 176 record storici. Dopo nove rollback e una prova terminale, la rilettura ha confermato 21 file installati. Il preflight ha verificato le firme scientifiche, i 23 file del launcher, il registro di distribuzione e l’eseguibile. La sessione interattiva 2 vedeva 102 processi della sessione 0 e nessun processo PixInsight.

Il notificatore v3 attende gli allegati mancanti senza prorogare la scadenza. In replica, con ritardi da 300 a 1.100 ms, ha segnalato la disponibilità entro 156 ms dall’arrivo degli ultimi file. Ha respinto 16 casi negativi. La decisione richiede ancora l’esame della schermata e della console della prenotazione corrente. Il mandato Owner è stato emesso dopo la scadenza del precedente. Questo controllo non richiede l’ammissione R4 e non produce misure scientifiche.

### BKL-046 · Pacchetto Orion in replica

La replica ha verificato 16 elementi dello ZIP R4 e i cinque moduli previsti dall’installatore. Ha respinto dieci casi di omissione o alterazione. Il percorso positivo ha coinvolto quattro processi testimone. Quattro anomalie hanno richiesto riconciliazione. Le chiamate al gestore dei servizi e le prove di identità erano simulate. Restano da verificare la custodia continua su NTFS e l’esecuzione con i servizi e le firme operative. Le impronte sono nel file di conoscenza alla voce orionPackageReplica.

### BKL-051 · Rilascio ordinario 06g4b

Il 21 dicembre R4 ha ammesso la prova alle 09:21:05 UTC e registrato il rilascio alle 09:36:07 UTC. La verifica visiva ha trovato PixInsight pronto, senza immagini o dialoghi aperti. Il supervisore ha registrato la richiesta di chiusura, la scomparsa della finestra e il segnale di uscita del processo originale. PixInsight e il padre sono usciti con codice zero. La ricevuta nativa attesta l’uscita naturale senza terminazione forzata e conserva a falso normalUICloseVerified ed executionAccepted.

Le statistiche e le mappature dei campioni per CAL-062/063 e CAL-064/060 coincidono con la 06g3 sugli stessi ingressi. CAL-061 resta nella serie di cinque flat senza entrare nelle coppie. La ripetizione misura la riproducibilità sugli stessi dati. Restano aperte la qualificazione dei controlli e la validazione scientifica. Verificate le 211 copie indicizzate e le impronte di 260 file nell’archivio di evidenze.

### BKL-051 · Verifica aritmetica indipendente delle mappe 06g4b

Dai cinque flat originali UInt16, il calcolo usa somme e somme dei quadrati intere prima della normalizzazione a 65535. Per ciascuno dei 5.944.320 pixel, la media è la somma divisa per cinque e la varianza campionaria usa quattro gradi di libertà. Rispetto alle mappe Float64 native, gli scarti assoluti massimi in unità normalizzate sono 1,11 × 10⁻¹⁶ per la media e 2,47 × 10⁻¹⁸ per la varianza. Sulle 240 statistiche delle due coppie, lo scarto massimo è 6,78 × 10⁻²¹. Il controllo conferma il calcolo, lasciando aperta la validazione fisica.

### BKL-051 · Preflight dei flat verdi 07g1

Il collaudo ha superato nove rollback e una prova terminale. Il registro conserva 179 record e i 21 file installati coincidono con la candidata. Il preflight iniziale si è fermato perché il controllo del launcher usava ancora l’impronta 06g4b. Dopo la revisione ARB e RQ della correzione, il preflight ha verificato il launcher 07, entrambe le firme scientifiche e l’eseguibile. L’ammissione R4 richiede un passaggio distinto.

### BKL-046 · Custodia del pacchetto Orion su NTFS

La replica ha mantenuto aperti la directory e cinque moduli. All’inizio dei cinque scenari, 85 operazioni concorrenti hanno ricevuto l’errore di condivisione Windows 32. Le stesse operazioni sono riuscite dopo il rilascio. La prova copre le operazioni esaminate e lascia fuori gli antenati, i nuovi file transitori e le scritture tramite mapping preesistenti. SCM era simulato.

### BKL-051 · Flat verdi M27, serie 07g1

Il 21 dicembre R4 ha rilasciato la prenotazione `74500d3c` alle 10:32:51 UTC con codice di uscita 0. La rilettura ha confermato le impronte dei 260 file archiviati.

Il ricalcolo indipendente sui cinque flat ha confrontato 5.944.320 pixel per mappa. Lo scarto assoluto massimo è stato di 1,11 × 10⁻¹⁶ per la media e 2,55 × 10⁻¹⁸ per la varianza campionaria. Le 240 statistiche su 20 regioni delle coppie CAL-069/065 e CAL-066/067 hanno dato uno scarto massimo di 6,78 × 10⁻²¹. CAL-068 contribuisce solo alle mappe. ARB e RQ hanno approvato la pubblicazione diagnostica. La validazione scientifica resta aperta.

### BKL-051 · Preparazione dei cinque flat L-Pro M27

La serie 08g1 ha superato i dieci casi di rollback. Il confronto dopo l’installazione ha confermato i 21 file del pacchetto. Il registro conteneva 182 record storici. La revisione ha individuato un riferimento al launcher 07 nel modello di preflight. Dopo la correzione e la nuova revisione, il preflight ha verificato 23 file, le ricevute, l’eseguibile e la visibilità della Sessione 0. Questa verifica precede l’autorizzazione Owner e l’ammissione R4.

### BKL-046 · Ciclo di vita del servizio Orion

Negli undici scenari con SCM simulato, la replica ha confermato la pulizia in tre casi. Un servizio ancora pendente, ricomparso o illeggibile impedisce la conferma. La prova ha registrato complessivamente 17 rifiuti di accesso concorrente sotto custodia NTFS. ARB e RQ hanno approvato la pubblicazione diagnostica. Restano da verificare il servizio reale e il suo token ristretto in Sessione 0.

### BKL-051 · Stabilità dei flat M27 entro ciascun filtro

Abbiamo confrontato 20 flat della 695A-M, cinque per filtro. Per ogni immagine abbiamo diviso i valori per la media del fotogramma e sottratto la media delle altre quattro immagini normalizzate dello stesso filtro. Nessun campione vale 0 o 65.535 ADU.

| Filtro | P99 massimo dello scarto assoluto | Massimo valore assoluto della media locale |
| --- | ---: | ---: |
| Blu | 3,002% | 0,0100% |
| Verde | 2,949% | 0,0100% |
| L-Pro | 2,963% | 0,0100% |
| Rosso | 3,066% | 0,0134% |

Il P99 è calcolato sul singolo fotogramma e la media locale su nove riquadri da 256 × 256 pixel. La tabella riporta i massimi per filtro rispetto alla media normalizzata unitaria. I riferimenti si sovrappongono e il bias è incluso. Questi dati descrivono la stabilità, senza stimare il guadagno né convalidare la calibrazione.

### BKL-051 · Interruzione dopo l’ammissione 08g1

R4 ha ammesso la prenotazione `38be1c03` alle 11:24:40 UTC del 21 dicembre. Il comando `START` è partito alle 11:31:17 UTC e PixInsight si è aperto alle 11:32:45 UTC. Il launcher ha atteso 120 secondi e registrato `STOPPED_NO_RETRY`. Il file di risposta del padre mostra un aggiornamento alle 11:33:54 UTC, successivo alla scadenza. La prova non fornisce una misura accettata. Prima di un nuovo tentativo servono il recupero sotto blocco e una nuova ammissione.

### BKL-046 · Testimone temporaneo Orion in Sessione 0

Il servizio temporaneo ha operato con token ristretto e il processo originale è uscito con codice 0. La rilettura sotto blocco esclusivo ha confermato sette record, quattro file del canale, dieci moduli e la ricevuta. La verifica separata di Windows ha restituito 1060 per il nome del servizio rimosso. Il registro conserva il flag `requiresReconciliation` e resta una fonte di evidenza. La qualifica dei quattro ruoli operativi resta aperta.

### BKL-051 · Recupero della serie 08g1 e confronto dei tempi

Il 21 dicembre alle 12:13:27 UTC PixInsight è uscito con codice 0 dopo una sola richiesta di chiusura. Sono stati arrestati i due custodi rimasti attivi. Il supervisore e il coordinatore sono usciti spontaneamente. Dopo le revisioni ARB e RQ, il recupero sotto blocco esclusivo R4 ha conservato i record originali. Una verifica separata ha confermato la disposizione storica. L’archivio contiene 63 evidenze su 77 file. Nessuna coppia misurata e nessun rilascio ordinario.

| Intervallo in secondi | 07g1 | 08g1 |
| --- | ---: | ---: |
| Da PREPARE a START nei log | 45,756 | 372,095 |
| Tempo aggiuntivo nei controlli di sessione durante START | 25,424 | 130,627 |
| Da START alla creazione della prima richiesta del lotto | 35,418 | 188,914 |

I controlli di sessione da soli hanno superato i 120 secondi previsti per START nella 08g1. I tempi delle richieste includono attività diverse e non vanno sommati. Il registro del comando precede la scrittura sul canale. L’istante di creazione della richiesta del lotto non misura la latenza della risposta.

La candidata 08g2 mantiene PREPARE a 420 secondi e porta il limite massimo di START a 240 secondi. Restano vincolanti la scadenza Owner e il budget cumulativo di 2.700 secondi. La candidata verifica nuovamente la prenotazione prima dell’invio e impedisce la ripetizione del comando. Sono riusciti 13 test del trasporto, tre simulazioni del ciclo di vita e 32 prove negative sui controlli della serie precedente. ARB e RQ hanno autorizzato il passaggio alle firme. La verifica sotto carico richiede una nuova ammissione R4.

### 21 dicembre · BKL-051 · Serie 08g2 completata in PixInsight

R4 ha ammesso la prova alle 13:04:17 UTC e ha registrato il rilascio ordinario alle 13:15:10 UTC. La console e la schermata mostravano PixInsight pronto, senza immagini o finestre di dialogo aperte. Il processo originale è uscito con codice 0. La verifica ha coperto 211 copie conservate e 260 elementi archiviati.

Il ricalcolo indipendente sui cinque flat M27 CAL-050–054 ha confrontato 5.944.320 pixel per mappa. Lo scarto assoluto massimo è stato 1,11 × 10⁻¹⁶ per la media e 2,93 × 10⁻¹⁸ per la varianza campionaria. Le coppie 050–051 e 052–053 coprono ciascuna il fotogramma e nove regioni. Lo scarto massimo sulle 240 statistiche è stato 1,36 × 10⁻²⁰. CAL-054 concorre alle mappe. Resta da dimostrare la validità della calibrazione sulle immagini scientifiche.

### BKL-046 · Orion a quattro ruoli

La replica ha prodotto una registrazione simulata completa. Tutti i 28 guasti introdotti, sette per ruolo, hanno richiesto riconciliazione. Le API SCM e le prove dei processi erano simulate. Resta da qualificare la sequenza con quattro servizi reali.

### M27 · Trasparenza misurata su gruppi separati

Abbiamo escluso a turno un gruppo spaziale su quattro dalla stima della trasparenza delle dieci pose per filtro. Il confronto usa la dispersione temporale relativa dei flussi dei picchi esclusi. Una differenza negativa tra settembre e marzo favorisce settembre.

| Filtro | Migliorati con settembre | Peggiorati | Mediana delle differenze appaiate | Inversioni di segno omettendo una posa |
| --- | ---: | ---: | ---: | ---: |
| Rosso | 29 | 29 | +0,00000423 | 4 su 10 |
| Verde | 19 | 30 | +0,00050912 | 1 su 10 |

Nel rosso la mediana delle dispersioni scende da 0,01109 a 0,01102, ma la mediana delle differenze sui singoli picchi è leggermente positiva. Nel verde togliere la prima posa cambia anche il riferimento. Questo controllo esplorativo non seleziona un flat di produzione.

### Serie 09g3 e servizi Orion

La verifica offline ha escluso la 09g2 perché i controlli di finestra e console conservavano il riferimento alla 08g2. Con la 09g3 sono stati aggiornati i due controlli e le relative impronte. Verificati quattro documenti firmati, dieci casi in replica, 21 file installati e 189 record storici. Dopo il preflight e il rinnovo del mandato, R4 ha ammesso la 09g3. Dopo la chiusura di PixInsight il coordinatore ha registrato il rilascio alle 19:59:54 UTC del 21 dicembre 2026 con codice del padre 0.

Il ricalcolo indipendente sui cinque flat CAL-055–059 ha confrontato tutti i 5.944.320 pixel di ciascuna mappa. Lo scarto assoluto massimo è stato 1,11 × 10⁻¹⁶ per la media e 1,82 × 10⁻¹⁸ per la varianza. Sulle coppie 055–056 e 057–058, dieci regioni per coppia, tre serie di valori (sinistra, destra e differenza) e quattro statistiche danno 240 confronti. Lo scarto massimo è 5,42 × 10⁻²⁰ sulla varianza campionaria. Questa concordanza numerica non basta a qualificare la calibrazione scientifica. Il record nativeSeries09g3 del file di conoscenza riporta le impronte degli ingressi, dei risultati e dell’archivio di 260 file.

Per BKL-046 quattro servizi temporanei distinti hanno operato in sequenza nella sessione 0. Windows ha confermato la rimozione di ogni servizio. La rilettura sotto blocco ha verificato per ogni ruolo la ricevuta, sette record del registro, quattro file di canale e dieci file di codice. Il collaudo non ha usato chiavi operative e non dimostra l'esecuzione simultanea.

### BKL-051 · Effetto della posa di riferimento su M27

Nel verde basta usare la seconda posa al posto della prima per invertire il segno della differenza appaiata, mantenendo tutte le dieci immagini. I picchi per cui settembre riduce la dispersione passano da 19 a 25 su 49. Il risultato precedente ottenuto escludendo la prima posa non si può quindi attribuire alla sola esclusione.

| Filtro | Riferimenti favorevoli a settembre | Picchi migliorati con riferimento simmetrico | Differenza mediana appaiata simmetrica |
| --- | ---: | ---: | ---: |
| Rosso | 4 su 10 | 27 su 58 | +0,000233 |
| Verde | 1 su 10 | 17 su 49 | +0,000885 |

Il riferimento simmetrico è la mediana temporale per ciascun picco. I quattro gruppi spaziali rimangono separati durante la stima della trasparenza. Il segno positivo indica dispersione relativa maggiore con settembre. Escludendo una posa per volta, il segno diventa negativo in sette casi nel rosso e uno nel verde. Le rotazioni riutilizzano gli stessi dati e non sono prove indipendenti. Nessuna scelta di produzione.

### BKL-046 · Controllo della risposta amministrativa Orion

La replica lega la risposta alla richiesta, al processo originale e all'ultimo record del registro. La custodia dei 24 moduli ha respinto 48 modifiche o rinomine. Il controllo ha rifiutato due anomalie di inventario e 25 errori nel riscontro o nell'uscita. I processi ordinari sono terminati con codici 0 e 17. La parte amministrativa era simulata. L'adattatore Windows richiede ancora un collaudo con consenso reale.

### BKL-051 · Previsione della quinta posizione su M27

Su immagini reali nel rosso con traiettorie simulate, abbiamo associato i picchi nelle prime quattro epoche e previsto la posizione a 10,392 minuti. La quinta epoca è esclusa dalla sola associazione. La verifica richiede un picco entro 3 pixel senza riadattare la traiettoria.

| Flusso iniettato | Ammissibili | Confermate con convoluzione incrociata | Confermate con metodo semplice |
|---:|---:|---:|---:|
| 0 | 23 | 0 | 0 |
| 10000 | 22 | 9 | 0 |
| 30000 | 20 | 18 | 18 |
| 90000 | 21 | 21 | 21 |

Senza iniezioni, entrambi i metodi confermano anche quattro associazioni lontane dalle posizioni di controllo. Il confronto a posteriori sugli stessi dati non misura il tasso di falsi positivi e non documenta scoperte.

### BKL-046 · Registrazione su tre quadranti di NGC 1850

Solo 6 prove su 20 hanno almeno otto coppie di stima e due picchi per catalogo nel quadrante escluso. Provengono dalle visite 1–2 e 5–6. In tutte e sei, i tre modelli migliorano la distanza mediana simmetrica fra picchi vicini rispetto al WCS. La mediana fra prove passa da 1,470 pixel a 0,256 con traslazione media, 0,232 con traslazione mediana e 0,329 con rotazione e traslazione. I quadranti condividono dati di stima. I 14 casi insufficienti limitano la generalizzazione. Nessun modello adottato.

### BKL-051 · Previsione su M27 nel verde

Con la sottrazione semplice, 43 delle 75 traiettorie stimate sulle prime quattro epoche trovano un picco entro 3 pixel dopo 10,407 minuti. Solo 39 rispettano tutti i criteri sui siti idonei. Le tracce 2 e 5 cadono su siti esclusi. La 42 supera la tolleranza di velocità di 0,1 pixel/minuto e la 48 supera anche quella di posizione.

| Flusso simulato | Conferme su siti idonei |
|---:|---:|
| 0 | 0/21 |
| 10000 | 0/19 |
| 30000 | 19/24 |
| 90000 | 20/22 |

Senza iniezioni nessuna delle 33 previsioni trova conferma. La quinta epoca era disponibile ma esclusa dalla stima. Le immagini 8 e 9 hanno stelle insufficienti per stimare la PSF secondo il protocollo. Il risultato esplorativo non consente un confronto con la convoluzione incrociata o una stima del tasso di falsi positivi in produzione.

### BKL-051 · Impulsi e segmenti nelle immagini SCI

Nelle visite 2416588 e 2416591 abbiamo aggiunto segnali sintetici nelle stesse posizioni celesti su due pose prima del ricampionamento. A flusso 4000, escludere le coppie in cui il pixel centrale supera metà del segnale positivo locale in almeno una posa conserva 157/157 gaussiane, respinge 157/157 impulsi singoli e lascia passare 124/157 segmenti orizzontali.

Su una griglia traslata a flusso 2000, abbiamo aggiunto un veto se una riga, colonna o diagonale centrale supera l’80% del segnale positivo nel riquadro di 3 × 3 pixel. Su 156 siti, per ogni forma si rilevano 155 coppie. Il filtro conserva le 155 coppie per ciascuna delle due larghezze gaussiane e scarta tutte quelle degli impulsi e dei segmenti nelle quattro direzioni. Al sito 44 della posa 38832797 manca già il picco entro 2 pixel prima del filtro.

La selezione esclude i siti con picchi preesistenti. Questa prova a posteriori sulle stesse immagini, senza rumore fotonico aggiunto, non misura il tasso di falsi positivi su raggi cosmici reali. Il filtro resta sperimentale.

### BKL-051 e BKL-046 · Stabilità del filtro sui prodotti ACS 11677

Abbiamo confrontato i prodotti FLT e FLC delle stesse due esposizioni da 1 e 1457 secondi su entrambi i chip. La selezione parte dai massimi isolati in FLT con eccesso oltre otto volte la stima locale del rumore. Richiede lo stesso pixel più luminoso nel riquadro centrale FLC e scarta le finestre con altri flag di qualità. I 2026 picchi sono quindi un campione selezionato su FLT.

| Bit 4096 al centro | Picchi | Segnalati dal filtro combinato in FLT | In FLC | Solo in FLT | Solo in FLC |
|---|---:|---:|---:|---:|---:|
| Assente in entrambi | 349 | 1 | 1 | 0 | 0 |
| Solo FLC | 7 | 0 | 0 | 0 | 0 |
| Solo FLT | 2 | 0 | 0 | 0 | 0 |
| Presente in entrambi | 1668 | 1136 | 1169 | 7 | 40 |

Tutti i 47 cambi di decisione del filtro combinato si osservano dove i prodotti concordano sul bit 4096. Il bit registra uno scarto di AstroDrizzle e non identifica in modo indipendente i raggi cosmici. Il confronto misura la sensibilità al prodotto di calibrazione. Non permette di scegliere il prodotto migliore o stimare i falsi positivi. La ripetizione su storage fisico ha prodotto lo stesso JSON byte per byte.

### BKL-051 · Verifica esterna sui raggi cosmici LCO

**Il filtro morfologico non è adatto a scartare da solo i candidati.** Sulle sei esposizioni delle camere kb24 e kb81 nel set di test [Cosmic-CoNN LCO CR, Xu et al. (2021)](https://doi.org/10.5281/zenodo.5034763), abbiamo selezionato 5190 picchi. Le maschere di qualità ne escludono 4691 al centro e altri 218 nella finestra di 13 × 13 pixel. Basta un pixel con IGNORE diverso da zero o VALID_MASK pari a zero per escludere la finestra.

| Regola | Veri positivi | Falsi positivi | Veri negativi | Falsi negativi |
|---|---:|---:|---:|---:|
| Pixel centrale | 72 | 28 | 14 | 167 |
| Combinata | 76 | 28 | 14 | 163 |

Sui 281 picchi rimasti, il riferimento è la maschera CR al centro. La regola combinata intercetta il 31,8% dei positivi e segnala erroneamente il 66,7% dei negativi. Estendere a posteriori il riferimento a 3 × 3 pixel lascia invariati i conteggi. Il campione esclude anche sorgenti mascherate. Questi tassi non misurano la segmentazione di tutti i pixel o la perdita di stelle sul campo intero. Per verificare eventuali correzioni occorre un campione separato.

This work makes use of observations from the Las Cumbres Observatory global telescope network.

### BKL-051 · Confronto temporale su quattro sequenze LCO

Su altre dodici esposizioni del [set di test Cosmic-CoNN](https://doi.org/10.5281/zenodo.5034763), abbiamo confrontato due regole sugli stessi 2080 picchi selezionati. La seconda segnala un picco se il suo eccesso rispetto al fondo, espresso in unità di rumore locale, supera tre volte il massimo standardizzato nelle altre due pose entro ±2 pixel per asse. Non ci sono state astensioni.

| Regola | Camera | Veri positivi | Falsi positivi | Veri negativi | Falsi negativi |
|---|---|---:|---:|---:|---:|
| Morfologica | kb97 | 78 | 61 | 7 | 176 |
| Temporale | kb97 | 226 | 19 | 49 | 28 |
| Morfologica | kb23 | 198 | 1029 | 26 | 505 |
| Temporale | kb23 | 689 | 228 | 827 | 14 |

La sensibilità passa da 276/957 a 915/957 e le segnalazioni errate da 1090/1123 a 247/1123. La camera kb23 pesa per 1758 picchi. In un controllo separato a posteriori, 2911 delle 3131 associazioni reciproche fra picchi luminosi entro 12 pixel rientrano nella finestra per asse. Questo non garantisce la registrazione di ogni candidato.

Le etichette di riferimento possono usare informazioni temporali. Una sorgente astronomica presente in una sola posa potrebbe essere respinta. L’indicatore rimane diagnostico e non autorizza lo scarto automatico.

### BKL-051 · Rischio di scarto alla posizione di SN 2023ixf

Nelle quattro pose LCO di M101 in filtro rp abbiamo misurato il massimo locale entro ±2 pixel dalle coordinate già usate per la fotometria. In unità di rumore locale, il segnale passa da 1,56 il 14 aprile e 2,76 il 13 maggio a 92,51 e 101,62 nelle due pose del 21 maggio 2023. Nessuna delle quattro finestre presenta pixel mascherati o saturi.

La regola temporale segnala entrambe le pose del 21 maggio usando i due riferimenti precedenti. Sostituendo uno dei riferimenti con l’altra posa del 21 maggio, nessuno dei quattro confronti supera la soglia. Un confronto limitato alle immagini precedenti rischia quindi di scartare una sorgente appena comparsa. Conservare il candidato e cercare conferma su una posa successiva.

Il controllo a posteriori usa una posizione nota e intervalli temporali diversi dalle sequenze Cosmic-CoNN. Non misura la capacità di trovare autonomamente una supernova.

### BKL-051 · Conservazione dei picchi senza abbinamento

La libreria offline `peak_followup.py` conserva la posizione, il punteggio, il rango originale e la segnalazione temporale di ogni picco. Distingue i picchi senza controparte dalle associazioni ambigue e dalle coppie univoche entro il raggio scelto. L’assenza di una controparte richiede una verifica della copertura e delle pose successive.

Con un raggio di un secondo d’arco, le due immagini del 21 maggio di M101 producono 33 record con il riferimento di aprile e 47 con quello di maggio. Restano rispettivamente 29 e 33 picchi senza controparte, oltre a 2 e 7 coppie univoche. In entrambi i confronti la coppia vicina alla posizione nota di SN 2023ixf comprende il primo picco di ciascun catalogo. Le stesse immagini sono riutilizzate, quindi gli 80 record non rappresentano 80 oggetti distinti.

Con segnalazioni assenti e poi tutte simulate positive, ogni record e ogni associazione restano disponibili. Il modulo non decide quali sorgenti siano transienti, non pianifica acquisizioni e non è integrato nel launcher nativo. Per la riproduzione usare `inventory-v2.sha256` dell’archivio R07, che sostituisce il primo inventario incompleto.

### BKL-051 · Lettura dei rapporti chip-v1 di M101 e M31

Il comando `tools.scientific_transients.chip_followup` verifica lo SHA-256 del rapporto e conserva tutti i picchi dei cataloghi selezionati. Abbiamo verificato separatamente gli otto file FITS rispetto alle impronte dichiarate. I rapporti non contengono segnalazioni temporali, quindi il valore resta nullo.

Con un raggio di un secondo d’arco, M101 riproduce gli 80 record della verifica precedente. Una sola associazione è univoca in tutti e sei i confronti tra quattro cataloghi, con separazione massima di 0,111 secondi d’arco.

| Pose M31 con riferimento 66210883 | Record conservati | Coppie univoche | Picchi senza abbinamento |
|---|---:|---:|---:|
| 66324867 e 66370087 | 89 | 2 | 85 |
| 66324867 e 66403902 | 77 | 14 | 49 |
| 66370087 e 66403902 | 72 | 0 | 72 |

Le pose ricorrono in più confronti. Nessun conteggio equivale al numero di oggetti distinti. La verifica offline non avvia PixInsight e non dimostra l’identità delle sorgenti.

### 21 dicembre · M51, sensibilità all’ordine delle pose

Per ciascun filtro abbiamo ordinato dieci flat QHY695A per DATE-OBS, diviso ogni immagine per la sua media e calcolato la media di ogni tassello. Non abbiamo sottratto il bias. Per le prime cinque pose (A) e le ultime cinque (B) abbiamo misurato lo scarto percentuale 200(B−A)/(A+B) su ciascun tassello. Il rango conta quante delle 126 divisioni in due metà, senza distinguere lo scambio delle metà, hanno RMS almeno pari a quello cronologico. Include il confronto stesso.

| Filtro | RMS 8×8 | Rango su 126 | RMS 16×16 | Rango su 126 | Rango mediano su 35 dopo omissione |
|---|---:|---:|---:|---:|---:|
| Blu | 0,08220% | 102 | 0,04092% | 108 | 30 |
| Verde | 0,08174% | 95 | 0,04086% | 100 | 25 |
| Hα 7 nm | 0,08540% | 4 | 0,04293% | 3 | 3 |
| Rosso | 0,07626% | 118 | 0,03832% | 78 | 18 |

Per ciascuna delle 25 omissioni di una posa da ogni metà abbiamo ricalcolato il rango sui tasselli 16×16, con 35 divisioni delle otto pose residue. In Hα varia da 1 a 9. Il piano adattato ai minimi quadrati sulle differenze spiega appena lo 0,042% della varianza spaziale. Nel rosso la norma della pendenza, su assi normalizzati alla larghezza e altezza della griglia, è seconda su 126 e conserva il verso nelle omissioni, ma il piano spiega solo lo 0,260%. Una pendenza elevata rispetto alle altre divisioni può coesistere con un piccolo contributo alla varianza totale.

Le divisioni si sovrappongono e le scale sono correlate. Hα copre quasi cinque minuti con pose più lunghe. Questa analisi esplorativa non identifica una causa, non dimostra deriva e non autorizza correzioni automatiche. I risultati e le impronte sono in m51OrderContrasts.

### Ripetizione 01g4 e Orion

Dei 16 terminali descrittivi censiti su O: per le serie 00–03 e 05–09, otto corrispondono a rilasci ordinari e otto a disposizioni storiche. Fra queste nove serie solo la 01 manca di rilascio ordinario. La 04 segue il percorso R15 separato. ARB e RQ hanno autorizzato il passaggio alle firme operative della candidata 01g4. Restano le ricevute, il collaudo di rollback, l’installazione e una nuova ammissione R4. La ripetibilità resta da misurare.

Per BKL-046 abbiamo compilato i cinque tipi C# degli script Orion su PowerShell 7 e controllato in memoria dodici descrittori di sicurezza per quattro ruoli. Restano da verificare i permessi effettivi nel percorso elevato e la custodia operativa.

### 21 dicembre · Ripresa del worker BKL-051 dopo interruzione

La replica combina il codice Python e le risorse del worker della bozza #607 con le dipendenze su main. Il record workerRestartDiagnostics identifica le due revisioni e i dieci moduli di test. Sono passati 139 test senza esclusioni. Non è stata integrata la bozza nel ramo di produzione.

Il percorso storico può chiamare direttamente il processo nativo e richiedere una finestra nascosta. Nella replica v2 il custode simulato verifica l’uscita prima della comunicazione di completamento. La sequenza verifica anche le impronte della richiesta di chiusura e della risposta riletta, poi ricontrolla la prenotazione prima del rilascio. Superati un caso positivo su tre fotogrammi e undici casi negativi. I rilasci F06 07–09 verificati separatamente riguardano operazioni distinte. Il controllo storico ha respinto 30 alterazioni e non costituisce un’ammissione del worker.

| Punto di arresto del processo Python | Esito da un processo nuovo |
|---|---|
| Prima del consumo della richiesta | 1 riapertura di controllo riuscita |
| Intenzione di avvio, richiesta di custodia o acquisizione | 3 rifiuti della campagna |
| Dalla richiesta di chiusura al completamento | 5 rifiuti del supervisore |
| Sei frammenti JSON troncati artificialmente e sincronizzati su disco | 3 rifiuti della campagna e 3 del supervisore |
| Rilascio simulato senza ricevuta locale | 1 rifiuto del supervisore |

I figli Python sono usciti con codice 47. Le impronte dei file della replica sono rimaste invariate durante l’ispezione. L’arresto prima della chiamata di rilascio e quello dopo la risposta ma prima del salvataggio possono lasciare la stessa sequenza di nomi di file. In entrambi i casi conservare i dati, sospendere la sequenza e verificare la prenotazione nel registro canonico sotto blocco. Nessun reinvio automatico.

ARB e RQ hanno approvato la pubblicazione diagnostica. Il processo scientifico, la custodia e gli indicatori di qualità erano simulati. Restano da qualificare il collegamento effettivo a R4, la verifica indipendente della ricevuta lato server e la riconciliazione dopo arresto. Queste prove non simulano un guasto fisico del disco.

### Custodia Windows del worker in replica

Il 21 dicembre abbiamo eseguito il codice del coordinatore installato su DSG-Shared, verificato per impronta, con un registro di prova su O: e un controllo dedicato dell’identità del file di blocco. Ogni sequenza usa lo stesso blocco per tutti e tre i fotogrammi. Il custode, il processo padre e il testimone Python sono processi Windows reali. Il trasporto della campagna e i risultati scientifici sono simulati.

- Due sequenze hanno prodotto sei rilasci ordinari dopo l’uscita dei padri originali. Nella seconda, durante ciascun testimone, tre processi concorrenti hanno tentato uno alla volta di acquisire il blocco come BKL-046, BKL-049 e BKL-051. Windows ha respinto tutti e nove i tentativi con codice 32. Il test copre la funzione Lease, senza qualificare i tre launcher.
- Alla perdita del custode prima dell’avvio, il padre conservava il blocco. Il testimone non è partito e il registro di prova ha conservato la prenotazione senza rilascio.
- In due prove separate abbiamo interrotto intenzionalmente la comunicazione prima dell’invio del rilascio oppure ignorato la risposta dopo l’invio. Il worker si è fermato al primo fotogramma. Una nuova lettura esclusiva ha verificato due volte i record, collegandoli alla prenotazione e alle identità del processo padre e del custode. Nel primo caso la prenotazione era trattenuta, nel secondo il rilascio era registrato. Nessuna ripetizione o modifica del registro durante la lettura.

ARB e RQ hanno revisionato le prove diagnostiche. Il record windowsCustodyReplica identifica i due archivi e gli script. La replica usa un controllo del blocco specifico del laboratorio e operazioni di prova. Restano da qualificare il manifest del worker, il controllo canonico, la ricevuta lato server e l’esecuzione scientifica con PixInsight dopo ammissione R4.

### Confronto delle ricevute del worker con il registro simulato

Il 21 dicembre 2026 UTC abbiamo confrontato due decisioni distinte, ciascuna con tre acquisizioni simulate. Per ogni acquisizione il controllo confronta la richiesta di chiusura, la risposta e l’impronta della prova di arresto con la cronologia restituita da review_receipt. Verifica anche il piano congelato, la selezione locale e l’identificativo della coda configurata. Il confronto avviene separatamente dal worker e non gli trasferisce credenziali Owner.

Le sei ricevute corrispondevano alle rispettive decisioni. Il controllo ha respinto 31 casi negativi, inclusi lo scambio fra decisioni valide e una coda diversa. La prova copre solo la prima sequenza isolata di tre acquisizioni. Una cronologia più lunga richiede una verifica specifica.

ARB e RQ hanno approvato la pubblicazione diagnostica. Il record offlineReceiptComparison riporta le impronte del codice, del rapporto e dell’archivio. Rimangono da verificare la provenienza autenticata della vista Owner in esercizio e l’arresto del processo originale. Nessun controllo scientifico è stato qualificato da questa prova.

### M27 con una posa mancante

Abbiamo ripetuto il collegamento dei picchi nei cataloghi semplici rosso e verde di M27, escludendo a turno una delle prime quattro pose. La quinta è servita per confermare le posizioni previste entro tre pixel. I quattro risultati di riferimento coincidono con quelli precedenti. Gli orizzonti verificati variano da 10,39 a 24,93 minuti nel rosso e da 10,41 a 21,03 nel verde.

| Coincidenze senza iniezioni | Serie completa | Senza prima | Senza seconda | Senza terza | Senza quarta |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rosso | 4 | 53 | 4 | 65 | 3 |
| Verde | 0 | 3 | 1 | 36 | 1 |

Senza la terza posa, al livello di flusso artificiale 30 000 le conferme passano da 18 a 17 su 20 nel rosso e restano 19 su 24 nel verde. La crescita delle coincidenze nei campi senza iniezioni richiede cautela. Mancano etichette per classificarle come oggetti reali o falsi positivi.

Nel verde senza terza posa, il modulo medio dei vettori unitari delle velocità è 0,109 e sale a 0,859 raddoppiando gli angoli. Il risultato è compatibile con direzioni opposte lungo uno stesso asse. È un controllo esplorativo successivo alla prova. Le esposizioni sono condivise e la velocità iniettata è unica. Nessuna nuova soglia operativa o accettazione scientifica. ARB e RQ hanno approvato la pubblicazione diagnostica della v2. Il record m27GapDiagnostic identifica l’archivio verificato.

### Riscontro nella posa omessa di M27

Dopo la conferma sulla quinta posa abbiamo cercato il picco più vicino alla posizione prevista nella posa esclusa, entro tre pixel e senza riutilizzare picchi. Quando la posa esclusa è la terza, trovano riscontro 2 delle 65 coincidenze nel rosso e nessuna delle 36 nel verde sui cataloghi senza iniezioni.

Sommando le otto prove, trovano riscontro 4 coincidenze su 166 senza iniezioni. Nei siti con sorgenti artificiali già confermate sulla quinta posa rimangono 0 su 2 al flusso 10 000, 143 su 147 a 30 000 e 162 su 163 a 90 000. Perciò conserviamo anche i candidati senza riscontro. Le prove riutilizzano immagini e siti e il risultato dipende dall’ordine delle associazioni. Il controllo a posteriori non misura un tasso indipendente di falsi positivi.

Un ricalcolo per confronto diretto delle distanze ha confermato 80 conteggi, inclusi quattro spostamenti di controllo, e 16 insiemi di indici. ARB e RQ hanno approvato la pubblicazione esplorativa. Il record m27OmittedExposureCheck identifica l’archivio.

### Riferimento numerico dei flat blu M51

Abbiamo ricalcolato media e varianza campionaria dai dieci XISF originali CAL-020–CAL-029, rispettando l’ordine delle cinque coppie fissato nel disegno della serie 01. Le somme e le somme dei quadrati usano aritmetica intera prima della normalizzazione. Il riferimento è stato salvato prima del confronto con il terminale storico e6d6b22f.

| Risultato storico | Controlli | Massimo errore assoluto | Tolleranza assoluta |
| --- | ---: | ---: | ---: |
| Media | 5 944 320 pixel | 2,23 × 10⁻¹⁶ o meno | 10⁻¹⁴ |
| Varianza campionaria | 5 944 320 pixel | 1,98 × 10⁻¹⁸ o meno | 10⁻¹⁴ |
| Statistiche di coppia | 600 valori su 50 regioni | 5,43 × 10⁻²⁰ o meno | 10⁻¹² |

Il confronto ha respinto 13 alterazioni in memoria. ARB e RQ hanno approvato la pubblicazione diagnostica. Il record m51BlueHistoricalReference conserva impronte ed errori. Resta da ripetere la misura 01g4 dopo le firme e l’ammissione R4. La concordanza sui medesimi dati non qualifica la varianza fisica.

### Risposte sintetiche Orion

Per BKL-046 abbiamo confrontato il calcolo del codice di risposta in PowerShell e Python. I 128 casi sintetici concordano. Il verificatore ha respinto 640 alterazioni di SID, richiesta, PID, istante di creazione o codice di uscita. Il codice ridotto a 30 bit serve a correlare una risposta alla richiesta. Non autentica il processo. Restano da verificare la replica con consenso Windows e la custodia del processo elevato. ARB e RQ hanno revisionato il controllo aritmetico dopo la raccolta delle evidenze. Il record orionResponseArithmetic riporta le impronte.

### Previsioni su Apophis con una misura omessa

Abbiamo ripreso le due tracce già selezionate nelle visite LCO 2408802 e 2409777 del 5 e 6 marzo 2021. Per ogni visita abbiamo stimato il moto lineare dalle pose 0, 2, 4 e 6 e ripetuto il calcolo escludendone una alla volta. La prima posizione definisce l’origine della proiezione tangente anche quando esclusa dalla regressione. Le previsioni sono state salvate prima del confronto con le effemeridi JPL già disponibili.

Sulle pose 8 e 9 lo scarto da JPL varia da 0,43 a 0,69 secondi d’arco nelle 20 previsioni, contro 19,06–32,95 nei controlli con velocità invertita. Anche le otto posizioni omesse ricadono entro tre secondi d’arco da JPL. Nessuno dei 28 controlli invertiti soddisfa questo criterio. Un secondo calcolo delle 56 distanze angolari con la formula dell’emisenoverso concorda entro 10⁻⁸ secondi d’arco.

I venti confronti riguardano quattro esposizioni finali di un solo asteroide. La prova misura la stabilità della previsione a selezione già avvenuta. Non stima l’efficienza di scoperta né il tasso di falsi positivi. ARB e RQ hanno approvato la pubblicazione esplorativa. Il record apophisOmission identifica l’archivio con cataloghi, riferimenti, codice e risultati.

### BKL-051 R08 · Trasferimento del metodo TC4 a quattro asteroidi

Su 40 immagini LCO ripartite in quattro sequenze di sei pose iniziali e quattro di verifica, sia la classifica originale sia quella con filtro morfologico hanno superato **0 prove su 4**. Il piano e le classifiche sono stati fissati prima del confronto con le effemeridi JPL. Il risultato su TC4 resta circoscritto alle visite studiate.

| Oggetto | Richiesta LCO | Risultato osservato |
|---|---|---|
| 2023 BU | 3111530 | Nessun candidato iniziale valido. Le dieci posizioni JPL proiettate con la WCS cadono fuori dal campo utile. La visita resta nel denominatore. |
| 2023 DZ2 | 3184563 | I massimi selezionati nei due blocchi distano circa 478 pixel. |
| 2022 AP7 | 2772033 | Il massimo è stabile ma dista circa 723″ dal riferimento. |
| 2024 MK | 3581576 | Il primo candidato supera gli errori massimi ammessi di 2″ e 3″, con 2,343″ in proiezione e 3,780″ in previsione. |

Il raffinamento esplorativo del centro su ogni posa riduce gli errori di 2024 MK a 0,374″ e 0,477″. Il controllo traslato supera però il raggio di 6 pixel alla decima posa. Anche gli altri tre controlli si astengono, due per il raggio e uno per assenza del candidato iniziale. Nessun caso supera la verifica con un controllo valutabile. ARB e RQ hanno confermato questa interpretazione per la pubblicazione esplorativa.

### Ricerca in coordinate celesti

Sulle stesse 40 pose, la ricerca lineare in coordinate celesti non conferma alcuna sequenza completa. Per DZ2 la previsione dista al massimo 0,61″ da JPL, ma alla settima posa il massimo selezionabile più vicino è a 5,84″ dal riferimento. Lo spostamento di MK nelle prime sei pose è 6,81″, sotto il minimo di 8″.

Su altre 20 immagini, pose 11–20 delle stesse visite di DZ2 e MK, abbiamo confrontato la ricerca iniziale (spostamento minimo 8″, finestra dei massimi 9 × 9 pixel) con una variante (4″, 3 × 3 pixel). Sono cambiati due parametri insieme. Le soglie sugli errori restano 2″ per le misure e 3″ per le previsioni. Abbiamo fissato le traiettorie prima di interrogare JPL per le nuove pose.

Entrambi i metodi superano **1 prova su 2**, la stessa sequenza DZ2. Una sola traiettoria è confermata sulle quattro pose successive, con errore massimo di 0,66″ nelle dieci misure e 0,88″ nelle quattro previsioni. Per MK il primo metodo non conferma traiettorie e la variante ne conferma due. Una sola concorda con JPL, ma sceglierla a posteriori violerebbe il criterio di unicità. Nessun controllo con tempi permutati conferma una traiettoria completa.

Servono visite indipendenti per verificare la selettività. Questi risultati non qualificano le camere di Eagle né la campagna confermativa S1.

Archivio locale della ricerca celeste, `R08-shape-cross-target-20261222/sky-window2-evidence-v1.zip`, SHA-256 `425fd164102f30c0ece75c2f7dd693fd659a11b7b1d46a6743a41c50ec426969`.

Archivio locale delle evidenze e degli script, senza immagini grezze, `R08-shape-cross-target-20261222/cross-target-evidence-v1.zip`, SHA-256 `9af20835f774cc1948a443593689f9193727c655e7cffa9510776250c2ab0221`.

### Previsione estesa sulle pose 21–30

Su altre 20 immagini delle stesse visite, ciascuna variante conferma solo DZ2. Abbiamo anche estrapolato le traiettorie complete delle pose 11–20 sulle dieci successive. DZ2 supera la prova con scarto massimo di previsione di 0,344″. I controlli a tempi permutati non confermano tracce complete.

Per MK le due traiettorie producono 9 e 10 riscontri su 10. La seconda supera il limite di 2″ alla posa 24, con scarto di 2,671″. Le 438 associazioni con il campo della posa 21 mostrano uno scarto mediano di circa 0,10″ e 0,06″ sui due assi. Non emerge una traslazione globale equivalente. La posa resta inclusa. ARB e RQ hanno confermato il risultato esplorativo di 1/2, senza validazione su una nuova notte.

Archivio locale supplementare `sky-window3-evidence-v1.zip`, SHA-256 `399527c9e614a9bd12826f8c82bf09653fc6270983a16c05e24c6c7f8c99a97a`.

## Verifiche di riproducibilità su DSG-Shared

Per BKL-051, il modulo `motion_six.py` del progetto ha riprodotto le 24 ipotesi sulle sequenze reali e le 15 sui controlli permutati delle pose 11–30 di MK e DZ2. Sei ipotesi sulle sequenze reali e nessuna sui controlli hanno riscontri univoci in tutte e quattro le pose successive. Le sei includono risultati di varianti sulle stesse immagini. Lo scarto massimo per asse tra previsioni con aritmetica intera e in virgola mobile è 0,912 µas. Questo confronto misura la concordanza numerica sugli stessi cataloghi, senza stabilire l’accuratezza astrometrica.

Per BKL-046, durante la lettura della replica sintetica Orion su NTFS, Windows ha respinto 28 richieste di apertura per scrittura o eliminazione sui sei file della replica e sugli otto file di codice. Le impronte sono rimaste invariate. Il lettore ha registrato zero osservazioni con impronta errata e una con impronta valida. Restano aperte la custodia operativa e la qualifica di produzione. Non è stata richiesta l’ammissione R4 per questa prova.

ARB e RQ hanno approvato la pubblicazione diagnostica. Le impronte degli archivi locali sono nel file di conoscenza alle voci `skyIntegerReplay` e `orionHeldReader`.

## S1 - Controllo dell'ora siderale e archivio di sviluppo TC4

Per 62 terne abbiamo confrontato il tempo siderale locale registrato con quello calcolato a partire da ciascuna delle due date FITS. Il confronto usa lo scarto assoluto con riporto a 24 ore. La tabella conta le pose per cui `MJD-OBS` si avvicina al valore registrato più di `DATE-OBS`.

| Famiglia | Pose | Tempo medio | Tempo apparente |
| --- | ---: | ---: | ---: |
| fa | 114 | 114 | 114 |
| kb | 72 | 67 | 58 |

Il risultato per kb dipende dalla convenzione siderale. I campi possono condividere lo stesso orologio. Restano da verificare l'apertura fisica dell'otturatore e la provenienza delle calibrazioni. Non abbiamo corretto gli orari.

Su tutte le 72 pose kb, `UTSTART` segue `RWSTART` di 1.400 ms. La correzione di fine esposizione vale −10 ms in 57 casi e −345 ms in 15. Tutte le differenze coincidono con le correzioni dichiarate nelle intestazioni. Usare l'inizio grezzo ridurrebbe lo scarto da `MJD-OBS` in 15 pose su 72 e porterebbe la mediana dello scarto assoluto da 374,2 a 1.025,8 ms. Nessuna delle 114 pose fa contiene questi quattro campi di latenza.

Su tre pose TC4 di sviluppo, una seconda lettura ha verificato l'archivio. L'esportazione locale ha riprodotto i dati minimi previsti. In una copia isolata abbiamo alterato un byte alla volta nell'immagine, nell'intestazione e nella curva nominale del filtro. Il sistema ha respinto ogni esportazione prima di creare il file. Le pose restano escluse dai 59 controlli indipendenti. Mancano anche tempi verificati e un modello completo delle incertezze di calibrazione.

ARB e RQ hanno approvato la pubblicazione diagnostica. La voce `s1SiderealTC4` riporta le impronte delle evidenze private.

## BKL-046 - Controllo Orion prima della lettura

Nella replica sintetica NTFS abbiamo aggiunto uno spazio a turno a ciascuno dei sei file di prova e degli otto componenti del lettore. Il controllo ha respinto tutti i 14 casi e un quindicesimo caso con un record aggiuntivo nel registro. Il lettore è partito solo sui dati originali della replica e ha confermato una sola osservazione. Durante la lettura sono rimasti aperti in sola lettura anche gli eseguibili Python e Node.

La prima prova riguarda alterazioni già presenti al controllo iniziale. In una seconda replica, dopo il controllo, un processo separato ha aggiunto un file in ciascuna delle tre directory, prima rimuovendolo subito e poi lasciandolo presente. In ogni ripetizione il controllo successivo ha rilevato tutti e sei i casi. Le tre ripetizioni hanno prodotto risultati identici.

Il processo di prova ha sostituito il lettore nei casi di alterazione. La rilevazione successiva non dimostra prevenzione atomica o protezione ricorsiva. ARB e RQ hanno approvato la pubblicazione diagnostica riportata in `orionPreDispatch`. Le prove non qualificano la produzione e non richiedono un'ammissione R4.

### Concorrenza durante la lettura sintetica Orion

Abbiamo inserito una pausa controllata nel lettore di nuove repliche temporanee. Nei sei casi di aggiunta prima dell'ultimo controllo, il lettore ha evitato l'osservazione. Negli altri dodici, con aggiunta dopo il controllo o a osservazione iniziata, l'osservazione è avvenuta. Il controllo esterno ha respinto tutti i 18 risultati. Scartare il risultato non annulla un'azione già eseguita.

In una replica separata abbiamo limitato i permessi sulle tre directory temporanee durante la lettura. Windows ha negato la creazione di un file e di una sottocartella in ciascuna directory con errore 5, in tutte e tre le ripetizioni. Abbiamo verificato il ripristino delle DACL sugli handle originali e la successiva scrittura. La prova non copre handle di scrittura già aperti, modifiche del proprietario o arresti improvvisi. ARB e RQ hanno approvato la pubblicazione diagnostica in `orionPreDispatch.concurrentReplica`.

### Orion con accessi preesistenti

In replica NTFS abbiamo aperto ciascuna delle tre directory e dei sei file prima della verifica, provando separatamente i diritti 2, 4 e 65536 (scrittura o creazione, aggiunta o creazione di sottocartelle, eliminazione). In tutti i 27 casi Windows ha segnalato una violazione di condivisione (32) prima del callback. I due controlli senza conflitto sono riusciti. Gli handle appartenevano allo stesso processo e il callback era sintetico. La verifica non copre altri diritti, processi privilegiati o la distribuzione in produzione. Evidenza in `orionPreexistingHandles`.

## BKL-051 R08 - 2024 MK, limite della misura sulla posa 24

Nel fotogramma LCO 72896116 il massimo selezionato (475, 575, origine zero) è al bordo della maschera. Solo 103 pixel su 169 sono utilizzabili e manca il lato destro del vicinato 3×3. Il pixel più vicino alla previsione JPL (478, 575) è valido nella mappa originale, ma nel quadrato di 53×53 pixel che lo circonda compare un pixel segnalato. La dilatazione della maschera esclude quindi la posizione prevista. Questo limita la misura e non dimostra la causa dello scarto.

Il raffinamento quadratico ha riguardato soltanto le altre nove pose. Lo scarto massimo su queste nove pose è 0,422″ sul picco filtrato e 0,581″ dopo sottrazione del riferimento temporale. Non sostituiamo la posa 24 né la escludiamo dalla decisione. Lo scarto originale di 2,671″ supera il limite di 2″ e la visita resta non qualificata. Evidenza in `mkMaskAudit`.

## BKL-051 R08 - Due visite con cambio di camera

Per 2023 BU e 2022 AP7 abbiamo usato venti nuove pose LCO, cambiando camera rispetto alla visita precedente di ciascun bersaglio. Abbiamo salvato le classifiche sulle prime sei pose e sulle quattro successive prima di interrogare JPL Horizons. Sia il metodo originale sia il filtro morfologico hanno superato **0 delle 2 visite**. Le varianti condividono le immagini.

| Bersaglio | Camera | Posizioni previste nel campo | Esito |
| --- | --- | ---: | --- |
| 2023 BU | fa14 | 0/10 | Le coordinate JPL proiettate con il WCS cadono fuori dal sensore. |
| 2022 AP7 | fa20 | 10/10 | Solo la prima posa presenta un picco del catalogo entro 2″. Nella quinta la maschera esclude tutti gli 81 pixel della finestra circolare locale. |

Per AP7 la ricerca nel piano del cielo ha esaminato 6.610.918 coppie iniziali in blocchi da 80 sorgenti. Nessuna delle 13 traiettorie candidate ha trovato una corrispondenza univoca in tutte le quattro pose successive. Anche le 11 traiettorie del controllo con ordine temporale permutato sono rimaste senza conferma completa.

La visita fuori campo resta nel conteggio delle prove. Questi risultati non misurano la sensibilità per oggetti visibili. ARB e RQ hanno approvato la pubblicazione esplorativa. La voce `r08OtherCamera` conserva le impronte del piano con classifiche e dell'archivio privato.

Nel controllo successivo su AP7 abbiamo preso come riferimento il picco della prima posa vicino alla previsione JPL. In 8 delle 9 pose successive compare un solo picco entro 2″ da quella posizione iniziale. Sottraendo lo spostamento mediano del campo, misurato su oltre mille coppie per posa tra 45″ e 450″ dal riferimento, il residuo massimo nelle otto coincidenze è inferiore a 0,410″. La quinta posa resta senza corrispondenza. Il risultato è compatibile con una sorgente di campo e non ne stabilisce l'identità. ARB e RQ hanno verificato il confronto riportato in `ap7FieldCheck`.

### Contrasti locali e mappe ERR

Abbiamo sottratto le somme di due quadrati distanti 16 pixel e normalizzato la differenza assumendo che ERR riporti deviazioni standard indipendenti. La dispersione robusta è 1,4826 volte la mediana degli scarti assoluti dalla mediana. Con lati di 1, 3 e 7 pixel, lungo due assi ed escludendo le sorgenti catalogate entro 32 pixel dai centri, le mediane sulle dieci pose variano da 0,922 a 0,970 per BU e da 1,308 a 4,402 per AP7.

Su cinque coppie consecutive senza riuso per visita abbiamo confrontato la variazione del contrasto orizzontale 7×7, sugli stessi punti validi per coppia. Per il confronto celeste abbiamo spostato il centro della cella sul pixel più vicino secondo il WCS, mantenendo l'orientamento del sensore.

| Visita | Dispersione mediana sul sensore | Dispersione mediana sul cielo | Coppie con riduzione |
| --- | ---: | ---: | ---: |
| 2023 BU | 0,915 | 0,921 | 1/5 |
| 2022 AP7 | 2,937 | 1,462 | 5/5 |

Il risultato dipende dal campo e dalla registrazione. Struttura del cielo, sorgenti residue, arrotondamento e correlazioni possono contribuire agli scarti. Non abbiamo applicato fattori di correzione a ERR. ARB e RQ hanno approvato la pubblicazione diagnostica. Le due impronte sono in `r08OtherCamera.errContrast`.

### Campo denso di 2022 AP7 e misura sulla traiettoria prevista

Nella visita 2769273 (fa20) le 6.610.918 coppie possibili fra le pose estreme superavano il limite della ricerca originale. L'indice spaziale di `motion_six_dense.py` restringe le coppie da esaminare conservando le soglie intere e il limite di lavoro. Sui medesimi cataloghi ritrova tutte le 13 tracce in ordine temporale e le 11 del controllo permutato, con scarto massimo per asse inferiore a 0,91 microsecondi d'arco rispetto al calcolo di riferimento. Nessuna supera la conferma sulle quattro pose successive. Lo scarto misura l'accordo fra algoritmi, non l'accuratezza astrometrica.

Abbiamo quindi misurato il segnale dove JPL prevedeva il bersaglio. Su ogni immagine abbiamo interpolato il contrasto fra due filtri gaussiani (2 e 6 pixel), centrato sulla mediana e normalizzato con la dispersione robusta. Il riferimento locale è la mediana delle altre pose alla stessa posizione celeste, con almeno tre valori validi e spostamento previsto di almeno 8″. La quinta posa era mascherata. Delle 120 traiettorie traslate a passi di 30″, 114 erano valide nelle stesse nove pose.

| Misura | Mediana | Rango fra 115 |
| --- | ---: | ---: |
| Diretta | 0,985535 | 4 |
| Dopo sottrazione del riferimento | 0,475336 | 2 |
| Senza lo scarto massimo (quarta posa) | 0,471139 | 3 |

Sette differenze su nove sono positive. La visita era già stata esaminata e i controlli sono correlati. I ranghi descrivono questa visita e non dimostrano significatività statistica o identificazione indipendente. ARB e RQ hanno approvato la pubblicazione esplorativa. Le impronte dei due archivi sono in `ap7DenseForced` nel file di conoscenza.

**Il risultato favorevole non si ripete nella visita 2772033.** Il protocollo originale cita la visita 2769273. Abbiamo riapplicato gli stessi criteri a posteriori su un’altra camera, con 10 pose valide e 108 controlli. La traiettoria JPL si colloca al posto 101/109 nella misura diretta, 105/109 dopo sottrazione (mediana −1,021315, due differenze positive) e 104/109 escludendo lo scarto massimo. Il confronto non isola l’effetto della camera dalle altre differenze fra le visite. L’impronta del terzo archivio è in `retrospectiveRepeat`.

## S1 · Riscontro dei pixel mascherati sulla griglia

**Nessun controllo qualificato sui 59 richiesti.** La verifica riguarda 186 esposizioni in 62 terne. Si leggono le maschere BPM e la geometria WCS, senza misurare il segnale scientifico. Su ciascuna prima esposizione si dispongono 31 × 31 centri a passo 32 pixel attorno al centro del sensore. Si riportano sulle tre pose tramite WCS e si esaminano finestre di 13 × 13 pixel. Una segnalazione in almeno una posa esclude il sito diagnostico. Sono interessati 350 siti su 59.582, inclusa M101.

In 34 delle 57 coppie con identica etichetta di maschera almeno una coordinata del sensore risulta segnalata nelle tre pose di ciascuna terna e ricade nelle finestre di entrambe. Il massimo osservato è 12 coordinate per coppia. Questo riscontro non dimostra correlazione fra misure valide né esclude altre dipendenze.

Trattenuta M101, sulle 61 terne restanti si confrontano due ipotesi. Ogni coppia vietata forma un arco fra due terne. Enumerazione per componente e ricorsione per inclusione o esclusione danno gli stessi massimi.

| Ipotesi di esclusione | Coppie | Massimo di terne compatibili | Minimo di ulteriori terne per arrivare a 59 |
|---|---:|---:|---:|
| Stessa etichetta di maschera | 56 | 29 | 30 |
| Stessa etichetta e coordinate segnalate comuni sulla griglia | 33 | 43 | 16 |

Sono scenari di pianificazione. Nessuna delle due regole è stata adottata. Prima del congelamento occorre valutare il supporto effettivo dopo la propagazione delle maschere e motivare il modello di dipendenza. Le altre verifiche di indipendenza e calibrazione restano necessarie.

## BKL-046 e BKL-051 · Ricampionamento dei conteggi

La [PR #1127](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1127) introduce un modulo diagnostico offline. Integra 16 campioni bilineari per pixel di uscita con il valore assoluto del determinante della trasformazione affine. Richiede una maschera esplicita. Prima delle misure va estesa all’intero supporto della convoluzione. Il ricampionamento correla il rumore e il modulo non propaga le varianze.

Quattro test con NumPy 2.3.5 e SciPy 1.16.3 superati. Riprodotti entrambi i digest dei cataloghi di sviluppo di NGC 3621. ARB e RQ hanno approvato l’uso diagnostico. Restano da qualificare accuratezza fotometrica e integrazione nativa. Impronte degli archivi privati in `offlineCountsWarp`.

## S1 · Separazione fra immagini e campi di sviluppo

**Un campo richiede riesame.** Nelle 62 terne preselezionate, una include la posizione di SN 2023ixf in M101, già usata nello sviluppo. La proiezione WCS nominale cade a oltre 500 pixel dal bordo in tutte e tre le esposizioni e nelle quattro immagini di sviluppo. Trattenere la terna fuori dal conteggio confermativo in attesa del riesame. Questa verifica riguarda la copertura del cielo, senza valutare il segnale della sorgente.

Le 186 esposizioni hanno ID e SHA-256 distinti e coincidono con le impronte registrate. Fra 670 altri file numerati (667 ID) nelle directory censite, nessun ID coincide. Solo 53 file hanno dimensioni compatibili con una delle 186 pose e il confronto SHA-256 esclude duplicati fra questi. La verifica geometrica esterna copre 507 centri disponibili nell’inventario precedente. Altri campi possono restare da individuare.

Tra le 62 terne non risultano richieste o giorni osservativi condivisi. In 57 coppie di terne compare invece la stessa etichetta della maschera di calibrazione. La dipendenza va esaminata nel modello di incertezza. Restano aperte la verifica UTC, la calibrazione e la revisione del riferimento nullo. **Zero controlli qualificati su 59 richiesti.** Evidenze private registrate in `s1FieldScreen`.

## S1 - Disponibilità di terne nei metadati

I 672 inventari locali LCO contengono 62.559 identificativi distinti di immagini, senza record discordanti per lo stesso ID. Abbiamo escluso le 120 richieste del controllo precedente. Per le osservazioni dal 2023 in poi, il massimo abbinamento tra giorni osservativi e programmi distinti è 55 nel campione filtrato. È un vincolo esplorativo di diversità. Il piano richiede 59 gruppi indipendenti e non impone un programma separato per ciascuno.

Estendendo la ricerca al 2022, una scansione dalle date più recenti trova **67 terne** su 21 camere e sei siti. Richiediamo pose di almeno 20 secondi nella banda rp, senza sovrapposizione temporale e con al massimo un'ora fra inizi consecutivi. I centri delle tre impronte distano al massimo 0,02° dal primo. Tra terne distinguiamo giorno, richiesta, etichetta del bersaglio e programma, con almeno 2° tra i primi centri. La ricerca accetta la prima combinazione disponibile senza riconsiderare le scelte precedenti.

Un controllo supplementare esclude 1.022 ID letti dai nomi numerici di file `.fits.fz` in 69 cartelle selezionate, fino a due sottolivelli. Le finestre temporali si sovrappongono e i conteggi non si sommano.

| Inventari a partire dal | 2° | 5° | 10° |
| --- | ---: | ---: | ---: |
| 2022 | 67 | 62 | 55 |
| 2021 | 91 | 85 | 72 |
| 2019 | 126 | 118 | 99 |

Le etichette pseudonimizzate non dimostrano indipendenza fisica. Restano da verificare la separazione completa dallo sviluppo, le impronte delle esposizioni, la natura dei controlli, il tempo e il modello delle incertezze. Nessun congelamento. Zero controlli qualificati. ARB e RQ hanno approvato la pubblicazione degli aggregati in `s1MetadataDiversity`.

### Esclusione dei campi di sviluppo noti

Tra le immagini locali abbiamo ricavato 804 centri dalle soluzioni WCS e 77 dai soli puntamenti dichiarati. Abbiamo escluso gli ID noti e 161 richieste identificabili. Nove immagini con centro WCS non riportano il numero di richiesta. Abbiamo applicato la stessa distanza minima sia tra i primi centri delle terne sia rispetto ai centri di sviluppo censiti.

| Dal | Distanza | Prima combinazione disponibile | Massimo sulle terne enumerate |
| --- | ---: | ---: | ---: |
| 2022 | 2° | 62 | 64 |
| 2022 | 5° | 50 | 52 |
| 2021 | 5° | 67 | 70 |
| 2019 | 10° | 54 | 62 |

Con 5° di separazione, estendere il periodo al 2021 permette di superare il fabbisogno numerico di 59 terne. Il risolutore intero ha chiuso tutti e quattro i casi con scarto di ottimalità nullo. Considera solo la prima terna idonea di ciascun gruppo enumerato. Il confronto non copre tutto l'archivio LCO. La distanza tra centri, soprattutto quelli nominali, non certifica la disgiunzione delle immagini. ARB e RQ hanno approvato i soli aggregati in `s1MetadataDiversity.fieldExclusion`.

### S1, dipendenze fra le calibrazioni

Questo controllo riguarda le 120 terne già scaricate, distinte dalla selezione su soli metadati. Nei 360 header SCI verificati manca `L1QCATST`. Il [dizionario FITS di LCO](https://lco.global/documentation/data/fits-headers/) assegna il valore 8 al bit di correzione degli orari. La sua assenza lascia la correzione indeterminata.

Due terne cambiano riferimenti interni. Una cambia bias e dark e resta fuori dalle 62 preselezionate. L’altra cambia flat alla terza posa e rientra nelle 62. Fra le 62 terne, 57 coppie condividono il nome della maschera dei difetti (29 nomi distinti). Un nome comune segnala una dipendenza da esaminare, senza stabilire identità dei byte o correlazione statistica.

Per la terna con cambio di flat abbiamo confrontato due master dello stesso filtro e della stessa camera. Sui 16.562.558 pixel validi comuni abbiamo diviso il primo flat per il secondo, normalizzato il rapporto alla sua mediana e misurato lo scarto assoluto da uno. La mediana è 0,199% e il 95° percentile è 0,596%. Le maschere differiscono su 798 posizioni. Le differenze tra i master non misurano direttamente l’errore fotometrico sulle sorgenti. Nessuna terna qualificata. Evidenza in `s1CalibrationOverlap`.

## R08, controllo del vicinato dopo l’associazione

Su 40 immagini di 2024 MK e 2023 DZ2 il controllo del vicinato concorda con il filtro di minimo su 59.334 finestre. Sono incomplete 1.406 su 29.283 finestre 9×9 e 742 su 30.051 finestre 3×3. Le varianti riusano le stesse immagini. I conteggi non rappresentano sorgenti indipendenti.

La ripetizione del calcolo intero conserva le 39 ipotesi e le associazioni originali. Delle 39 ipotesi, 33 restano irrisolte e 6 hanno quattro associazioni future univoche con vicinati completi. Nella verifica separata della traiettoria estesa di MK il vicinato della posa 24 è incompleto. Il controllo segnala il problema senza rimuovere candidati concorrenti, ripetere l’associazione o promuovere la visita. Evidenza in `r08PeakSupport`.

## BKL-051, sensibilità fotometrica al cambio di flat

Sulle tre pose da 120 secondi della camera fa15 in banda rp abbiamo selezionato 95 sorgenti comuni con abbinamento WCS reciproco entro 2″, secondo vicino oltre 5″ e riquadro di 27×27 pixel valido. Confrontiamo i due flat A e B normalizzando il rapporto A/B alla sua mediana sui pixel validi comuni. Le prime due pose usano A e la terza B. Dividiamo la terza immagine per il rapporto normalizzato per simulare il passaggio ad A. Il modello approssima la sola componente moltiplicativa sulle immagini ridotte.

Con apertura di 6 pixel e fondo mediano fra 9 e 13 pixel, lo scarto assoluto del flusso della terza posa rispetto al modello A ha mediana 0,119% e 95° percentile 0,563%. Un secondo calcolo per singolo pixel riproduce le misure. Variando il raggio da 4 a 7 pixel e il bordo interno del fondo fra 9 e 11 pixel, a campione fisso, la mediana varia da 0,119% a 0,162%.

Per ogni sorgente dividiamo il flusso della terza posa per la media geometrica dei flussi delle prime due, quindi normalizziamo i rapporti alla mediana del campo per ogni scenario. Il flat comune simulato riduce lo scarto mediano assoluto da uno in sole 3 configurazioni su 8. Le configurazioni condividono le sorgenti. Non emerge un vantaggio sistematico né una stima dell’errore assoluto. Nessuna ricalibrazione applicata. Archivio in `s1ApertureSensitivity`.

## BKL-046, correlazione dei pixel in NGC 1850

Abbiamo riutilizzato le traslazioni stimate dai picchi su una metà del campo e confrontato i pixel nella metà opposta, oltre la fascia centrale di 12 pixel per lato. Proiettiamo sulla seconda visita le coordinate della prima con traslazione nulla, stimata e invertita. L’interpolazione è bilineare. Per ogni confronto usiamo gli stessi pixel finiti nei tre casi.

Su 20 confronti, 9 hanno dati insufficienti. Pearson e Spearman aumentano in 8 degli 11 confronti valutabili rispetto sia alla posizione originale sia al segno inverso. I miglioramenti si concentrano nelle coppie 1–2 e 5–6. Nelle visite 9–10, con addestramento sul lato X negativo, la distanza tra picchi migliora di 0,557 pixel ma Pearson diminuisce di circa 0,001. La concordanza geometrica da sola non garantisce una migliore corrispondenza delle intensità. I confronti sono correlati e sensibili all’interpolazione. Nessuna trasformazione applicata ai dati di produzione. Archivio in `ngc1850PixelComparison`.

## BKL-051 e BKL-046, profilo storico e stabilità dei flat

Abbiamo verificato le impronte di 70 file XISF e delle relative intestazioni nelle serie 00–03 e 05–09. I 60 flat e 10 bias riportano Celestron C8, camera 695A-M, focale 1260 mm, pixel da 4,54 µm, binning 1×1, gain 15 e offset 132. Questi dati sono coerenti con il profilo C8-QHY695A. Sono impostazioni storiche di calibrazione. Il binning 2×2 del profilo di autofocus non si applica a queste pose. Nessun file del gruppo verifica il profilo Quattro-ATR294C o lo stato attuale dell’hardware.

Per ciascun filtro RGB confrontiamo 10 flat del 22 marzo e 5 del 16 settembre 2026. Dopo un ritaglio di 24 righe per lato, ogni immagine fornisce 1.419 mediane su riquadri di 64×64 pixel. Normalizziamo ogni mappa alla propria mediana, poi dividiamo le mappe mediane delle due sessioni e normalizziamo il rapporto alla sua mediana. La tabella riporta lo scarto assoluto mediano da uno. Per i confronti interni separiamo pose pari e dispari in ordine temporale.

| Filtro | Marzo | Settembre | Tra sessioni |
| --- | ---: | ---: | ---: |
| Blu | 0,0111% | 0,0144% | 0,4303% |
| Green | 0,0108% | 0,0135% | 0,3083% |
| Red | 0,0096% | 0,0148% | 0,3580% |

Il confronto riguarda valori grezzi, senza sottrazione di bias o dark. Le esposizioni cambiano tra le sessioni. Non possiamo isolare il contributo di illuminazione, ottica o sensore. Per entrambe le milestone occorre conservare la provenienza dei flat per sessione e verificare separatamente il trasferimento della calibrazione. Nessun master approvato. Evidenza in `f06HistoricalOptics`.

### Trasferimento RGB sul filtro L-Pro

Il confronto precedente descrive le differenze grezze. Qui prevediamo la mappa di settembre dalla mappa di marzo. Dopo la normalizzazione globale escludiamo la riga e la colonna centrali. Restano 1.344 celle. Stimiamo i coefficienti su tre quadranti e valutiamo il quarto a turno. In ogni filtro RGB, aggiungere due termini lineari nelle coordinate al modello con fattore di scala e costante riduce la mediana dell’errore relativo assoluto in tutti e quattro i quadranti. Da marzo a settembre l’errore mediano aggregato scende da 0,566% a 0,092% nel blu, da 0,403% a 0,096% nel verde e da 0,474% a 0,123% nel rosso. I 216 valori del modulo offline concordano con il calcolo di riferimento entro 10⁻⁹ punti percentuali.

Per il controllo su un filtro diverso abbiamo usato le serie L-Pro 04 e 08, rispettivamente 10 flat di marzo e 5 di settembre. Per ciascun filtro RGB abbiamo stimato i coefficienti sulle sue 1.344 celle e li abbiamo applicati alla mappa L-Pro di marzo. Abbiamo salvato le tre previsioni, la loro mediana per cella e il criterio di confronto prima della valutazione L-Pro di settembre. Il criterio richiede un calo sia della mediana sia del 95° percentile rispetto alla mappa di marzo invariata.

| Previsione della mappa L-Pro di settembre | Errore mediano | 95° percentile |
| --- | ---: | ---: |
| Mappa L-Pro di marzo invariata | 0,354% | 0,718% |
| Mediana delle previsioni RGB | 0,074% | 0,259% |

Il confronto è retrospettivo. Il filtro L-Pro non entra nella stima dei coefficienti, ma le due date e la camera sono comuni e la normalizzazione usa l’intero campo. Il risultato non dimostra stabilità in una nuova sessione o trasferibilità di un master. Non sono state corrette immagini. Le impronte sono in `f06LProTransfer` per entrambe le milestone.

### R07 · M101, impulsi e sorgenti simulate prima della registrazione

La coincidenza nelle quattro sottrazioni può conservare anche un impulso artificiale ripetuto nella stessa posizione celeste. Su 81 posizioni della griglia, 74 superano i controlli sulle due immagini di osservazione e 33 hanno copertura valida in tutte le sottrazioni. Nessuna delle 33 aveva una rilevazione iniziale entro due pixel.

I riferimenti A e M sono del 14 aprile e del 13 maggio 2023. Le pose X e Y del 21 maggio durano 120,228 e 15,233 secondi. Il segnale totale in unità SCI è riferito a X e scalato in Y per il solo rapporto delle durate. Ogni cella indica gaussiane / impulsi con esattamente un picco entro due pixel per ciascun confronto richiesto. AM usa A per X e M per Y.

| Segnale X | AA | AM | MA | MM | Tutte e quattro |
|---:|---:|---:|---:|---:|---:|
| 0, 250, 500, 1000 o 2000 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| 4000 | 20/33 | 0/0 | 20/33 | 0/0 | 0/0 |
| 8000 | 33/33 | 32/33 | 33/33 | 32/33 | 32/33 |
| 16000 | 33/33 | 33/33 | 33/33 | 33/33 | 33/33 |

A 4000 il riferimento della posa breve cambia il risultato. A 8000 gli impulsi passano tutti. In un controllo successivo sui ritagli nativi 13×13 la frazione di eccesso positivo concentrata nel pixel massimo è maggiore per gli impulsi in 198 confronti su 198 (33 siti ripetuti, due pose, tre livelli da 4000 a 16000). Sono incluse le posizioni note senza rilevazione. Nessuna soglia è stata scelta.

Iniezioni simultanee senza rumore fotonico aggiunto, cataloghi fissi, larghezza gaussiana ricavata da L1FWHM assunta in pixel. Le immagini condivise e gli impulsi ripetuti intenzionalmente impediscono di stimare il tasso fisico di falsi positivi o la completezza della ricerca. I conteggi per singola sottrazione e il digest dell’archivio privato sono in `r07M101Recovery`.

### M101 · Verifica sui picchi trovati

Per ogni picco abbiamo ricostruito la posizione sul sensore dalla soluzione astrometrica e dallo spostamento della registrazione. Abbiamo calcolato la concentrazione nel ritaglio nativo 13×13 prima di associare il picco a una posizione iniettata.

| Campione | Misure ripetute | Intervallo della frazione di picco |
|---|---:|---:|
| Gaussiane recuperate | 441 | 0,0395–0,1268 |
| Impulsi recuperati | 473 | 0,2609–0,9510 |
| Picchi originali senza iniezioni | 80 | 0,0343–0,7510 |

Le due forme artificiali sono separate nel campione. Le misure originali coprono parte di entrambi gli intervalli e restano prive di etichetta fisica. Nessun veto automatico.

Fra 28 × 38 × 5 × 9 combinazioni dei picchi originali soltanto un quartetto ha tutte le distanze reciproche entro 3″. La separazione massima è 0,111″ e ciascuna misura dista meno di 0,392″ dalla posizione di confronto (210,91075°, 54,311694°). Il riscontro con vicini reciproci concorda a 1″, 2″ e 3″. Si tratta di due pose con due riferimenti condivisi. Il risultato misura coerenza interna.

### Orion · Lettore invariato in replica

In tre repliche NTFS il lettore sintetico originale ha osservato un risultato valido per replica. Windows ha respinto otto tentativi di creazione prima e otto dopo ogni esecuzione (un file e una cartella nella radice e in ciascuna delle tre sottocartelle). Le quattro DACL sono state ripristinate e la creazione successiva è riuscita. Queste verifiche ai due estremi non dimostrano protezione continua durante la lettura. Nessuna modifica al servizio operativo. ARB e RQ hanno approvato la pubblicazione diagnostica di entrambe le analisi.

### S1 e R08 · Sensibilità alla scelta degli orari

Su 62 terne S1 abbiamo calcolato gli istanti centrali da DATE-OBS e MJD-OBS aggiungendo metà durata. Per un moto uniforme fra gli estremi, la differenza tra le due frazioni di percorso alla posa centrale, moltiplicata per la durata fra gli estremi secondo DATE-OBS, equivale in valore assoluto a 13,038–820,284 ms (mediana 274,555 ms). Anche un offset costante di camera si cancellerebbe in questo confronto. Il valore non misura l’errore assoluto dell’orologio.

Su 40 immagini R08 senza ID in comune con le terne abbiamo ripetuto entrambe le varianti di ricerca mantenendo fissi i picchi, i limiti e la permutazione di controllo.

| Ordine | Ipotesi DATE-OBS | Ipotesi MJD-OBS | Comuni | Con quattro associazioni in entrambi |
|---|---:|---:|---:|---:|
| Cronologico | 24 | 18 | 18 | 6 |
| Permutato | 15 | 9 | 9 | 0 |

Il cambio di orario elimina dodici ipotesi incomplete. Per le ipotesi comuni lo scarto massimo fra le previsioni sul piano locale è 0,174″ arrotondato per eccesso e le associazioni restano identiche. Le varianti riusano immagini e possono condividere tracce. Le sei associazioni complete non equivalgono a sei oggetti distinti. ARB e RQ hanno revisionato la diagnosi. Non abbiamo scelto un orologio, corretto i file o qualificato S1.

## 23 dicembre · Pilota Eagle e tracciabilità delle evidenze storiche

### BKL-051 · Vincoli di apertura e chiusura

Il [controllo offline delle esposizioni](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/1e17f35e2f813db50fc84232a60e79b892c05c79/tools/scientific_transients/EXPOSURE_BOUNDS.txt) verifica se gli orari FITS possono essere compatibili con le finestre indipendenti di apertura e chiusura. Sei test includono 500 confronti con enumerazione esaustiva.

In replica con due DARK sintetici di 3 e 7 secondi, l’ipotesi di inizio posa ammette uno scarto costante camera meno testimone fra 115,0006 e 135,0008 ms. Con gli stessi limiti sono incompatibili gli orari di centro e fine. Sono stati controllati anche una chiusura anticipata, una ritardata e il passaggio da zero a un passo di 100 ns ammesso fra le pose. Il testimone sintetico ha risoluzione di un microsecondo.

Prima dell’uso reale servono il FITS di Eagle, la verifica della convenzione temporale, i limiti di latenza e deriva e la prova che le finestre appartengano proprio a quel file. Il lettore operativo resta invariato.

### BKL-046 · Riscontro del registro del 10 dicembre

Tre riferimenti del [dossier DECam e MGC](bkl046-conoscenza-decam-mgc-20261210/README.md) coincidono con l’impronta del rendiconto originale e della replica locale. La verifica del registro sottostante ha ricontato 4.920 identificatori distinti, sette famiglie e 25 assi. La colonna parziale è un sottoinsieme della colonna con allegato.

| Tipo | Voci storiche | Con allegato diretto | Evidenza parziale |
|---|---:|---:|---:|
| Processi | 125 | 24 | 0 |
| Script | 368 | 53 | 4 |
| Oggetti PJSR | 239 | 47 | 2 |
| Membri PJSR | 4.188 | 22 | 20 |
| Totale | 4.920 | 146 | 26 |

Il registro storico non attesta chiusure scientifiche. Questi conteggi non misurano il progresso attuale. I documenti integrali restano negli archivi privati. Il file di conoscenza registra le impronte di entrambe le fonti e dei tre riferimenti pubblici. Per M20 consultare anche la [rettifica del campo ZTF 282](bkl046-ztf-field282-identity-audit-20261208/README.md) e i [26 livelli di tolleranza](bkl046-ztf-m20-caliper-breakpoints-20261208/README.md).

### BKL-051 · Ripetizione della campagna sintetica tramite manifest

Il primo simulatore produceva 208 file ma soltanto 104 matrici di pixel distinte. La seconda simulazione usa rumore di Poisson e rumore gaussiano di lettura con semi distinti per posa. Ha prodotto due sessioni da 104 FITS a 2752 × 2160 pixel, con 208 matrici distinte. I dati sono artificiali.

| Sessione | Pendenza impostata (ADU per elettrone) | Stima intero campo | Stima zona centrale |
|---|---:|---:|---:|
| 1 | 2,4 | 2,400449 | 2,400668 |
| 2 | 2,5 | 2,500045 | 2,499647 |

Rispetto agli ingressi del simulatore, lo scarto massimo della pendenza, includendo i fit passanti per l’origine, è 0,027832%. Quello del rumore rispetto a 6 ADU è 0,185632%. I limiti di regressione dello 0,5% e dell’1% erano fissati prima della seconda simulazione. Non sono limiti di accettazione dello strumento.

Il lettore storico respinge il formato temporale a sette decimali. In replica il [modulo per gli orari FITS](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/e00d9749989601e514b43a251044f79df7d3433e/tools/scientific_transients/EXPOSURE_STAMP.txt) ha conservato il manifest e le statistiche delle due sessioni. La modifica di un byte nel FITS di prova ha causato il rifiuto per impronta difforme.

Nel simulatore con rumore sono state respinte 416 alterazioni temporali, due per posa. Un controllo separato ha sostituito un orario alla volta in memoria con il successivo della stessa sessione, tornando al primo dopo l’ultimo. Il controllo degli intervalli ha respinto 208 sostituzioni su 208. Le finestre derivano dal calendario simulato. ARB e RQ hanno approvato la pubblicazione diagnostica. Restano necessari i testimoni indipendenti e le acquisizioni reali su Eagle.

### BKL-051 · R07, forme sintetiche sul campo di M31

Tre esposizioni rp e un riferimento comune. Su 81 posizioni ne restano 65 dopo i controlli sui pixel e sulla sottrazione. Flussi da 250 a 16.000 nella prima esposizione, raddoppiati a ogni passo e scalati per durata nelle altre due. Nessun rumore fotonico aggiuntivo. Le misure ripetute non sono eventi indipendenti.

| Forma | Abbinamenti singoli entro 2 pixel | Fascia bassa M101 | Intermedia | Alta |
|---|---:|---:|---:|---:|
| Gaussiana | 921 | 648 | 273 | 0 |
| Impulso | 939 | 1 | 7 | 931 |
| Blocco 2×2 | 933 | 36 | 897 | 0 |
| Segmento 5×1 | 919 | 96 | 823 | 0 |

La concentrazione separa soprattutto gli impulsi. Un confronto esplorativo successivo adatta un fondo piano e un profilo ad ampiezza non negativa su 9×9 pixel. Tutti i 3.712 abbinamenti favoriscono la famiglia iniettata, già rappresentata fra i modelli. Una seconda implementazione ai minimi quadrati conferma 284 punteggi su 71 ritagli. I 119 picchi originali restano senza etichetta fisica.

A coordinate note, senza rilevazione, due flussi (2.000 e 8.000) danno 390 misure per forma. Il modello gaussiano prevale sempre per Moffat con beta 2,5 o 4 e per gaussiane allungate, ma anche per tutti i difetti sintetici diffusi 3×3 con pesi separabili 1:2:1. Le diagonali di cinque pixel favoriscono 381 volte l’impulso e 9 volte il blocco. Nessun veto automatico. Occorre verificare la persistenza tra esposizioni e usare esempi reali identificati indipendentemente.

### BKL-051 · R07, ripetizione e polarità su M31

Dai 47, 42 e 30 picchi originali si ottengono 59.220 combinazioni. Imponendo che tutte le distanze della terna siano entro 1″, 2″ e 3″ restano rispettivamente 0, 9 e 19 terne. Alcune condividono picchi. Nelle 19 terne il diametro misurato sulle immagini native fa05 varia da 74,97 a 83,74 pixel. Questo risultato è incompatibile con tre centroidi sullo stesso pixel fisso, ma non esclude artefatti della sottrazione.

Per ciascuna posa confrontata con il riferimento, le altre due pose formano una seconda coppia disgiunta. La selezione iniziale usa tutte le pose. Tra le posizioni valutabili in entrambi i versi della seconda sottrazione, 39/51 hanno un picco entro 3″ in entrambi i versi. Invertendo invece il segno sulla medesima griglia, 80/105 confronti ordinati mostrano picchi di entrambi i segni entro 3″. I denominatori cambiano con la griglia e la copertura. Questi confronti correlati non confermano sorgenti indipendenti.

La funzione offline `measure_polarity` della PR #1040 registra separatamente i due segni. Il confronto con Astropy ha verificato presenza e, quando disponibile, distanza minima su 630 riscontri (105 posizioni ripetute × tre raggi × due segni). Restano necessari i controlli esterni sulla provenienza, sulle maschere e sulla registrazione. Nessun veto automatico.

### BKL-046 · NGC 1850, residui assoluti

Sui pixel comuni della porzione esclusa dalla stima dello spostamento, la coppia senza correzione fornisce mediana e intervallo interquartile per normalizzare ciascuna immagine. Le stesse scale valgono per spostamento proposto, nullo e invertito. Lo spostamento proposto riduce il residuo assoluto rispetto a entrambe le alternative in 8/11 confronti per la mediana, 8/11 per il percentile 90 e 9/11 per il percentile 99. Nove confronti su venti restano senza stima. Diagnostica retrospettiva su suddivisioni correlate, senza correzione operativa.

ARB e RQ favorevoli alla pubblicazione diagnostica di entrambe le analisi. Nessuna qualifica scientifica o di produzione.

### BKL-051 · S1, geometria e compatibilità temporale

Due insiemi distinti. Nel primo si verificano soltanto i metadati dei 210 fotogrammi candidati. Per le 70 terne, la minima distanza fra centri di terne diverse vale 5,2923° su 21.735 confronti. Quella dagli 881 riferimenti noti vale 5,3555° su 185.010 confronti, con 77 puntamenti nominali. Tra fine e inizio dei rispettivi intervalli di esposizione intercorrono almeno 45,9712 ore. Una verifica separata con Astropy conferma le distanze. Questi dati non provano indipendenza, correttezza astrometrica o assenza di transienti. Nessun congelamento dei 59 controlli.

Il secondo insieme comprende 186 intestazioni SCI già disponibili in 62 terne storiche. Si concede una cifra dell’ultima posizione stampata per lato, ±1 ms su DATE-OBS e ±8,64 ms su MJD-OBS. Solo una posa è compatibile con orari coincidenti. Nessuna terna ammette un unico scarto costante. Una sola ammette una relazione affine crescente, stimata separatamente per terna. Per ogni coppia nella terna si dividono gli estremi della differenza di date per gli estremi opposti della differenza di MJD in unità omogenee. Si intersecano gli intervalli di pendenza e si verifica l’esistenza di una stessa intercetta.

Il margine simmetrico aggiuntivo minimo sul lato DATE-OBS, cercato a passi di un microsecondo con ricerca binaria, ha mediana 127,6375 ms. È un limite di compatibilità numerica. Nessun riferimento indipendente stabilisce quale orario descriva l’apertura. Nessuna correzione applicata.

### BKL-046 · NGC 1850, inversione della griglia

Riportando la prima immagine sulla griglia della seconda con la trasformazione inversa, il giudizio sul miglioramento rispetto a spostamento nullo e invertito concorda per tutti gli 11 casi valutabili ai percentili 50, 90 e 99. Migliorano rispettivamente 8, 8 e 9 casi. I supporti di pixel differiscono. Le 33 decisioni riutilizzano pose e traslazioni e restano correlate. Nessuna correzione operativa.

ARB e RQ favorevoli alla pubblicazione diagnostica. Restano aperte la qualificazione temporale e la validazione scientifica.

### BKL-051 · F06, variazione della luce tra flat

La PR #1045 misura il contrasto simmetrico 2(A−B)/(A+B) sull’intero campo e in 16 zone. A e B sono le somme dei rispettivi flat dopo sottrazione del dark abbinato. L’escursione è la differenza tra contrasto massimo e minimo delle zone. Un test con colonne alternate mostra che variazioni interne alla zona possono annullarsi.

Simulazione con 12 repliche per scenario, 12 livelli e due coppie di flat per livello su 384×384 pixel. La pendenza in ingresso vale 2,4 ADU per elettrone. Le simulazioni condividono i dark fra scenari della stessa replica. Ogni riga riassume 288 coppie per i contrasti e 12 stime della pendenza libera per gli scostamenti. Tutti i valori sono mediane.

| Illuminazione | Contrasto globale assoluto (%) | Escursione (punti percentuali) | Scostamento pendenza campo (%) | Scostamento pendenza centro (%) |
|---|---:|---:|---:|---:|
| Uniforme stabile | 0,0032 | 0,0638 | −0,042 | −0,057 |
| Risposta spaziale fissa | 0,0031 | 0,0590 | −0,009 | −0,114 |
| Variazione globale 1% | 1,0001 | 0,0658 | +0,386 | +0,131 |
| Variazione globale 5% | 4,9999 | 0,0613 | +8,776 | +2,498 |
| Gradienti orizzontali opposti ±1% | 0,0672 | 3,0421 | +132,341 | +33,083 |

Le ultime tre condizioni mantengono la stessa mappa di risposta fissa. Il centro copre metà di ciascun asse. Il gradiente mostra perché il solo contrasto globale può nascondere variazioni che alterano la stima. Il controllo numerico separato conferma i contrasti nelle 1.440 coppie.

In una seconda verifica sul manifest sintetico da 208 FITS a 2752×2160 pixel, 48 confronti impiegano 192 file distinti. I 16 dark brevissimi restano fuori dal confronto. Escursione mediana di 0,0100 punti percentuali. Nessuna soglia decisionale o qualifica della QHY695A. Restano necessarie acquisizioni reali su Eagle.

### BKL-046 · DECam S12, confronto tra amplificatori

Otto coppie reali di flat di cupola su due notti, con pose da 1, 4, 8 e 12 secondi. Sottratto l’overscan per riga su ciascun amplificatore, sono disponibili 96 regioni da 128×128 pixel per confronto. I contrasti globali hanno segno concorde per tutte le coppie e differiscono al massimo di 0,004649 punti percentuali. La mediana della distanza fra i percentili 95 e 5 dei contrasti locali vale 0,0272 punti per A e 0,0282 per B.

La misura DECam usa finestre, statistiche e riferimenti diversi dalla simulazione F06. Non dispone di dark abbinati e non fornisce una calibrazione trasferibile alla QHY695A. ARB e RQ favorevoli alla pubblicazione esplorativa di entrambe le analisi.

### BKL-051 · R07, sensibilità della graduatoria su M31

Per ogni posa si confrontano la registrazione iniziale e 12 perturbazioni lungo un asse alla volta, nei due versi. Scala fotometrica invariata, rumore ristimato. I cataloghi sono correlati. Un picco senza riscontro non ha un vicino positivo entro 3″ nel catalogo iniziale della posa. Questa condizione non dimostra che sia un artefatto.

| Spostamento (pixel) | Positivi | Senza riscontro | Tra questi, con un negativo entro 3″ |
|---|---:|---:|---:|
| 0,1 | 358 | 52 | 42 |
| 0,25 | 356 | 87 | 58 |
| 0,5 | 386 | 134 | 42 |

La tabella usa 41×41 pixel validi in tutte le configurazioni per ciascun centro positivo, con cataloghi iniziali e negativi integrali per la ricerca dei vicini. Rimangono 90 dei 119 picchi iniziali. Con la finestra comune 9×9 applicata anche ai vicini ne restano 116 e i conteggi senza riscontro sono 68, 115 e 169. I due segni da soli non giustificano un veto.

Per le 3 coppie di pose, 3 raggi di associazione e 13×13 combinazioni per coppia e raggio, si contano 1.521 confronti. Si richiede un solo vicino reciproco. Per la prima coppia entrambe le posizioni dell’associazione sono entro 3″ da AT 2023yvj in tutte le 169 combinazioni per raggio. Ordinando per il punteggio più debole della coppia, il rango varia da 1 a 16, da 1 a 17 e da 3 a 17 per raggi di 1″, 2″ e 3″. Nessuna associazione vicina al bersaglio nelle coppie con la terza posa. Analisi retrospettiva con riferimento comune, senza conferma indipendente.

### BKL-046 · Orion, errori gestiti durante la lettura

Otto repliche temporanee con il lettore invariato. Si verificano il ripristino delle quattro DACL, la possibilità di scrivere di nuovo e 14 impronte invariate in ciascuna replica. Un esito ordinario e sette rifiuti. In due rifiuti l’osservazione era già avvenuta. Un errore tardivo richiede verifica prima di riprovare.

In altre quattro repliche, un solo processo su quattro crea in esclusiva il file esterno del tentativo. Nessuna nuova creazione finché il nome resta occupato, anche con file vuoto o alterato. La prova non garantisce esecuzione esattamente una volta, integrità del contenuto, protezione dalla cancellazione o recupero dopo arresto improvviso.

ARB e RQ favorevoli alla pubblicazione esplorativa di entrambe le verifiche. Nessuna modifica al coordinatore o qualifica di produzione.

### BKL-051 · S1, capacità aggiuntiva sui metadati

Mantenendo invariate le 70 terne iniziali, si possono affiancare al massimo 25 terne tra i 182 gruppi dell’inventario storico filtrato. Il calcolo considera solo la prima finestra idonea per gruppo. Si controllano gli identificativi delle immagini, il giorno UTC, la richiesta, l’oggetto e la proposta. Tra le finestre devono trascorrere almeno 24 ore. La separazione dei centri fra gruppi deve superare 5° con margine numerico. Sono esclusi anche i centri troppo vicini ai riferimenti di sviluppo.

Il certificato contiene un esempio compatibile di 25 terne con 75 immagini distinte. Copre inoltre tutti i 182 gruppi con 25 insiemi, ciascuno formato da gruppi incompatibili a due a due. Si può prendere al massimo un gruppo per insieme. I due limiti coincidono per questa enumerazione. L’esempio non costituisce una selezione operativa. Restano da verificare calibrazione, tempi e indipendenza prima di congelare la campagna.

### BKL-046 · Orion, interruzione del processo di scrittura

Il figlio termina con codice 73 senza eseguire la chiusura ordinaria del file di prova. Dopo la creazione e dopo la scrittura nel buffer si osservano zero byte. Dopo flush e dopo fsync si osservano 32 byte. Quattro tentativi di creazione esclusiva per ciascun caso vengono respinti, 16 su 16. Un file presente ma vuoto impedisce il riuso del nome e richiede ispezione prima di riprovare. La replica temporanea non copre cancellazione, riavvio o perdita di alimentazione.

ARB e RQ favorevoli alla pubblicazione dei risultati aggregati. Nessuna qualifica di produzione.

### BKL-051 · S1, confronto temporale delle 210 intestazioni

Le 210 intestazioni LCO corrispondono all’inventario. Nelle 70 terne entrambe le rappresentazioni temporali ordinano le pose allo stesso modo. UTSTART coincide con l’orario di DATE-OBS e la durata fino a UTSTOP coincide con EXPTIME. Le tre verifiche condividono la stessa fonte. Su 189 pose WCSERR vale zero e su 21 è diverso da zero. Si contano 62 terne senza segnalazioni e 8 con almeno una segnalazione. Sono stati controllati 1.701 casi di alterazione in memoria.

Confrontiamo le posizioni temporali relative della seconda posa fra la prima e la terza. Assumiamo per ogni posa margini di ±1 ms su DATE-OBS e ±8,64 ms su MJD-OBS. Sono ipotesi diagnostiche, indipendenti dal numero di decimali trasmessi dall’API. Una sola delle 62 terne senza segnalazioni ammette una trasformazione affine crescente entro questi margini. La mediana del margine aggiuntivo necessario su DATE-OBS è 104,798 ms. Il calcolo razionale è stato ricontrollato per intersezione degli intervalli di pendenza. Non si applica alcuna correzione.

In un campione storico separato di 186 esposizioni FITS, entrambe le rappresentazioni collocano l’intera esposizione nel rispettivo blocco osservativo. Il margine minimo è 20,518 s per DATE-OBS e 17,17536 s per MJD-OBS. Solo 61 delle 62 terne storiche condividono gli stessi estremi di blocco tra le tre pose. Il contenimento non identifica l’orario più accurato.

ARB e RQ favorevoli alla pubblicazione diagnostica. Rimane UNKNOWN per la provenienza temporale verificata. Per i 59 controlli S1 occorrono ancora prova dell’ora di acquisizione, calibrazione, indipendenza e revisione prima del congelamento. Nessun controllo qualificato da questa analisi.

### BKL-051 · S1, provenienza degli orari nel campione storico

Il [dizionario FITS di LCO](https://lco.global/documentation/data/fits-headers/) associa DATE-OBS all’apertura dell’otturatore e prevede che MJD-OBS rappresenti lo stesso istante. Nei metadati di 138 grezzi distinti associati a 46 terne storiche, 137 differenze assolute superano ±9,64 ms come margine diagnostico combinato. Per ciascuna posa lo scarto fra i due campi concorda entro 0,005 ms con quello del FITS elaborato. Il disaccordo è quindi già osservabile nei metadati dei grezzi. Il confronto non costituisce una lettura indipendente del sensore.

Le 40 versioni ICSVER risultano dai FITS elaborati. Per ogni terna esclusa si stima un offset dalla mediana degli scarti delle altre terne della stessa versione. Nessuna delle 12 terne valutabili rientra nel margine su tutte le pose. Richiedendo anche la stessa camera, una sola combinazione si ripete e nessuna delle due terne supera la verifica. La copertura non consente di attribuire il problema a una versione.

Sulle 186 pose storiche PIPEVER individua 21 revisioni candidate di [BANZAI](https://github.com/LCOGT/banzai). In tutte, la lettura di DATE-OBS in lco.py usa UTC. L’unica assegnazione diretta alla chiave letterale rilevata in quel file riguarda i master di calibrazione. Esempi nelle versioni [1.0.5](https://github.com/LCOGT/banzai/blob/2f8de0a50a0d8b62802d8abacc90fa6103fa6736/banzai/lco.py#L178) e [1.17.0](https://github.com/LCOGT/banzai/blob/8c20311a62f231a72d48885b9502a0987eae09a0/banzai/lco.py#L223). L’analisi statica non certifica le build installate e non esclude modifiche indirette o dipendenze esterne.

ARB e RQ favorevoli alla pubblicazione diagnostica. Rimane necessaria una fonte temporale attestata per le osservazioni. Nessuna correzione applicata.

### BKL-051 · R08, confronto degli orari su 2024 MK

Per le dieci pose 21–30 della stessa visita abbiamo richiesto a [JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html) la posizione astrometrica topocentrica a metà esposizione, calcolando gli istanti prima con DATE-OBS e poi con MJD-OBS. Le posizioni riferite a DATE-OBS coincidono con quelle archiviate alla precisione restituita. Fra le due serie la separazione varia da 0,0345″ a 0,0484″. La posa 24 resta esclusa dal raffinamento per la maschera e conserva l’esito originale.

| Centratura | Residuo mediano DATE | Residuo mediano MJD | DATE inferiore | DATE inferiore dopo compensazione |
|---|---:|---:|---:|---:|
| Picco | 0,380″ | 0,404″ | 9/9 | 5/9 |
| Differenza | 0,383″ | 0,414″ | 9/9 | 6/9 |

Per ciascuna posa e ipotesi temporale la compensazione sottrae il residuo vettoriale medio delle altre otto nel piano tangente. Il vantaggio dipende in parte da uno scarto comune. Una visita con misure correlate non identifica la causa e non qualifica gli orari UTC.

### BKL-046 · NGC 1850, trasferimento della normalizzazione

Mediana e intervallo interquartile di ciascuna immagine sono stimati sul solo lato di addestramento usando la coppia senza spostamento. Si applicano gli stessi parametri sul lato opposto per confrontare spostamento stimato, nullo e inverso. Su 20 confronti, 9 hanno supporto insufficiente. Lo spostamento stimato riduce il residuo assoluto rispetto a entrambe le alternative in 8 degli 11 confronti valutabili per ciascuno dei percentili 50, 90 e 99. Rispetto alla normalizzazione locale cambia solo il percentile 99 della coppia 9–10, asse X, lato di addestramento negativo, che perde il vantaggio.

ARB e RQ favorevoli alla pubblicazione esplorativa. Il riuso delle immagini limita l’indipendenza dei confronti. Nessun aggiornamento dei criteri scientifici.

### BKL-051 · R08, confronto con Gaia DR3 e orari di 2023 DZ2

Due finestre consecutive di dieci pose della stessa visita, immagini 11–30. Le due ipotesi di metà esposizione basate su DATE-OBS e MJD-OBS danno posizioni [JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html) separate da 0,652″ a 0,874″. La prima finestra storica 1–10 conserva il suo esito.

Dal [catalogo Gaia DR3](https://gea.esac.esa.int/archive/) sono state estratte 6.094 sorgenti entro 0,5° con G inferiore a 17, RUWE inferiore a 1,4 e moto proprio disponibile. Le coordinate sono propagate linearmente con il moto proprio, senza parallasse. La ripartizione è stabile per identificativo stellare. Si richiede la corrispondenza reciproca entro 2″ e il secondo vicino oltre 8″ in entrambe le direzioni. Le rilevazioni entro 15″ dalle posizioni previste o misurate del bersaglio sono escluse dalla stima e dalla verifica stellare.

Per ogni posa, almeno 169 stelle stimano la traslazione mediana per asse e almeno 63 altre stelle la verificano. La mediana dei residui stellari diminuisce in tutte le pose. La mediana fra le 20 mediane passa da 0,098″ a 0,066″.

| Centratura | DATE con residuo minore prima della correzione | Dopo traslazione Gaia | Dopo compensazione alternativa sul bersaglio |
|---|---:|---:|---:|
| Picco | 19/20 | 19/20 | 10/20 |
| Differenza | 20/20 | 20/20 | 11/20 |

Nella posa 29 il picco dopo la traslazione Gaia favorisce MJD, mentre la differenza favorisce DATE. Il confronto alternativo sottrae a ciascun residuo vettoriale la media delle altre nove pose della stessa finestra per ciascuna ipotesi, senza traslazione Gaia. Può assorbire anche uno scarto temporale comune. Le pose sono correlate. ARB e RQ favorevoli alla pubblicazione esplorativa, senza qualifica UTC né modifica degli esiti di accettazione.

### BKL-051 · R08, controllo Gaia DR3 su 2024 MK

Lo stesso metodo applicato a 2023 DZ2 è stato ripetuto sulle nove pose utilizzabili di 2024 MK. La posa 24 resta esclusa dal raffinamento per la maschera. Per questo campo il catalogo filtrato contiene 1.951 stelle. La prima suddivisione usa lo stesso criterio di separazione del caso DZ2. Si alternano poi i quattro quarti definiti dal primo byte di SHA-256 dell’identificativo Gaia per verificare la sensibilità alla scelta delle stelle.

Con almeno 39 stelle per stimare la traslazione e 8 per verificarla, il residuo mediano stellare migliora in tutte le pose per ogni suddivisione. Nella prima, la mediana delle nove mediane scende da 0,397″ a 0,030″. Sulle stesse pose, il confronto fra posizioni JPL e centri corretti produce il seguente risultato.

| Metodo | Pose con residuo minore per DATE-OBS nelle quattro suddivisioni |
|---|---|
| Picco | 6/9, 6/9, 6/9, 6/9 |
| Differenza | 3/9, 4/9, 3/9, 3/9 |

Il precedente vantaggio di DATE-OBS in 9/9 pose senza traslazione non si conserva. Il risultato dipende dal metodo di centratura. Le quattro suddivisioni riutilizzano le stesse immagini e condividono parte delle stelle di stima. ARB e RQ favorevoli alla pubblicazione esplorativa. Nessuna scelta automatica di un orario, qualifica UTC o modifica della campagna.

### BKL-051 · Stelle Gaia all’epoca delle immagini

I moduli delle PR #1075, #1076 e #1077 stimano la traslazione, associano le stelle e propagano le direzioni Gaia DR3 con il moto proprio. Usando un’epoca rappresentativa per visita e velocità radiale iniziale nulla, il confronto con Astropy sulle 8.045 righe dà uno scarto massimo inferiore a 0,057 microsecondi d’arco. Il confronto usa gli stessi dati e anni giuliani. ERFA ha sostituito distanze mancanti.

| Campo | Pose | Righe Gaia | Associazioni invariate rispetto al modello lineare |
|---|---:|---:|---:|
| 2023 DZ2 | 20 | 6.094 | 4.790 |
| 2024 MK | 9 | 1.951 | 586 |

Le 5.376 associazioni includono stelle ripetute. Le variazioni delle componenti di traslazione e delle mediane dei residui di verifica restano sotto 0,029 microsecondi d’arco. Due dischi simulati concentrici di raggio 600″ conservano tutte le coppie. Restano da verificare la copertura effettiva con le maschere e una fonte temporale indipendente per UTC.

### BKL-046 · NGC 1850, verifica spaziale della normalizzazione

Abbiamo mantenuto la normalizzazione stimata sulla metà di addestramento e diviso la regione di verifica in due lungo l’altro asse. Ogni zona contiene almeno 3.079 pixel. In 8 confronti su 11 lo spostamento proposto riduce il residuo assoluto rispetto sia allo spostamento nullo sia a quello inverso al P50, P90 e P99 in entrambe le zone. Tutti gli otto risultati favorevoli provengono dalle coppie di visite 1–2 e 5–6. Per 9–10, asse X e lato di stima negativo, solo la seconda zona migliora al P50. Servono verifiche su visite indipendenti.

ARB e RQ hanno approvato la pubblicazione diagnostica di entrambe le analisi. Restano invariati i criteri di accettazione scientifica e lo stato di produzione.

### BKL-051 · S1, orari e maschere delle terne di riserva

Nelle 186 immagini storiche il campo TIMSYER compare 24 volte. Dodici valori sono zero. Nei dodici casi positivi il massimo è 2,4363 ms, mentre lo scarto minimo fra DATE-OBS e MJD-OBS è 1.977,88 ms. Il confronto non identifica l’orario corretto.

Sulle 70 terne iniziali abbiamo considerato per ogni inizio di esposizione l’intervallo che comprende entrambe le letture con margini ipotetici di ±1 ms per DATE e ±8,64 ms per MJD. Con EXPTIME fisso, anche nel caso più sfavorevole le esposizioni restano separate di almeno 4,61756 s. Questi margini servono a verificare la sensibilità del risultato. La provenienza UTC resta da qualificare.

Alle 62 terne iniziali con WCSERR pari a zero si aggiungono 25 terne di riserva con intestazioni concordanti, senza sostituzioni. Nel gruppo iniziale di 62 nessuna coppia di terne condivide un nome di bias, dark o flat. L’indice pubblico consultato contiene 297 prodotti BPM distinti e ha restituito una pagina vuota con rinvio alla successiva. La copertura va considerata incompleta.

| Terne | Totale | Nome maschera e camera concordi | Di cui al livello zero |
|---|---:|---:|---:|
| Iniziali senza segnalazioni WCS | 62 | 52 | 48 |
| Riserva | 25 | 21 | 19 |
| Insieme | 87 | 73 | 67 |

Fra le 52 versioni disponibili per 32 nomi, a parità di nome coincidono valori e posizioni dei pixel non nulli. Due nomi restano senza riscontro nelle query. Non è accertato quale file sia stato applicato storicamente.

Le 67 terne con riferimento al livello zero usano 27 nomi distinti. Considerando solo questo vincolo, scegliendo 59 terne si ottengono da 58 a 97 coppie con nome condiviso. Il calcolo somma, per ogni gruppo di n terne selezionate, n(n−1)/2. La programmazione dinamica esplora tutte le numerosità ammesse. Il minimo coincide con la somma dei 59 costi marginali più bassi.

Prima del congelamento occorre valutare come i difetti comuni incidano sui controlli e documentare indipendenza, calibrazione, incertezza e riferimento nullo. ARB e RQ favorevoli alla pubblicazione diagnostica. Nessun controllo selezionato o qualificato.

### BKL-051 · S1, persistenza dei pixel e ricerca locale

Delle 67 terne candidate con riscontro nominale di livello zero, 50 condividono 15 nomi di maschera con lo storico dopo la rimozione dei suffissi dei file. Le prove sui pixel usano esclusivamente lo storico di sviluppo. Per ogni terna si considerano persistenti i pixel segnalati in tutte e tre le pose. Tra 57 coppie storiche con geometria dichiarata concorde e nome comune, il rapporto mediano fra intersezione e unione è 0,97748. Una sola coppia comparabile ha un nome diverso. Questi dati non isolano la causa della sovrapposizione.

Per ciascuna di 50 terne storiche abbiamo costruito maschere aggiuntive dalle altre terne con la stessa geometria e lo stesso nome. La variante filtrata ignora i bit di valore 2 e 8 nella sola stima della persistenza. Conserva ogni segnalazione della posa valutata. La controprova V2 ha verificato entrambe le regole, unione e intersezione, in 100 confronti. La prima variante della controprova è scartata.

Su 74.463 righe di catalogo nelle 150 immagini, l’unione senza filtro escluderebbe altre 147, 190 e 218 aperture libere rispettivamente ai raggi 0, 2 e 4 pixel. Con il filtro il conteggio aggiuntivo è zero a tutti e tre i raggi. Su 595.676 campioni casuali a posizione nota, con ripetizioni, le esclusioni scendono da 1.713 a 3. In questa prova l’incremento del punteggio è imposto dalla costruzione del segnale.

#### Ricerca dei massimi senza fornire la posizione al rilevatore

Su 4.700 finestre di 48 × 48 pixel, cinque presentavano già un massimo entro due pixel dal punto scelto. Nelle altre 4.695 abbiamo aggiunto gaussiane di larghezza σ pari a 1, 1,6 o 2,2 pixel in posizioni distanti oltre 12 pixel dai centri catalogati. Le ampiezze di picco sono multipli della deviazione assoluta mediana locale scalata per 1,4826. Il rilevatore cerca massimi locali sopra o alla soglia 5 con un filtro a media nulla. La posizione nota serve poi a verificare il recupero entro due pixel. Le maschere aggiuntive intervengono dopo la ricerca.

| Ampiezza | Solo maschera originale | Unione aggiuntiva | Unione filtrata aggiuntiva |
|---|---:|---:|---:|
| 2 | 238 | 237 | 238 |
| 4 | 4.217 | 4.201 | 4.217 |
| 8 | 4.658 | 4.640 | 4.658 |

Un secondo calcolo ha verificato i massimi di 2.336 prove su 19 immagini. Le finestre sono riutilizzate alle tre ampiezze. I segnali sono deterministici, senza rumore fotonico aggiunto. Non si può dedurre completezza, indipendenza o sensibilità fisica. La campagna confermativa resta aperta.

### BKL-046 · NGC 1850, ampiezza dello spostamento

Sulla metà di stima, la minimizzazione del residuo assoluto mediano fra i fattori 0, 0,5, 1 e 1,5 sceglie nove volte il fattore unitario e due volte lo zero. Sulla metà di verifica, sia la scelta adattiva sia il fattore unitario migliorano in 8 degli 11 confronti rispetto a spostamento nullo e inverso per ciascuno dei percentili 50, 90 e 99. Il campione riutilizza le stesse visite. Manca un vantaggio sistematico che giustifichi la modifica del metodo.

ARB e RQ favorevoli alla pubblicazione esplorativa delle due analisi. Nessuna modifica alle procedure operative.

### BKL-051 · Origine delle esclusioni nelle maschere S1

Il modulo diagnostico della PR #1088 riproduce 200 maschere su 200. Un secondo calcolo con confronti espliciti dei valori e minimo o massimo fra visite ha restituito le stesse impronte dei piani di byte. Nelle 4.700 finestre senza iniezione, oltre 12 pixel dal centro catalogato più vicino, si contano 365 massimi positivi e 279 negativi, questi ultimi rilevati invertendo il segno dei dati. L’unione aggiuntiva integrale ne conserva 360 e 278. I cinque positivi esclusi sono in una sola finestra. L’unione filtrata conserva tutti i massimi. La distanza dal catalogo non stabilisce se siano falsi positivi.

Le perdite simulate alle tre ampiezze (1, 16 e 18) interessano 18 finestre distinte di quattro immagini in due terne. In ogni posizione di maschera responsabile del veto entro quattro pixel dal massimo, tutte e tre le esposizioni della terna di addestramento riportano il valore 2. Il risultato riguarda i dati storici. Restano da validare la semantica dei flag per versione e il trasferimento a dati indipendenti.

### BKL-046 · NGC 1850, registrazione diretta sui pixel

Per ognuna delle cinque coppie di visite abbiamo usato quattro divisioni spaziali sovrapposte. Dopo la proiezione WCS, una ricerca a pixel interi seguita da passi di un quarto di pixel minimizza il residuo assoluto mediano su una metà sottocampionata. Sulla metà opposta confrontiamo i percentili 50, 90 e 99 con lo spostamento nullo e quello inverso. I pixel validi sono comuni agli spostamenti di ciascuna ricerca. Ampliando la griglia cambia anche il margine escluso.

Con limite di tre pixel per asse, 19 confronti su 20 migliorano su tutti i percentili e 12 soluzioni toccano il bordo. A otto pixel migliorano 20 su 20, con quattro soluzioni al bordo. Per le sole visite 9 e 10, estendendo a dodici pixel, tutti e quattro i miglioramenti persistono con spostamenti interni alla griglia (X da 4 a 5, Y da 8,25 a 8,5 pixel). Analisi esplorativa a posteriori su dati riutilizzati. Rimane necessaria una verifica indipendente prima di applicare il metodo in produzione.

### BKL-051 · Campione preliminare S1 e verifica degli orari

Alle 87 terne preliminari si aggiungono cinque terne individuate su 24 date del 2018 e del 2025. Su 2.371 pose inventariate abbiamo esaminato 35 header distinti per 17 finestre, in parte sovrapposte. Per una giornata abbiamo sostituito la terna con errore WCS con un’altra richiesta prima di qualsiasi analisi dei pixel. Le cinque terne rispettano il controllo WCS, la separazione dei centri di almeno cinque gradi e gli intervalli di almeno 24 ore dalle altre finestre considerate. Il totale sale a **92 terne preliminari e 38 nomi di maschera**. Nessuna qualificazione o congelamento.

Nei 35 header la durata coincide con UTSTOP meno UTSTART. Nelle 15 pose delle cinque terne, DATE meno MJD varia da 1,30592 a 11,70636 secondi. Il confronto con gli header grezzi della stessa esposizione riproduce lo scarto in 15 casi su 15. Il controllo con Astropy conferma la conversione numerica. La [specifica LCO](https://lco.global/documentation/data/fits-headers/) prevede lo stesso istante per i due campi. La causa e il riferimento UTC effettivo restano da accertare.

#### Separazione e sensibilità statistica

Nel campione precedente di 87 terne, 86 non condividono nomi di bias, dark o flat con le 120 terne di sviluppo. Includendo la maschera, ne restano 18. Sullo sviluppo, in 57 coppie con nome di maschera e geometria uguali, il supporto persistente filtrato coincide più spesso alle stesse coordinate che in ciascuno degli otto controlli traslati di 16 pixel per asse attivo. Una sola coppia con nome diverso è confrontabile.

La PR #1092 simula gruppi indipendenti con dipendenza beta-binomiale interna. Sui 34 nomi delle 87 terne, per 59 controlli ipotetici senza false segnalazioni e correlazione interna assunta pari a 0,05, il limite superiore unilaterale al 95% varia dal 5,089648% al 5,497128% secondo la distribuzione nei gruppi. La coincidenza dei pixel non misura tale correlazione. Restano necessari 59 controlli reali indipendenti secondo il piano V1.

#### Maschere di sviluppo

Nelle due terne di addestramento responsabili delle esclusioni simulate il codice BANZAI usa il valore 2 per la saturazione. A bersaglio di confronto fisso, ignorando anche il valore 8 nella sola stima della persistenza, i pixel aggiuntivi esclusi dall’unione sulle 50 terne passano da 14.594 a 7.797 e i mancati riscontri restano 2.621. Con centri di catalogo subpixel le esclusioni aggiuntive sono zero su 73.809 aperture libere di raggio quattro pixel e quattro su 72.254 a raggio sedici.

### BKL-046 · NGC 1850, controllo geometrico sui picchi

Nelle visite 9 e 10 lo scarto mediano di andata e ritorno raggiunge 1,25 pixel in una divisione. Su 24 coppie di picchi comuni nella metà di verifica di quella divisione, la mediana delle distanze scende da 0,874 a 0,251 pixel usando la traslazione mediana delle coppie trovate nella metà di stima. Le corrispondenze di verifica dipendono dalle soluzioni diretta e inversa. Sulle altre quattro coppie di visite il metodo migliora la mediana rispetto alla soluzione diretta in 11 divisioni su 16. Le divisioni si sovrappongono e i picchi non costituiscono un riferimento astrometrico indipendente. Nessun cambio operativo.

## 24 dicembre · Influenza di una posa di bias sulla calibrazione

Per BKL-051 e BKL-046 distinguiamo i campioni. Le 33 coppie dei nove rilasci ordinari R4 (serie 00–03 e 05–09) comprendono **5 coppie di bias e 28 di flat**. Il confronto dedicato ai soli flat su dieci serie comprende anche la serie storica 04.

Nella serie 00 abbiamo confrontato tutte le 45 coppie dei dieci bias da 1 ms del C8 con 695A-M. Sulla differenza delle due immagini abbiamo diviso la varianza campionaria delle somme in blocchi disgiunti 16×16 per 256 volte la varianza campionaria dei singoli pixel. Il rapporto sul fotogramma intero varia da **5,576 a 7,698** nelle nove coppie con la posa 0000 e da **0,720 a 1,051** nelle altre 36. Il ricalcolo con somme intere concorda entro 3 × 10⁻¹⁵.

Abbiamo confrontato la combinazione completa con quella ottenuta omettendo una posa alla volta. Sulla mappa delle differenze abbiamo misurato l’escursione tra le medie di 135 fasce orizzontali di 16 righe. Omettendo 0000 si ottengono 2,4542 unità digitali per la media e 1,8110 per la mediana. Con le altre omissioni i massimi sono 0,5557 e 0,5131. Un secondo calcolo conferma tutte le 20 escursioni.

ARB e RQ hanno approvato la pubblicazione esplorativa. Le coppie condividono immagini e il confronto è retrospettivo su una sola sequenza. La causa resta aperta. Nessuna esclusione automatica o modifica della calibrazione. Archivio privato F06-Bias-Replay-20261224.zip con SHA-256 `dd15ff45e63880dc12bbc6d367bb3bb9685c693c1fba4db1eaaff730226bbf46`.

### Controllo delle bande e verifica del pilota F06

La [PR #1100](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1100) introduce una misura condivisa da BKL-051 e BKL-046. Sulla differenza tra due bias, il modulo confronta le medie di bande orizzontali di 16 righe tra metà sinistra e destra. Ripete il confronto tra metà superiore e inferiore su bande verticali.

**Dati reali del C8.** Nelle nove coppie con 0000 la covarianza orizzontale è compresa fra 14,35 e 20,71 ADU². Nelle altre 36 varia fra 0,17 e 1,07 ADU². Il modulo riproduce 180 statistiche entro 3,56 × 10⁻¹⁵. In 7.560 sostituzioni appaiate per regione, mantenendo tre coppie e cambiando solo 0000 nella quarta, l’aumento massimo della stima del rumore con 0000 rispetto alla posa sostitutiva è dello 0,08770% sul fotogramma e dello 0,12726% al centro. La stima aggregata può quindi variare poco in presenza di struttura spaziale. I dieci bias sono riutilizzati e non consentono di stabilire una causa.

**Pilota sintetico.** Su 208 FITS simulati abbiamo verificato l’ordine temporale delle otto coppie di dark da 10 ms. Aggiungendo bande alternate di ±4 ADU a una copia in memoria di un fotogramma per coppia, la covarianza orizzontale passa da valori prossimi a zero a 16,071–16,145 ADU². La covarianza verticale resta invariata per questa iniezione. Un secondo calcolo sugli stessi semi conferma 64 valori. Le statistiche originali di calibrazione restano identiche.

ARB e RQ hanno approvato la pubblicazione diagnostica. Nessuna soglia di esclusione. La verifica strumentale della QHY695A richiede ancora EAGLE3 stabile, esposizioni reali e riscontro indipendente degli orari. Le impronte dei due archivi privati sono registrate in f06SplitBands nel file di conoscenza di entrambe le milestone.

### Ordine delle esposizioni F06 e riuso delle calibrazioni S1

La [PR #1103](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1103) controlla la sequenza di acquisizione. Su 208 FITS sintetici sono stati respinti 344 scambi interni ai gruppi, 208 omissioni, 208 duplicazioni e l'inversione delle sessioni. Il controllo separato dei metadati di salvataggio accetta anche una data obsoleta. Serve ancora il confronto con gli orari reali di EAGLE3.

Nel [driver QHY di NINA](https://github.com/isbeorn/nina/blob/2393eae581145ed5b8114bf07c48ca2580540fd5/NINA.Equipment/Equipment/MyCamera/QHYCamera.cs#L1286) il tempo iniziale precede il comando. [Advanced API](https://github.com/christian-photo/ninaAPI/blob/cdd73909091f9d864dfa607586981b278ed1a18e/ninaAPI/WebService/V2/Application/Image.cs#L79) assegna la data di IMAGE-SAVE dopo il salvataggio. Le versioni installate restano da verificare. In simulazione con otto impulsi di 10 ms a intervalli di 15 s, il campionamento ogni 100 ms perde tutti gli impulsi in 90 fasi su 100, quello ogni 250 ms in 240 su 250, con passo di fase di 1 ms.

Sui 20 dark del 16 settembre, in quattro gruppi da cinque, il primo dark di ogni gruppo ha la correlazione media più alta fra metà opposte delle bande rispetto al modello del bias 0000 di ottobre. Dopo la rimozione del gradiente lineare il risultato resta in tre gruppi. Una sola sessione di dark non basta per stabilire la causa o escludere immagini.

Su 92 terne LCO, il massimo senza ripetere nomi normalizzati di bias, dark e flat è 91. Includendo la maschera scende a 38. Escludendo anche i nomi delle 120 terne di sviluppo i massimi sono 90 e 17. Su altri 3.598 record di 36 date, entrambe le terne passate al controllo degli header riusano una maschera dello sviluppo. Sono scenari di sensibilità. I nomi da soli non dimostrano indipendenza o dipendenza statistica. Criteri della campagna invariati.

Per BKL-046 Orion, in replica temporanea, quattro tentativi di rinomina sono stati respinti con errore 32 durante la custodia. La rinomina è riuscita dopo il rilascio. La prova non garantisce protezione persistente. Le impronte delle evidenze sono in `exposureOrderAndCalibrationLabels` per entrambe le milestone.

### Verifica degli orari S1 e trasferimento su NGC 1850

**BKL-051.** La ricerca per camera e data di calibrazione ha restituito 2.519 record dopo le esclusioni. Su 12 terne esaminate, una presenta errori astrometrici e due non riportano i nomi di bias, dark e flat. Delle nove rimanenti si possono combinare al massimo sei terne in sei configurazioni, considerando etichette, separazione temporale e distanza fra campi. È un controllo preliminare sui metadati. Non dimostra indipendenza statistica.

Per ciascuna esposizione abbiamo confrontato il primo inizio e l'ultima fine ricavati dagli orari disponibili, includendo i tempi grezzi quando presenti e la durata dichiarata. Nei 18 intervalli interni alle terne il margine minimo fra esposizioni è 13,02248 s nelle ipotesi provate. Le differenze assolute fra gli intervalli da UTSTART e da MJD variano da 46,04 a 2.136 ms.

L'ora siderale apparente calcolata da MJD è più vicina a LST rispetto al calcolo da UTSTART in 12 esposizioni fa su 12 e in 6 kb su 15. Il confronto con Astropy riproduce 108 residui entro un microsecondo usando la stessa libreria ERFA. La verifica numerica non stabilisce quale orologio sia corretto. Nessuna esposizione ha ottenuto la prova UTC richiesta per la campagna.

**BKL-046.** In replica Orion, la custodia ha impedito due sostituzioni del file e due scritture tramite collegamento fisico. Tutte sono riuscite dopo il rilascio. Il controllo riguarda la sola durata della custodia.

Su NGC 1850 la correzione basata sui picchi, rispetto alla traslazione diretta, riduce insieme mediana, percentile 90 e massimo delle distanze sulle corrispondenze comuni senza diminuire il numero di abbinamenti in 10 divisioni spaziali su 16. I risultati per coppia di visite sono 4, 1, 3 e 2 su quattro. Le divisioni riusano immagini e non sono prove indipendenti. Nessuna sostituzione automatica del metodo.

Le impronte sono in `cameraTimingAndPeakTransfer` nei due profili di conoscenza. L'archivio S1-Orion-NGC1850-Checks contiene i controlli siderali e dei picchi. Le prove Orion sono in Orion-Replace.

### Contrasto locale su M101 e M31 e stabilità su NGC 1850

**BKL-051.** La [PR #1111](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/1111) misura la frazione di segnale del picco nel quadrato di 3×3 pixel circostante. Abbiamo riprodotto 2.095 punteggi su M101. Le otto divisioni scambiano esposizione, riferimento e parità degli indici di posizione fra calibrazione e valutazione. Sugli impulsi sintetici rilevati, gli errori singoli passano da 13 a zero su 473 confronti. Altri 451 confronti non danno una rilevazione univoca. La variante è stata scelta dopo aver visto gli errori. I riferimenti riusano le stesse esposizioni.

Trasferendo su M31 tutte le otto soglie di M101, per ciascuna forma abbiamo provato 65 posizioni, tre esposizioni e sette livelli positivi. Fra i 1.365 tentativi per forma, i 939 impulsi rilevati superano tutte le soglie. Sotto tutte le soglie cadono le 921 gaussiane rilevate, ma anche 933 blocchi e 919 segmenti. Il solo contrasto non separa questi segnali.

**Confronto delle forme su M31.** A due livelli di segnale, per ogni forma aggiuntiva abbiamo 387 rilevazioni univoche su 390 tentativi. Con modelli diagonali e diffusi, 384 segmenti inclinati su 387 sono ancora attribuiti alla gaussiana. Aggiungendo otto orientamenti, tutti i 387 sono attribuiti ai segmenti, ma anche una delle 921 gaussiane iniziali. Aggiungendo inoltre larghezze gaussiane pari a 0,8 e 1,2 volte la nominale, tutte le 921 tornano gaussiane. La stessa variante attribuisce alla gaussiana un blocco su 933 e 15 impulsi doppi su 387. Le prove riusano campi e siti, con iniezioni sintetiche senza rumore fotonico aggiuntivo. Nessuna esclusione automatica o stima del tasso reale di falsi positivi.

**BKL-046.** Su NGC 1850 il raffinamento riduce la distanza fra le traslazioni stimate sulle metà opposte in quattro confronti su otto. In tre migliorano anche entrambe le mediane sulle metà di verifica. Rimuovendo una corrispondenza di addestramento alla volta, per 496 omissioni complessive, tutte le 11 divisioni favorevoli su 16 conservano il vantaggio sulla mediana. La variazione massima dello spostamento è inferiore a 0,03946 pixel. Gli abbinamenti restano fissi e le divisioni si sovrappongono.

Le impronte dei sei archivi sono in `localContrastAndShiftStability` nel file di conoscenza di entrambe le milestone.
