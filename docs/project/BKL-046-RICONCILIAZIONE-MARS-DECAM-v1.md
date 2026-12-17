# BKL-046 · Rendiconto MARS DECam

Sei riscontri verificati per impronta entrano nel rendiconto e nel file di conoscenza per DIFFUSE_BACKGROUND/1, DIFFUSE_BACKGROUND/3 e PSF_PIXEL/3.

- Le quattro pose per campo verificano supporto numerico comune su 59.167 delle 66.049 posizioni TAN. Rimangono 6.882 posizioni senza supporto comune.
- Il confronto a zeropoint comune conserva scarti di forma in Orion e M20. L'esclusione Gaia più ampia cambia fortemente la composizione e la copertura di M20.
- La larghezza del nucleo stellare è misurata nella stessa banda. In Orion un filtro stimato su 116 stelle riduce la differenza di larghezza su 117 stelle di verifica, con sovracorrezione residua. Lo scarto di forma sullo stesso supporto resta circa 9,3%.
- La predizione da due coppie disgiunte migliora l'RMSE di Orion del 18,3% con maschera Gaia. In M20 peggiora del 3,0%.

Queste misure separano supporto geometrico e risposta relativa. Per la validazione restano la reazione nativa ai bordi e alle lacune, il riferimento diffuso indipendente con bilancio d'incertezza e la qualificazione della PSF spaziale e cromatica. Le chiusure rimangono a zero. Il rendiconto conserva 4.920 requisiti e 14.521 criteri tracciati. Restano aperti 25 assi, sette famiglie e 19 criteri Owner.

Due esecuzioni hanno prodotto gli stessi byte. La rilettura dell'archivio H ha verificato tutti i membri.

| Artefatto | SHA-256 |
| --- | --- |
| BKL046-riconciliazione-MARS-DECam-v1.zip | 4b345a85c6b2cd83011a2a156ec807252862f47aafbdb4eb0663ea0c872e0108 |
| rendiconto.json | 5e7d1c43ac49f57eb2c862d0860078fbd284f2818c51d201ce34d538285e6de0 |
| conoscenza-addendum.json | a8b22c39f8c5be3028cd58f611db50a434721265858c14974737dc00b50fb5bd |
| fonti.json | 9836bfc0189f5a0fc3450fa837ddee4e908c4896a4a7ad0543e088f3710e9d93 |

## Ali della PSF stellare

