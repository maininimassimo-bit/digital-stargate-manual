# BKL-046 · Compatibilità spettrale su due sorgenti Gaia DR3

Il confronto rilegge l'originale storico 0460 e i 343 campioni XP di riferimento per ciascuna sorgente, da 336 a 1020 nm. Il modello energetico usa direttamente il flusso del catalogo. Il modello fotonico divide quel flusso per l'energia del fotone hc/λ. Per confrontare le forme, la scala di un solo parametro viene stimata tra 400 e 900 nm e riapplicata all'intera griglia.

| Sorgente Gaia DR3 | RMS relativo, forma energetica | RMS relativo, forma fotonica | Scala empirica del modello fotonico |
| --- | ---: | ---: | ---: |
| 4020213706885583488 | 24,72% | 0,140% | 1.000.078 |
| 4020214256641398016 | 22,98% | 0,360% | 999.790 |

Usando un fattore comune di 1.000.000 senza rifit, le RMS sono 0,139% e 0,359%. Il fattore è un riscontro empirico sui due oggetti e richiede ancora verifica della convenzione di unità della build. L'errore relativo ai bordi arriva allo 0,98% con il fattore comune. I rapporti con gli errori puntuali del catalogo sono descrittivi. Non usano né stimano la covarianza spettrale.

Il riferimento è la stessa famiglia di spettri Gaia DR3, recuperata per ID tramite VizieR e riletta per impronta. Il risultato qualifica la compatibilità della trasformazione su due sorgenti, con una sola configurazione storica a 8 bit. Restano aperti la verifica indipendente della fotometria, la dipendenza dalla quantizzazione e dai campioni negativi e i test su immagini. Nessuna nuova invocazione PixInsight. Gli array di flusso restano su storage.

Riproduzione con Python 3.12. Eseguire confronta-xp.py ZIP_ORIGINALI DIRECTORY_DEI_TSV. I TSV sono congelati nell'archivio fisico. scarica-xp.py ripete la query ai servizi del catalogo. I metadati della risposta possono cambiare a una nuova acquisizione e richiedono un nuovo riscontro.

Dati ESA Gaia, elaborati dal Data Processing and Analysis Consortium. Accesso tramite VizieR, CDS, Strasburgo. [Formato Gaia XP campionato](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_spectroscopic_tables/ssec_dm_xp_sampled_mean_spectrum.html) · [Tabella VizieR I/355/xpsample](https://vizier.cfa.harvard.edu/cgi-bin/VizieR-3?-source=I%2F355%2Fxpsample)
