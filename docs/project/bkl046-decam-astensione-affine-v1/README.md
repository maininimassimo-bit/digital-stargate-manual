# BKL‑046 · Regola di astensione per il fondo affine

Il controllo successivo usa un fondo affine con tre fasce di uguale area nell'anello esterno. Per ogni coppia servono un intervallo completo delle misure di fondo e almeno 400.000 unità di flusso entro 6 arcsec per ciascuna stella. L'intervallo del contrasto viene allargato di 0,65 punti percentuali per lato. Si conserva un segno soltanto se l'intervallo allargato esclude zero in tutte le visite e il segno coincide. La soglia è il massimo errore assoluto osservato nelle iniezioni al livello alto, arrotondato per eccesso. Le due assegnazioni di ogni coppia sono raggruppate per visita e CCD. Il margine è empirico e la validazione fuori campione resta aperta.

La rilettura retrospettiva produce 33 tentativi in NGC 1365: 21 sotto la soglia di flusso, 7 incompleti e 5 con intervallo allargato che include zero. In M83 tutti i 12 tentativi sono incompleti. Nessuna coppia supera la regola in tutte le visite. Questi due campi hanno già contribuito alla scelta del modello e alla calibrazione.

La successiva ricerca nei metadati NSF NOIRLab ha identificato NGC 6744 come unico campo delle cinque finestre esaminate con tre date nello stesso programma, durata e versione InstCal. Sono fissate le pose da 52 s del programma 2016B‑0904 del 2, 4 e 7 agosto 2016 UT. In ciascuna posa i metadati SCI/DQ concordano per 60 CCD e includono N4, N12, S4 e S12. Questo fascicolo si ferma ai metadati del nuovo campo. [Archivio NSF NOIRLab](https://astroarchive.noirlab.edu/)

Le repliche della rilettura e dei metadati sono byte-identiche. La prova indipendente con pixel e stelle reali resta aperta. PixInsight è rimasto chiuso.

| Riscontro | SHA-256 |
| --- | --- |
| Protocollo congelato | 565189a044e65644bfce37e11b0114858634184c2a12c68301842a4c482693c7 |
| Rilettura retrospettiva e replica | 696acfe2726f497e0f753199970b93a4f2d7a82ebfc0fbb85afe3791ee4fd352 |
| Piano HDU del campo prospettico | e1be38f7204851f23519919e50231fbe8ab85ebfcd55c8a050f5d17155f51500 |
| Archivio su H | c204d30e4f803f02e4ad992c1c492969678b1a707bc0de59cf31179b1f5cf7d8 |

## Verifica prospettica su NGC 6744

Sono stati acquisiti e riletti sei FITS SCI/DQ parziali, per 64.503.360 byte, sulle tre pose da 52 s già fissate. Il catalogo Gaia DR3 (ESA/Gaia/DPAC, via Heidelberg) contiene 7.116 sorgenti nel perimetro dei CCD e comprende 1.484 candidate blu e 76 candidate rosse prima dei criteri geometrici e di isolamento. Sono state congelate sette coppie disgiunte su N4, N12 e S12 prima di leggere i valori dei pixel.

Applicando la regola fissata, tutti i 21 tentativi coppia–posa portano ad astensione. In 17 tentativi almeno una stella è sotto la soglia di flusso. Quattro tentativi sono incompleti. Nessuna delle sette coppie produce un segno qualificato per tutte e tre le pose. Il risultato misura la copertura della regola in questo campo e lascia aperto il contrasto cromatico.

Nel CCD S12 del 7 agosto un blocco SCI compresso è illeggibile. La lettura localizzata ha recuperato uno dei due ritagli necessari per la coppia S12. L'altro resta illeggibile e la richiesta per la sola estensione ha restituito HTTP 500. Il tentativo interessato rimane nel denominatore come incompleto. I file FITS originali sono conservati con le impronte del manifest. Le repliche fotometriche sono identiche byte per byte. PixInsight è rimasto chiuso.

| Riscontro | SHA-256 |
| --- | --- |
| Manifest di acquisizione FITS | c20eae80b0874a422401bd5723842e0884848b5db5913041045dbcd1addd6e8a |
| Catalogo Gaia e impronte | 3a51d2dd42a5f9e4a6c7c37a24a03850a5ce2e5d2d6f63befe06ce952f39ca48 |
| Coppie fissate | 07ef6bb553d8f026ad2ca7a17e0d415df6b058080c989b953c2d546c8929920a |
| Rapporto e replica | 10d3fc04f84f505d52d75e2a7429facff2f852bcbc0aff75a42351be736c801c |
| Archivio della prova su H | a0a7c523ce393a5148e4351046b446f51c9d5b4d4082498f3759e402b5bc840c |

## Verifica del FITS integrale S12

L'archivio ha restituito un oggetto integrale di 317.376.000 byte. L'MD5 calcolato (`58b55f8fa086645f4e24245fa34293d9`) è difforme dall'MD5 catalogato (`679fe9b7bc9431f394cbdeb33fb03ff6`). I primi 201.211.276 byte coincidono con quelli di un trasferimento precedente interrotto. L'oggetto integrale è stato conservato separatamente su H: con SHA-256 `05061a18d7e70cd857d40eed6648409d0a853eb8a6907daee7f9ee9c3e8508f0`. La verifica d'identità impedisce di usarlo per sostituire il FITS fissato. Il tentativo S12 del 7 agosto resta incompleto nel rapporto prospettico.

Nei 17 tentativi con intervallo completo, il flusso della stella più debole variava da 125.582 a 323.168 unità, con mediana 232.337. Tutti restano sotto la soglia fissata di 400.000. Questi valori descrivono il limite di copertura osservato e mantengono le astensioni.

| Riscontro | SHA-256 |
| --- | --- |
| Ricevuta d'identità S12 | d3b7b92e035a79fc577f888b821683875e74870781ba53f5a35b30284d90258b |
| Diagnosi del flusso | 037cbe460625da197ae0b456162c6f249e25e3e44a7d6f337377fcb057a8dd86 |
| Archivio delle verifiche su H | 56096d7a191e35128aee61d1d62c340fb2f1fd2a4206455416bba78320329fea |
