# BKL-046 · Riferimento Gaia fuori campione in WFC3 GO-11502

La prova cerca un riferimento di fase subpixel nelle tre pose F606W già archiviate del Quintetto di Stephan. Le coordinate provengono dal catalogo Gaia fissato, con moto proprio lineare e parallasse geocentrica. La misura usa un momento positivo 3×3, con finestre, DQ, supporto del cielo e soglia di segnale fissati nel protocollo. La ripartizione per ID Gaia mantiene la stessa sorgente nel medesimo gruppo a ogni ricorrenza. Gli eventuali fit di traslazione e affine sono separati per posa e chip.

| Esposizione | UVIS1, ancore / verifica | UVIS2, ancore / verifica |
|---|---:|---:|
| iacr03xaq | 6 / 3 | 3 / 5 |
| iacr04ayq | 5 / 3 | 1 / 3 |
| iacr51nyq | 3 / 1 | 2 / 4 |

Su 108 occorrenze Gaia proiettate a rivelatore, 39 hanno un centro misurabile. I veti sono 35 per DQ o ERR del nucleo, 27 per qualità Gaia, 5 per picco alto e 2 per bordo. Nessuna delle sei celle soddisfa il minimo di otto ancore e quattro riferimenti di verifica. Le soglie restano quelle congelate e il rapporto conserva anche tutti i rifiuti.

Il risultato documenta un difetto di copertura di queste pose per il disegno adottato. La stima del residuo subpixel e il confronto tra modelli di registrazione richiedono un campo con più ancore valide. Le pose WFC3 GO-11452 di 47 Tucanae sono già archiviate; il loro confronto tra bande usa un riferimento interno, da integrare con un catalogo esterno. La proiezione GO-11502 omette l'orbita HST e la covarianza Gaia e non certifica la fase assoluta. La seconda esecuzione produce gli stessi byte. Zero esecuzioni native e zero chiusure scientifiche.
