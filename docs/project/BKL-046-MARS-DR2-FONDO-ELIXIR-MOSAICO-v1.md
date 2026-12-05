# BKL-046 · IC 1805 · Riferimento osservativo per MARS DR2

Questo aggiornamento estende il [confronto Pan-STARRS1–IGAPS](BKL-046-MARS-DR2-FONDO-PS1-IGAPS-v1.md). Le misure sono offline. La prova PixInsight e la qualifica scientifica del riferimento restano aperte.

## Ricostruzione CFHT e confronto tra strumenti

Per tre notti MegaPrime del 2017 è stata ripetuta la calibrazione con grezzi, bias, flat e maschere nominati nei FITS Elixir. Su 28,26 milioni di pixel validi, il 99º percentile del residuo assoluto per amplificatore è 1,56–1,91 ADU. Gli scarti di ±1/256 ADU sui pixel esclusi sono riprodotti dall'arrotondamento float32 di BSCALE e BZERO. La maschera è il criterio di esclusione. [Elixir](https://www.cfht.hawaii.edu/Instruments/Imaging/Megacam/dataprocessing.html)

Una posa alternativa del 15 dicembre porta da 24 a 38 le aperture comuni a 5 arcsec sulle tre notti CFHT, due visite IGAPS e quattro pose Pan-STARRS1. Tutte le 38 aperture sono valutate sui blocchi riservati. La posa alternativa migliora la previsione rispetto al piano del bersaglio del 53–65% con IGAPS e del 25–46% con Pan-STARRS1. Le due pose del 15 dicembre appartengono alla stessa notte.

Il modello MP9602 include ottica e sensibilità media del mosaico. L'atmosfera CFHT è esclusa. A parità di risposta al continuo piatto, il rapporto CFHT/IGAPS è 1,053 e quello CFHT/Pan-STARRS1 è 0,866 per una riga Hα isolata. Aggiungere la banda stretta Hα di IGAPS al modello con bande larghe migliora la previsione di CFHT in tutti i 24 confronti a 2,5 e 5 arcsec. La banda stretta include anche continuo e altre righe. Nessuna correzione di banda è stata applicata ai pixel. [MegaCam](https://www.cfht.hawaii.edu/Instruments/Imaging/Megacam/specsinformation.html) · [INT/WFC](https://www.ing.iac.es/astronomy/instruments/wfc/performance.html) · [Pan-STARRS1](https://doi.org/10.1088/0004-637X/750/2/99)

## Mosaico diagnostico IGAPS

Lo spostamento del campo da 0,50° di 0,125° verso est porta la copertura campionata dall'89,7% al 99,953% nella prima versione. Nel mosaico da 1024 × 1024 pixel restavano 493 pixel senza dati. Il recupero di altri 212 pixel porta la seconda versione al 99,973% di copertura, con 281 pixel senza dati, di cui 10 entro la posa pilota. La correzione con soli offset per CCD riduce l'RMSE delle giunzioni sui blocchi riservati del 39–45%.

Le quattro iniezioni artificiali, dopo il riadattamento degli offset, producono un errore massimo dello 0,039% sulla forma e dello 0,0021% sul flusso in apertura. Sul cielo reale, nelle 38 aperture a 5 arcsec, la versione con offset migliora la previsione rispetto alla versione senza offset del 42–65% per CFHT e del 15–45% per Pan-STARRS1. Si misura la struttura relativa in un campo, senza calibrazione assoluta o corrispondenza delle PSF. Per tre FITS aggiuntivi e una mappa di confidenza acquisiti via HTTP, le impronte fissano i byte e l'origine del trasporto resta da autenticare.

## Prerequisiti della prova MARS

Il campo da 0,50° soddisfa il criterio geometrico ricavato dallo script AstrometricRegistration fornito con PixInsight. Il comportamento del binario MGC sul catalogo interno resta da verificare. Prima dell'avvio servono Gaia DR3/SP nella sessione del launcher, la lettura da SPFC delle curve candidate distinte per IC 1805 e M20, la scelta documentata per i pixel senza dati e per i limiti di campo, il descrittore revisionato e l'ammissione del coordinatore comune.

Il protocollo conserva la tolleranza del 5% per forma e flusso delle quattro iniezioni. Il limite del 20% per la norma residua del gradiente è una proposta da revisionare. Resta necessaria la qualifica di un riferimento osservativo indipendente prima di qualsiasi chiusura scientifica.

