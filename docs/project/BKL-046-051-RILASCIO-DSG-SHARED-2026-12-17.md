# BKL-046 e BKL-051 — verifica di rilascio del 17 dicembre 2026

Aggiornamento alle 21.13 UTC, dopo la firma della candidata R14 su DSG-Shared. Entrambe le milestone sono attive. La priorità operativa è BKL-051.

## BKL-051 · Calibrazione F06

| Passaggio | Risultato verificato | Limite |
| --- | --- | --- |
| R11 su dieci flat M51 QHY695A | Cinque coppie, mappe di media e varianza salvate e riaperte, copie conservate e verificate | Acquisizione grafica fermata da `QT_WINDOW_SIZE`. PixInsight chiuso normalmente con codice 0. Disposizione storica con originali conservati, senza rilascio ordinario |
| Confronto diagnostico R11 | 150 confronti. Residuo nullo per media ed estremi, massimo 1,0842 × 10⁻¹⁹ per la varianza | Non autentica da solo la sessione scientifica e non misura il guadagno della camera |
| Supervisione R12 | Desktop da 1280 × 720 pixel logici e 1920 × 1080 fisici. Acquisitore e firmatario accettano fino a 2048 × 1200 senza ridimensionamento. Superati 22 test in replica | Fotogramma acquisito. Verifica della console fallita. Chiusura ordinaria osservata con codice zero, senza rilascio firmato |
| Registro comune R4 con custodia R17 | Revisioni ARB e RQ, quattro ricevute, sette controlli di rollback e rilettura di 21 file su 21. Preflight riuscito e ammissione R12 | L’ammissione autorizza un tentativo. Il risultato scientifico richiede verifiche separate |

### Impronte SHA-256

| Evidenza | Impronta |
| --- | --- |
| Archivio R11 | `3b0ef7663e53586f1558eb70e883b61631ac77a83b619ccf0cc8c21e818d737d` |
| Soggetto F06 R12 | `978d6a9f266043c76f872c71f008953ace5ebeb42a4da8ca65c2e0cc62bb4ff8` |
| Soggetto comune R12 | `c83981f1e3e1c51eb087d66a4ad36df92fd9abe1df9c47de02891bc52201b09a` |
| CURRENT R12 installato al momento della prova | `369aebd2e826e14b70ad00daec6b94314e421520572adc3a17ccf652c8c0743a` |