Il controllo di apertura usa gli stessi identificativi Gaia, CCD e valori del nucleo già verificati. La misura è la frazione di flusso tra 2,5 e 4 arcsec rispetto al flusso entro 4 arcsec. La replica è identica byte per byte. [Metodo della curva di crescita](https://docs.astropy.org/projects/photutils/en/stable/user_guide/curves_of_growth.html)

| Campo | Coppie valide / CCD | Delta mediano della frazione | Segno negativo con tutte le stime del fondo |
| --- | ---: | ---: | ---: |
| Orion | 204 / 12 | −1,323 punti percentuali | 59/204 |
| M20 | 13 / 8 | −0,069 punti percentuali | 0/13 |

In Orion il delta nominale è negativo in 203 coppie su 204. L’uso dei quattro quadranti dell’anello per stimare il fondo rende il segno stabile in 59 coppie. La sensibilità al fondo limita l’uso della misura come vincolo sulle ali. Restano aperti il confronto cromatico e la risposta oltre 4 arcsec. Le chiusure scientifiche restano a zero.

| Artefatto | SHA-256 |
| --- | --- |
| BKL046-MARS-DECam-PSF-ali-v1.zip | 7827825ee5fa93d8ce2c6b3fb1108b0bd28f447709d5e3d41e619d20edf41474 |
| riscontro.json | f89a75325aa6e52a92f074a46ab24337040762f92d279a04725bd148389d3090 |

### Controllo cromatico

Gaia DR3 ha restituito tutte le 217 stelle del campione delle ali. Per 190 stelle il rapporto segnale/rumore è almeno 20 in BP e RP. Il confronto fissato tra BP−RP ≤ 1,2 e BP−RP ≥ 1,7 resta senza coppie per assenza di stelle nel primo intervallo. [Catalogo Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html)

Nel confronto esplorativo tra i colori disponibili, a parità di CCD e con differenza in G ≤ 0,30 mag, Orion fornisce 40 coppie su 11 CCD e M20 ne fornisce due su due CCD. Il contrasto nominale della stella più rossa rispetto alla meno rossa è rispettivamente +0,165 e +0,075 punti percentuali con uguale peso per CCD. Nessuna coppia conserva il segno con tutte le stime del fondo. La qualifica cromatica resta aperta.

Archivio H `BKL046-MARS-DECam-PSF-cromatica-v1.zip`, SHA-256 `9eb829e8e4b4b2cec3a9a034a9b97b2c2efd78be8137e8636d0017adbfdeba27`.

La verifica mirata ha trovato 166 stelle blu Gaia DR3 in Orion e 1.240 in M20 nella copertura catalogata. Dopo l’isolamento di 18 arcsec e il controllo della geometria rimangono 8 e 9 occorrenze proiettate sulle due pose di Orion e 14 e 15 in M20. Tutte le 46 occorrenze hanno il pixel centrale DQ=3, che indica saturazione nelle versioni CP delle pose InstCal. Si confermano zero coppie blu utilizzabili nel campione fissato. Le pose brevi già acquisite richiedono ancora qualifica. [Gaia DR3 presso AIP](https://gaia.aip.de/metadata/gaiadr3/gaia_source_lite/) · [NOIRLab Data Handbook, tabella 4‑6](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf#page=97)

Archivio H `BKL046-MARS-DECam-PSF-copertura-blu-v1.zip`, SHA-256 `a9a4f494dbe814ccb09e4f3b7668a67d1f57692516242f3c1202388888098671`. La replica dei dati fissati coincide byte per byte.

### Controllo blu nelle pose calibrate da 30 s

Le intestazioni FITS collegano SCI e DQ delle esposizioni Orion 1149003/1149013 (CP V5.5) e M20 177761/177762 (CP V3.3.0). La posa M20 177762 corrisponde a `dec050439.fits.fz` per identificativo di esposizione e OBSID. Sono state misurate le coppie SCI/DQ InstCal v1. [Archivio NOIRLab](https://astroarchive.noirlab.edu/)

| Campo | Stelle blu isolate | Proiettate per posa | Coppie nucleo / stesso CCD | Coppie ali |
| --- | ---: | ---: | ---: | ---: |
| Orion | 11 | 10 / 10 | 5 / 5 | 4 |
| M20 | 19 | 13 / 15 | 1 / 0 | 0 |

Il pixel centrale ha DQ diverso da 3 in tutte le 48 occorrenze proiettate. Rimangono esclusioni per difetti DQ nel nucleo, soglie di saturazione, supporto del fondo e rapporto segnale/rumore. In Orion la FWHM mediana aumenta di 0,403 arcsec nella seconda posa sulle cinque coppie dello stesso CCD. Nelle quattro coppie con misura delle ali, l'incremento nominale mediano della frazione tra 2,5 e 4 arcsec è di 3,760 punti percentuali. Tutte e quattro conservano il segno con le stime del fondo dai quadranti. Le pose brevi appartengono a visite diverse da quelle da 150 s. Per qualificare il confronto cromatico servono controlli rossi contemporanei abbinati per CCD e magnitudine. Le chiusure scientifiche restano a zero.

| Artefatto | SHA-256 |
| --- | --- |
| BKL046-DECam-pose-brevi-calibrate-v1.zip | 1eadd78bec833f6fe078ca5764c15993d955a2bcb8332fc691dd3f8afc0bb2c9 |
| Orion-misure-v1.json | 4ff28f35603176f455e9929a8a79aa685d231410ad48645892f0e751223b7989 |
| M20-misure-v1.json | 5a7c278f63ef3f223bd471366904c5a0410611b2e92203e5a5f8e207161d1327 |

Le repliche dei due rapporti coincidono byte per byte. L'archivio sullo storage H contiene gli estratti FITS, le risposte d'archivio e il codice di riproduzione, con 90 elementi riletti e verificati per impronta. PixInsight è rimasto chiuso.

#### Confronto simultaneo blu–rosso da 30 s

Su ciascun CCD sono state abbinate stelle Gaia DR3 con BP−RP ≤ 1,2 e BP−RP ≥ 1,7, entro 0,30 mag in G e con le stesse sorgenti osservate in entrambe le pose. Il filtro conserva due coppie in Orion, sui CCD S11 e S15. In M20 manca una stella blu misurata sullo stesso CCD in entrambe le visite. [Gaia DR3 presso AIP](https://gaia.aip.de/metadata/gaiadr3/gaia_source_lite/)

In Orion il contrasto mediano rosso meno blu della FWHM è +0,0133 e +0,0129 arcsec nelle due visite. Per le ali il contrasto mediano è −0,0631 e +0,0121 punti percentuali, con variazione mediana fra le visite di +0,0752 punti percentuali. Nessuna delle coppie conserva il segno con tutte le stime del fondo dai quadranti, nelle singole visite o nella variazione fra visite. Il confronto è descrittivo, con due coppie e copertura parziale. Rimangono aperte la qualifica cromatica, la risposta oltre 4 arcsec e l'estensione all'intero campo di PSF_PIXEL/3.

| Artefatto verificato sullo storage H | SHA-256 |
| --- | --- |
| BKL046-DECam-pose-brevi-cromatico-v1.zip | 94aa0dadbc80f1ad99c14d6db564846a1f55a365d6555d34d8a0248fee259e82 |
| riscontro.json | 3fdc490d760227e3c579735b0d9c587b9a819e704abee72e32483ea80910e92e |
| BKL-046-MARS-DECAM-CONOSCENZA-v3-addendum.json | 55256d45e82817d89498a2e149952ce326901e5c442c77af394dd3f2c957f3c9 |

Le repliche fotometriche e del confronto coincidono byte per byte. L'addendum collega entrambe le verifiche sulle pose brevi alla conoscenza v1.171 consolidata. Chiusure scientifiche a zero.

### Preflight della prova nativa Gaia su DSG-Shared

Il launcher candidato v2 vincola l'impronta del documento di fiducia al codice incluso nel soggetto di revisione. Nel collaudo il launcher consegnato rifiuta l'ancora assente prima dell'avvio del custode. Una fixture in memoria verifica l'accettazione dei byte attesi e il rifiuto della sostituzione con impronta coerente. Le due esecuzioni hanno prodotto lo stesso esito. L'importazione del padre Python e la verifica dei sei file canonici di R4 sono riuscite su DSG-Shared.

| Artefatto verificato sullo storage H | SHA-256 |
| --- | --- |
| BKL046-MARS-DECam-Gaia-launcher-v2.zip | c4a7b8c7355ee2ae6eebdd01e202ddd3f14e7d58437dcda0bd21adbf44ad1d78 |
| riscontro.json | f21bfe546cd6c0fd41f79f21e2853d9b7e99513722575c38ca73a1b6d6d53fec |

Per congelare il soggetto operativo servono le chiavi pubbliche di produzione attestate e un riscontro nativo della classe Win32. Le due catture storiche attestano il titolo e l'identificativo di accessibilità, con classe Win32 assente. Le revisioni indipendenti e le autorizzazioni operative dovranno riferirsi al soggetto di produzione. Il collaudo non ha richiesto ammissione e PixInsight è rimasto chiuso.

#### Rilettura delle qualifiche console per il selettore Gaia

I due piani della qualifica console su DSG-Shared corrispondono alle impronte predisposte, incluse le sorgenti e i binari installati. Il supervisore legge titolo e classe Win32 dalla finestra del processo originale. Il nuovo lettore collega marcatore, sorgente, cattura, intento di chiusura e prova di uscita alle ricevute canoniche e richiede due prenotazioni distinte con lo stesso selettore. Due repliche sintetiche hanno confermato il formato e il rifiuto di otto mutazioni o riutilizzi.

Il controllo di struttura produce materiale per la revisione. Serve la verifica indipendente della firma che vincola la cattura all'autorizzazione di chiusura prima di usare il selettore per l'iscrizione di produzione. La qualifica console usa una configurazione distinta dallo slot Gaia 221. Sul registro canonico non risultano acquisizioni per i due piani e l'ancora di produzione non è installata. PixInsight è rimasto chiuso.

Archivio H `BKL046-MARS-DECam-Gaia-ponte-profilo-v1.zip`, SHA-256 `821819c9a4e186beb50d7bdc0a88115b30fd2c65da389e845c064cdc8045271c`.

#### Verifica firmata delle catture console

Il lettore storico riusa il verificatore dell'autorità del launcher e collega il soggetto revisionato, le firme ARB e RQ, l'iscrizione della distribuzione, il permesso operatore, il record di consumo e la firma della richiesta di chiusura. La richiesta lega l'impronta della prova che contiene classe Win32, cattura e identità della finestra. La rilettura confronta la prova di uscita e il permesso di rilascio con il registro canonico. Le date R4 consentono di verificare la compatibilità delle finestre temporali. Il momento esatto della chiusura rimane privo di attestazione.

Due repliche con chiavi Ed25519 temporanee hanno verificato il caso valido e respinto dieci casi alterati. Il lettore integrato rifiuta l'ancora di produzione assente su DSG-Shared. Restano da verificare la lettura delle ACL con l'ancora installata e le catture reali dei due piani. Il selettore risultante è destinato alla revisione tecnica per lo slot Gaia 221. Il registro R4 non contiene acquisizioni per la qualifica console e PixInsight è rimasto chiuso.

Archivio H `BKL046-MARS-DECam-Gaia-firma-profilo-v1.zip`, SHA-256 `f3f7428d2bece72c8f63c87551e2b53b994e922d593924981342126344a17d9f`.

#### Estensione M20 a sei pose da 30 s

Quattro immagini calibrate aggiuntive del programma 2013A-0351 completano la sequenza DECam 177757–177762, banda r. Le quattro nuove coppie SCI/DQ InstCal v1 corrispondono per 61 CCD nei metadati. Il confronto principale tra 177757 e 177758 è stato fissato prima della misura per la prossimità temporale e il puntamento di catalogo separato di circa 0,24 arcsec. Le altre 14 coppie di visite sono esplorative. [Archivio NOIRLab](https://astroarchive.noirlab.edu/)

Nel confronto principale si ottiene una coppia blu–rossa sul CCD S26, con differenza di 0,2223 mag in G. La differenza rosso meno blu della FWHM passa da +0,0102 a −0,0150 arcsec. La stella rossa viene esclusa dalla misura delle ali in entrambe le pose per il criterio congiunto di crescita del flusso e rapporto segnale/rumore. Sulle 15 coppie di visite si conta un solo abbinamento per il nucleo e nessuno per le ali. La qualifica cromatica resta aperta per PSF_PIXEL/3.

| Artefatto verificato sullo storage H | SHA-256 |
| --- | --- |
| BKL046-DECam-M20-visite-brevi-v1.zip | 5fdc0c40ef0e5a503ce7a222e366c0a5b56359a5435d869122f9dc44d7c1ee25 |
| riscontro.json | 49636a7993b7f180031cb406bd151ab371d800e61d8df7c36694786157981dc5 |

Le repliche dei due campioni e del confronto coincidono byte per byte. L'archivio contiene 47 elementi riletti per impronta. Chiusure scientifiche a zero e PixInsight chiuso durante la misura.

#### Diagnostica dello scarto e controllo M20 da 50 s

Per la stella rossa nella coppia S26 da 30 s, il rapporto segnale/rumore a 4 arcsec è 148,56 e 146,04 nelle due pose, sopra la soglia 100. Il flusso corretto per il fondo diminuisce da 2,5 a 4 arcsec in entrambe. Il criterio di crescita esclude le due misure. Per le tre pose candidate da 75 s il catalogo restituisce maschere DQ ricampionate e la ricerca della maschera InstCal corrispondente resta senza esito. [Archivio NOIRLab](https://astroarchive.noirlab.edu/)

Cinque coppie SCI/DQ InstCal da 50 s sono state verificate dalle intestazioni FITS. Le tre pose 320384, 320505 e 320506 del programma 2014A-0327 contengono la stessa coppia blu–rossa sul CCD N2, abbinata entro 0,0703 mag in G. Il contrasto nelle ali rosso meno blu è nominalmente −0,0985, −0,2275 e −0,1451 punti percentuali nelle tre pose. Il segno è stabile rispetto alla stima del fondo solo nella terza posa. Nessuna differenza fra due pose conserva il segno con tutte le stime del fondo. Le altre due pose, del programma 2014A-0412, danno zero abbinamenti. I programmi e le durate restano separati. La qualifica cromatica di PSF_PIXEL/3 resta aperta.

| Artefatto verificato sullo storage H | SHA-256 |
| --- | --- |
| BKL046-DECam-M20-visite-50s-v1.zip | 7924be72ffca61738a15375a58931ffc9307ddaa67477a4ff7700d71f16a4542 |
| riscontro.json | a4a5a586a330530c61fd26e0a0cf415eb56079c7d1f1f236895a32966d113e13 |
| BKL-046-MARS-DECAM-CONOSCENZA-v4-addendum.json | 7b30c6536d08b43952d0fbd90395ca9ad5322f112f784f98be2e940140b207c1 |

Le repliche di fotometria, diagnostica e confronto coincidono byte per byte. L'archivio contiene 96 elementi riletti per impronta. PixInsight è rimasto chiuso e le chiusure scientifiche restano a zero.

#### Ali della PSF tra 4 e 6 arcsec

Il controllo estende le stesse coppie blu–rosse di Orion e M20 già misurate entro 4 arcsec. Riutilizza il centro del modello del nucleo e usa un anello di fondo di 7,5–9 arcsec. L'ampiezza confrontata è la frazione di flusso tra 4 e 6 arcsec normalizzata al flusso entro 6 arcsec.

Orion presenta tre contrasti validi su quattro osservazioni delle due coppie. La stella blu S11 nella posa 1149013 viene esclusa per 31 pixel non validi nella nuova apertura. M20 presenta tre misure della stessa coppia sul CCD N2, con contrasti nominali rosso meno blu di +0,2524, +0,2930 e +0,3072 punti percentuali. In tutti e sei i contrasti validi l'intervallo ottenuto variando il fondo per quadrante comprende zero. Il cambio di segno nominale rispetto alle aperture interne di M20 non identifica un effetto radiale, dato il diverso anello di fondo. PSF_PIXEL/3 resta aperto.

| Artefatto verificato sullo storage H | SHA-256 |
| --- | --- |
| BKL046-DECam-PSF-6arcsec-v1.zip | 0b3a79a792d75248ee96ec5f79b99e1adae67ee2559ea73ece22a83778d021b0 |
| riscontro.json | 0bd1748ef65a0da6aacaa7d8709690365e8dd0ecaa876eb5830045bcb81fe24d |
| BKL-046-MARS-DECAM-CONOSCENZA-v5-addendum.json | 6fbfddcc24c02b8fa61acbae139ab1fb951397516f134911d87272d088107f8a |

La replica coincide byte per byte e il controllo sintetico verifica il profilo gaussiano di riferimento e il rifiuto dei pixel DQ. PixInsight è rimasto chiuso e le chiusure scientifiche restano a zero.

#### Verifica del fondo affine tra 4 e 6 arcsec

Il fondo affine è stimato nell'anello 7,5–9 arcsec e confrontato con una mediana costante sui pixel di ogni quadrante lasciato fuori dal fit. Il controllo sintetico recupera le ali di una gaussiana su un fondo inclinato con maschera asimmetrica e contaminanti nell'anello. Per le misure reali il fondo affine riduce l'errore assoluto mediano in 3 misure stellari su 7 in Orion e in 0 su 6 in M20. Il rapporto mediano fra gli errori affine e costante è rispettivamente 1,0016 e 1,0933.

Sotto il modello affine due contrasti Orion conservano il segno al variare dei quadranti, uno negativo e uno positivo. In entrambi i casi l'errore predittivo non migliora per tutte e due le stelle. In M20 i tre intervalli comprendono zero. Gli intervalli descrivono la sensibilità al fondo e la misura riusa la stessa coppia M20. Il fondo affine rimane un controllo di sensibilità per PSF_PIXEL/3 e DIFFUSE_BACKGROUND/3. Le chiusure scientifiche restano a zero.

| Artefatto verificato sullo storage H | SHA-256 |
| --- | --- |
| BKL046-DECam-PSF-fondo-affine-v1.zip | 985a04a387fc05f6b4c4bd32d23a1c56450fcf1a3d1d29e6adf9edac6e68b5f4 |
| riscontro.json | 090ba645352a7a1b7e2f1868666dd7735719e845d7be3c45601360fa25f07da3 |
| BKL-046-MARS-DECAM-CONOSCENZA-v6-addendum.json | bab05e5acd9f9bd320ec8e97699e2503fe8ab3f4925708d4fdb5404638496919 |

La replica coincide byte per byte. PixInsight è rimasto chiuso.