## Residuo spaziale e spostamento uniforme

Il replay sul set FITS congelato usa un modello artificiale uguale al gradiente introdotto. Il residuo spaziale centrato è nullo. La mediana superiore del modello introduce uno spostamento uniforme di 0,575 ADU e lascia nella norma grezza il 14,61% della norma iniziale. Sottraendo il 75% del gradiente, il residuo spaziale è il 25,00% e quello grezzo il 27,30%. Nessun pixel della maschera congelata ha subito clipping in questi controlli.

Per ciascuna delle quattro iniezioni, assorbire nel modello il 5% del segnale produce un errore di forma centrato del 5%. La prova nativa dovrà conservare residuo grezzo, residuo spaziale centrato, spostamento uniforme, clipping ed errore di flusso in apertura. La tolleranza di progetto e gli esiti nativi restano da verificare.

## Impronte delle evidenze interne

| Evidenza | SHA-256 |
| --- | --- |
| Replay Elixir, tre notti | `06f7dfaf78b4e777ab67f1fe4d123a9e87806a14e6f3e8fd175f19c36404ca57` |
| Posa alternativa e maschere | `d1e89f26beffe31d5042a1a2e734532548dc2e5c908ef9341950f6a958b46770` |
| Risposte di banda | `920bd228b484f1ba134283ef760945c8596bd5a5735178b1095546d9c6f9670e` |
| Controllo Hα | `83338681e07f8e6f6bd913e16f3991aae0b51e58fe71f235844fe905d7fe8b61` |
| Mosaico diagnostico | `ea7bc022c188407bfcd0860a2a872a11efd5fdf95b314834140bbaf268e227c7` |
| Iniezioni nel mosaico | `725bc7e0f873f1c4aff635f8dae79d3c034b9e2103498a407bace3b516b4d3ed` |
| Confronto del mosaico sul cielo | `0ae39ff71b7fc2dad4ca48b6200477639069a382fd450934cfd5e7721c2251c4` |
| Mosaico diagnostico, seconda versione | `ef90a11766d42cadeb912c20554b50dd203c7e6687b765e0a711fc4380787bf4` |
| Decomposizione del residuo | `e26d9a44bbb10c869e73990c8d273b9df606222d2fc8ed3d84533af576db7125` |

Questo aggiornamento contiene testo, risultati aggregati e impronte. Dati e script di riproduzione restano in archivio. La consegna integrale v571 e la conoscenza v1.146 conservano il proprio perimetro di distribuzione.

## Rilettura FITS e collaudo delle metriche

La verifica richiede l'impronta di ingresso, maschera e prodotto, la
scala ADU fissata e l'associazione univoca fra campo e metodo. Nei
collaudi respinge campo o scala difformi, bytes con impronta diversa,
geometria alterata, valori non finiti nella maschera e FITS privi di
checksum. Il confronto astrometrico campiona una griglia di 5×5 punti.

Sul riferimento sintetico IC 1805 tutti e quattro i casi di segnale
rispettano i limiti numerici candidati. Il controllo negativo elimina
il gradiente e cancella il profilo debole `broad-05`. Lo scoring respinge
questo esito anche con residuo di gradiente pari a zero. Il collaudo
del clipping rileva esattamente due campioni forzati per caso, uno
sotto il minimo e uno sopra il massimo, lasciando invariata la mediana.
Sul prodotto nativo il clipping richiede anche il modello e la sua
rilettura.

Il [file di conoscenza](BKL-046-MARS-CONOSCENZA-SCORING-FITS-v1.json)
riporta le impronte dei fascicoli H/K. Restano aperti la verifica
Gaia DR3/SP e SPFC in PixInsight, la prova nativa con IC 1805 e M20
e il confronto con un riferimento indipendente sul cielo reale.

## Configurazione della verifica di copertura

Il controllo IC 1805 / M20 usa MGC in modalità modello, filtro R e scala di 1024 pixel. La scala automatica, i mosaici di riferimento e la correzione ai bordi sono disattivati. I limiti di campo restano attivi. Il configuratore rileva le proprietà mancanti e confronta i valori riletti con quelli richiesti. Dodici casi offline verificano il contratto con un'istanza simulata.

Un esito positivo richiede la rilettura del modello firmato. Solo dopo un modello IC 1805 verificato si interpreta l'esito di M20. Un limite geometrico ha un esito distinto. Per concludere che manca la copertura serve una causa esplicita attribuita all'invocazione M20. Un errore generico lascia la causa indeterminata.

