# BKL-046 · Identificazione Gaia DR3 delle due righe native storiche

Entrambe le righe dell'originale 0460 sono state associate a una sola sorgente Gaia DR3 in un raggio di 2 secondi d'arco. Le separazioni sono inferiori a 0,000001 secondi d'arco. I valori G, BP e RP sono coerenti entro 0,0005 mag. Per entrambe le sorgenti l'archivio ESA indica la disponibilità dello spettro XP continuo e campionato. L'esito riguarda l'identità delle due righe. Le array spettrali originali restano nell'archivio fisico e il confronto dei flussi resta aperto.

Le query ADQL e le impronte delle risposte sono nel JSON. Il programma riproduce le differenze dai due CSV ESA archiviati e dall'originale fissato per SHA-256. Per ripetere l'acquisizione usare una directory vuota, Python 3.12 e gli argomenti ZIP_ORIGINALI DIRECTORY acquire. Per ripetere il calcolo offline usare gli stessi argomenti con replay.

Riferimenti [Gaia DR3 gaia_source](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html) e [Gaia DR3 XP campionato](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_spectroscopic_tables/ssec_dm_xp_sampled_mean_spectrum.html). Dati ESA Gaia, elaborati dal Data Processing and Analysis Consortium (DPAC).
