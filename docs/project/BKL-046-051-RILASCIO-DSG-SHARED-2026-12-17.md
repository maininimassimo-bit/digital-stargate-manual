# BKL-046 e BKL-051 — verifica di rilascio del 17 dicembre 2026

Aggiornamento alle 20.16 UTC, al momento dell’ammissione R12 su DSG-Shared. Entrambe le milestone sono attive. La priorità operativa è BKL-051.

## BKL-051 · Calibrazione F06

| Passaggio | Risultato verificato | Limite |
| --- | --- | --- |
| R11 su dieci flat M51 QHY695A | Cinque coppie, mappe di media e varianza salvate e riaperte, copie conservate e verificate | Acquisizione grafica fermata da `QT_WINDOW_SIZE`. PixInsight chiuso normalmente con codice 0. Disposizione storica con originali conservati, senza rilascio ordinario |
| Confronto diagnostico R11 | 150 confronti. Residuo nullo per media ed estremi, massimo 1,0842 × 10⁻¹⁹ per la varianza | Non autentica da solo la sessione scientifica e non misura il guadagno della camera |
| Supervisione R12 | Desktop da 1280 × 720 pixel logici e 1920 × 1080 fisici. Acquisitore e firmatario accettano fino a 2048 × 1200 senza ridimensionamento. Superati 22 test in replica | Occorre verificare la cattura nativa, la chiusura e il rilascio firmato sulla stessa richiesta |
| Registro comune R4 con custodia R17 | Revisioni ARB e RQ, quattro ricevute, sette controlli di rollback e rilettura di 21 file su 21. Preflight riuscito e ammissione R12 | L’ammissione autorizza un tentativo. Il risultato scientifico richiede verifiche separate |

### Impronte SHA-256

| Evidenza | Impronta |
| --- | --- |
| Archivio R11 | `3b0ef7663e53586f1558eb70e883b61631ac77a83b619ccf0cc8c21e818d737d` |
| Soggetto F06 R12 | `978d6a9f266043c76f872c71f008953ace5ebeb42a4da8ca65c2e0cc62bb4ff8` |
| Soggetto comune R12 | `c83981f1e3e1c51eb087d66a4ad36df92fd9abe1df9c47de02891bc52201b09a` |
| CURRENT installato | `369aebd2e826e14b70ad00daec6b94314e421520572adc3a17ccf652c8c0743a` |

Attestazione pubblica F06: [PR #659](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659#issuecomment-7809636101), commit `759eac228548158203d4a96c76f3da5627a7755e`.

## BKL-046 · Risultati indipendenti

La replica SCM M20 ha verificato l’isolamento DPAPI in sessione 0 e l’assenza di una seconda firma al replay. La qualifica scientifica MARS e PSF rimane aperta.

Il controllo dell’intestazione FITS TESS conferma TDB, giorni e riferimento BJD 2457000. Su 993 cadenze, 959 sono utilizzabili. Le 22 cadenze tardive richiedono un confronto temporale separato. La selezione entro 30 giorni non dimostra simultaneità.

Per 30 Dor, 17 controlli su 42 cambiano segno variando il quantile di addestramento della PSF a ciascuna apertura. Le mediane delle escursioni sono 0,01104 mag a 0,4″ e 0,00817 mag a 0,6″. Prima di attribuire il segnale a variabilità intrinseca occorre quantificare contaminazione e incertezza con una PSF comune.

## Percorso critico

Per BKL-051 il prossimo traguardo è un rilascio ordinario verificato con chiusura del processo originale. Prima di ampliare il campione va riservato spazio sufficiente sul volume di uscita, che disponeva di circa 3,26 GiB al preflight. Seguono calibrazione strumentale, allineamento e sottrazione tra epoche, verifica astrometrica, associazione delle tracce, sensibilità, falsi positivi e negativi. Restano validi i vincoli S1–S5 e i criteri di accettazione strumentale.

Per BKL-046 proseguono in parallelo i controlli quantitativi delle sette famiglie e l’integrazione MARS. Mancano ancora le durate delle campagne rappresentative per stimare giorni lavorativi e data di rilascio. Il rapporto 21/21 misura la verifica dell’installazione. Non fornisce una percentuale complessiva di completamento.

I servizi fissi per ridurre le richieste di elevazione restano in fase sperimentale. Nessuna autorizzazione a pubblicare osservazioni astronomiche deriva da questa verifica.