Il [file di conoscenza del preflight](BKL-046-MARS-CONOSCENZA-PREFLIGHT-v2.json) collega descrittore, configuratore, calibrazione e controlli sugli output. La tabella MARS e la rilettura delle proprietà vanno ancora qualificate nella build della VM. Alla verifica, la cartella di acquisizione prevista conteneva zero file Gaia DR3/SP XPSD. La prova nativa richiede il pacchetto revisionato e l'ammissione del coordinatore.

## Separazione spaziale e campionamento IC 1805

Con 38 aperture comuni, tutti i profili con blocchi o margini maggiori perdono copertura, lasciando valutabili 10–25 aperture. Una griglia annidata da 65 × 65 riproduce le 38 misure e trova 136 aperture comuni per il mosaico IGAPS, quattro pose Pan-STARRS1 e tre notti CFHT. La variante usa le maschere e la distanza dalle stelle per selezionare le aperture. Conserva le stesse osservazioni e richiede la copertura del mosaico IGAPS.

Cinque dei sei profili più distanziati raggiungono la soglia diagnostica dell'80%. Gli offset del mosaico riducono l'RMSE CFHT in tutti e 15 i confronti, del 23–86%, e migliorano 15 dei 20 confronti Pan-STARRS1. I cinque peggioramenti riguardano PS1-3 o PS1-4. Tre persistono anche escludendo dal riepilogo il blocco con il contributo maggiore al peggioramento, senza riadattare il modello. I confronti sono correlati e la causa strumentale rimane da accertare. Il riferimento sul cielo resta da qualificare.

## Gradiente additivo e campo di sensibilità

Il controllo usa il campo reale IC 1805 con perturbazioni sintetiche note. L'osservazione è M(B+S)+A, con immagine di base B, segnale S, sensibilità M e gradiente additivo A. Sono fissati 6 controlli e 24 FITS con segnale iniettato. Due ricostruzioni producono la stessa matrice di impronte. L'errore relativo massimo L2 di quantizzazione è 0,00234%.

Il riferimento numerico che sottrae A e poi divide per M supera tutti e 24 i casi. Al livello del 10%, il trattamento per sola sottrazione ripristina il fondo e lascia tutti gli otto segnali oltre la tolleranza diagnostica del 5%. La rilettura FITS del caso broad-05 con gradiente presente misura un residuo del fondo inferiore a 0,001 ADU RMS, con un errore del 6,19% in flusso e del 7,14% in forma. Per questo il protocollo conserva separatamente le tre misure. Restano da fissare il limite del fondo applicabile al caso nativo e la provenienza dei prodotti di PixInsight.

Nel confronto sul cielo, sostituire le misure con quelle della skycell alternativa nelle 11 aperture comuni lascia tutti e cinque i peggioramenti PS1, con una variazione massima di 2,2 punti percentuali. Con una posa PS1 esclusa a turno, gli offset migliorano 16 confronti su 20. Con una notte CFHT esclusa a turno, gli offset migliorano 15 confronti su 15. Le prove riusano le stesse osservazioni e il riferimento resta da qualificare.

## Controllo degli offset MDW con VTSS

Il campo Cas06 copre almeno il 90% di 14 dei 28 fasci WHAM di IC 1805. Fra le 27 coppie dei gruppi di validazione, la concordanza di segno con H-alfa VTSS corretto per il continuo è 24 su 27, sia prima sia dopo gli offset MDW. Le coppie condividono fasci e il confronto non usa le intensità WHAM. Restano aperte l'ampiezza degli offset, la risposta misurata del fascio e la calibrazione assoluta. [Dati e documentazione VTSS](https://www1.phys.vt.edu/~halpha/)

## Preflight della prova di formato FITS

Su DSG-Shared, la candidata v3 del launcher di qualifica ha verificato 13.393 file del runtime, inclusi 578 con più collegamenti NTFS nella directory protetta del runtime Python. I collaudi con un testimone Qt hanno usato un registro R4 isolato. I risultati della qualifica nativa dovranno ancora essere raccolti in due avvii distinti, ciascuno ammesso dal coordinatore. Il launcher della successiva prova FITS richiede entrambi i risultati e le relative ricevute canoniche. ARB e RQ per la candidata restano da acquisire. Zero avvii PixInsight e zero chiusure scientifiche in questi collaudi.