Attestazione pubblica F06: [PR #659](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659#issuecomment-7809636101), commit `759eac228548158203d4a96c76f3da5627a7755e`.

## BKL-046 · Risultati indipendenti

La replica SCM M20 ha verificato l’isolamento DPAPI in sessione 0 e l’assenza di una seconda firma al replay. La qualifica scientifica MARS e PSF rimane aperta.

Il controllo dell’intestazione FITS TESS conferma TDB, giorni e riferimento BJD 2457000. Su 993 cadenze, 959 sono utilizzabili. Le 22 cadenze tardive richiedono un confronto temporale separato. La selezione entro 30 giorni non dimostra simultaneità.

Per 30 Dor, 17 controlli su 42 cambiano segno variando il quantile di addestramento della PSF a ciascuna apertura. Le mediane delle escursioni sono 0,01104 mag a 0,4″ e 0,00817 mag a 0,6″. Prima di attribuire il segnale a variabilità intrinseca occorre quantificare contaminazione e incertezza con una PSF comune.

## Percorso critico

Per BKL-051 il prossimo traguardo è un rilascio ordinario verificato con chiusura del processo originale. Prima di ampliare il campione va riservato spazio sufficiente sul volume di uscita, che disponeva di circa 3,26 GiB al preflight. Seguono calibrazione strumentale, allineamento e sottrazione tra epoche, verifica astrometrica, associazione delle tracce, sensibilità, falsi positivi e negativi. Restano validi i vincoli S1–S5 e i criteri di accettazione strumentale.

Per BKL-046 proseguono in parallelo i controlli quantitativi delle sette famiglie e l’integrazione MARS. Mancano ancora le durate delle campagne rappresentative per stimare giorni lavorativi e data di rilascio. Il rapporto 21/21 misura la verifica dell’installazione. Non fornisce una percentuale complessiva di completamento.

I servizi fissi per ridurre le richieste di elevazione restano in fase sperimentale. Nessuna autorizzazione a pubblicare osservazioni astronomiche deriva da questa verifica.

## BKL-051 · Recupero R13b e candidata R14

R4 ha ammesso R13b alle 21.06 UTC. Il registro della richiesta contiene solo `STATUS` e `PREPARE`. Il controllo `NATIVE_BUDGET_PRECISION` ha fermato la preparazione prima di `START`. PixInsight non è partito. Dopo le revisioni ARB e RQ, entrambi i custodi Python sono usciti con codice zero alla chiusura del canale. La disposizione storica sotto blocco ha preservato gli originali. Archivio SHA-256 `0a7ca7e05d35a958b77aacb3703e6e9de1a840b44680ef8582a0c9cb59ca16ed`.

R14 confronta la scadenza con la somma esatta di origine e durata. Se il valore rappresentabile supera il limite, arretra di un passo. La replica ha riprodotto il difetto e verificato 5.515 casi, oltre a scadenza UTC e inversione del tempo. Il limite resta 2.700 secondi. Dopo ARB e RQ sono state emesse quattro ricevute per il launcher e il coordinatore. Il pacchetto contiene 23 componenti del launcher e 128 moduli Python. Soggetto F06 SHA-256 `598f452d7b99fdedf21fd20e8e9b4b5714ae654b4f940536b86900c065260774`.

La finestra di installazione apre alle 22.06 UTC, dopo l’uscita dell’osservatore precedente. Restano da verificare rollback, installazione, nuova ammissione e chiusura autenticata. Il tempo di attesa non misura il lavoro scientifico residuo.

## BKL-046 — TESS Orione e 30 Dor (MUSE)

Il controllo TESS ha usato il cutout reale del settore 6, camera 1 CCD 1, con quattro PRF pubbliche e sette sorgenti congelate. Il FITS dichiara `TIMESYS=TDB`, `TIMEUNIT=d`, `BJDREFI=2457000`, `BJDREFF=0`. La conversione esplicita a TCB individua 959 cadenze valide su 993, di cui 22 tardive e 937 altre. La finestra tardiva copre 0,437484 giorni e ricade nel criterio ±30 giorni rispetto alla notte DECam. Non stabilisce simultaneità con DECam.

| Modello PRF | Contrasto target (e⁻/s) |
|---|---:|
| 7×7, senza gradienti | +22,76135 |
| 7×7, 14 gradienti | +74,908995 |
| 9×9, senza gradienti | −21,88831 |
| 9×9, 14 gradienti | +55,123638 |

Riproduzione offline su input e algoritmo congelati: 137 scalari confrontati con differenza massima 0, uguaglianza JSON esatta. La sensibilità alle iniezioni ±0,05 pixel comprende 4 modelli × 9 spostamenti, 7 sorgenti per variante, 252 colonne di risposta. Il caso senza spostamento recupera l'identità entro 10⁻⁸. Nelle perturbazioni assiali il recupero del target va da 0,98538 a 1,01133. La massima contaminazione vicino→target passa dal 3,268% senza gradienti allo 0,617% con i gradienti. per le diagonali dal 4,326% allo 0,762%. I gradienti rendono il modello più mal condizionato (66,21–72,44 contro 4,73–5,10) e la variazione di contrasto resta dipendente dal modello. Le iniezioni unità stimano la risposta locale del modello. non misurano la distribuzione astrofisica delle incertezze né contaminanti sconosciuti.

30 Dor: 42 controlli comparabili per aperture 0,4 e 0,6 arcsec. La variazione cromatica assoluta mediana dopo PSF comune è 0,00934/0,00894 mag. L'escursione mediana su tre anelli di fondo è 0,00403/0,00344 mag con 7/42 inversioni di segno. Su tre quantili d'addestramento FWHM è 0,01104/0,00817 mag con 17/42 inversioni per ciascuna apertura. La normalizzazione è il rapporto tra flusso di ciascuna banda nell'apertura e quello della stessa banda nell'apertura di riferimento di 1 arcsec. il colore è −2,5 log10 del rapporto delle frazioni rosso/blu e la differenza è seconda visita meno prima. Le origini WCS e i quantili sono scenari di sensibilità, non osservazioni indipendenti. La sensibilità geometrica e al fondo impedisce l'attribuzione robusta della variabilità alla sorgente e della variazione cromatica.

Evidenze e impronte SHA-256 (riscontri locali):

| File | SHA-256 |
|---|---|
| Conoscenza R2 | `d6763acc73c8172f44b9e54f01b9105ea53fa22c5f30b5c58e3e409da3fabc95` |
| Piano candidato | `2458ef129f82deb11e1bcff34b5158494fef3cb8f3ca76f090a6b38fbdbfc132` |
| Supplemento tempi e normalizzazione | `e002e94e5317b0d98eaaea204200e1581acf8aa5b8a2db9e7e3c2347069ada61` |
| Riproduzione TESS | `a3b37c838f9fc33508dd6d1e640379633697987e397c575f44d2a76cb14248fe` |
| Script iniezioni | `593082241d644131e1656caa8a650943a05b2e90744beaefbb0de1ca0259ae7a` |
| Riscontro iniezioni | `2b6c64e1e2804a9cf4d33658085dfb50e82f246e03632a166e1432a785b5c8a1` |
| Sintesi iniezioni | `79346661c6f7d8c7fedbce83c2d4b4bf0b1da54cdf04ef906018f5ecf9960cd3` |

## BKL-051 — F06, confronto dei prodotti nativi R11 e R12

Le due prove hanno prodotto cinque coppie misurate, dieci ingressi UINT16 e mappe mean/variance Float64. Le evidenze sono state conservate e l'uscita dei processi originali osservata. l'accettazione scientifica è falsa. R11 si è fermata con `QT_WINDOW_SIZE`. R12 con `F06_CONSOLE_CONTROL_COUNT` dopo RETAIN. Il confronto per campione degli archivi R11 e R12 conferma l'identità dei 5.944.320 campioni per mappa (geometria 2752 × 2160 × 1), con hash dei payload pixel identici. La verifica indipendente intera ha accumulato somme e quadrati su dieci campioni UINT16 per pixel, normalizzando mean con `total/(10*65535)` e varianza campionaria con `(10*squares-total*total)/(90*65535**2)`. Confronta le mappe R12 Float64 little-endian e registra errori assoluti. convalida i riferimenti e gli hash delle cinque coppie di input.

| Mappa | SHA-256 payload pixel R11/R12 | Errore massimo rispetto al riferimento intero | Errore mediano |
|---|---|---:|---:|
| mean | `d6a3e0b718eeac9d45b79fc904232ab5a8459b75dd9c87fef2b52af1f2a5d756` | 2,220446049250313×10⁻¹⁶ | 0 |
| variance | `4a2c94484017df59bea0216be868f585c94dc4bd9bcbc0f01f90756678c6fa09` | 1,7211709488207383×10⁻¹⁸ | 1,8295911660692887×10⁻¹⁹ |

Il prodotto numerico è ripetibile e coincide con il riferimento indipendente entro differenze di arrotondamento osservate. Il riscontro non sostituisce la convalida del contratto scientifico, l'osservazione della console, la chiusura ordinaria supervisionata e la ricevuta di rilascio del coordinatore.

| Evidenza | SHA-256 |
|---|---|
| R11 archivio | `3b0ef7663e53586f1558eb70e883b61631ac77a83b619ccf0cc8c21e818d737d` |
| R12 archivio | `4a2216c43267fcfd616b858c77ec8c810e397c4d54c06329ff0c2ecb964f0d2e` |
| Script confronto pixel | `79c6bbeba11b3d1bf8cfe2c35d64729af72b8e42ef4432c13badd3f61474daed` |
| Riscontro confronto | `c3398409733bfc745763d693d5f5efbb9ebd64a63db42a67868ec0059a4398c6` |
| Riferimento intero | `82aa0a1b22db57fbbE2cc6966f1d83540cdde9d9072777d445e9b45f04c49951` |
| Riscontro riferimento intero | `b334c634db27c94e742c9ffd28ea0015f3fc1a786fae0a1a450c422624e6a003` |

## Prossimo traguardo della Roadmap

- Priorità BKL-051: qualificare la raccolta della console e il supervisore PJSR nella sessione interattiva, ripetere una prova nativa con nuova ammissione R4 solo dopo le revisioni richieste. valutare la chiusura con tutti i criteri F06 congelati. I risultati numerici R11/R12 e i dati originari restano evidenza diagnostica già utilizzabile.
- In parallelo BKL-046: congelare il piano TESS/MUSE con i controlli reali, i limiti e le soglie di incertezza, verificare gli input effettivi e l'implementazione nativa, acquisire le revisioni richieste e procedere dopo ammissione R4. Nessuna chiusura scientifica attribuita ai controlli offline.
