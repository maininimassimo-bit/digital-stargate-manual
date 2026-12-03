# BKL-046 · Segno dei campioni Gaia XP nel riscontro storico SPCC

Nel riscontro storico 0461, 33 delle 673 sorgenti contengono valori negativi. Ognuna delle 33 è stata abbinata a una sola sorgente Gaia DR3 con uno spettro completo di 343 campioni. Il confronto include tutti i casi negativi elencati nel riscontro.

Le 65 lunghezze d'onda con valore negativo coincidono fra PixInsight e il catalogo. Non ci sono negativi esclusivi di una delle due letture nelle 33 sorgenti selezionate. Per 58 dei 65 campioni il modulo del flusso di catalogo è inferiore al suo errore puntuale. Il rapporto mediano tra il minimo PixInsight e quello di catalogo, dopo conversione fotonica con il fattore empirico già fissato a 1.000.000, è 1,000003. Questo confronto misura la conservazione del segno e il minimo su ciascuna sorgente. Il riscontro storico non conserva tutti i valori di queste 33 righe.

Le altre 640 sorgenti restano fuori da questa verifica esterna. Il conteggio rispetto all'errore puntuale non rappresenta una significatività congiunta, dato che i campioni spettrali possono essere correlati. Il confronto riguarda lo stesso catalogo sottostante e lascia aperta la validazione della calibrazione su immagini. Nessuna nuova prova PixInsight.

Riproduzione con Python 3.12. Eseguire confronta-negativi.py ZIP_ORIGINALI DIRECTORY_DEI_TSV replay e confrontare il JSON e le impronte delle risposte con il riscontro congelato. L'opzione acquire interroga VizieR e salva gli input mancanti. I TSV sono custoditi sull'archivio fisico.

Dati ESA Gaia, elaborati dal Data Processing and Analysis Consortium. Accesso tramite VizieR, CDS, Strasburgo. [Formato Gaia XP campionato](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_spectroscopic_tables/ssec_dm_xp_sampled_mean_spectrum.html) · [Tabella VizieR I/355/xpsample](https://vizier.cfa.harvard.edu/cgi-bin/VizieR-3?-source=I%2F355%2Fxpsample)
