# BKL-046 · Covarianza formale Gaia nel piano dei pixel di 47 Tucanae

Ho riletto le 9.845 sorgenti del catalogo già fissato e aggiunto errori e correlazioni Gaia DR3. Gli identificativi e i campi precedenti coincidono. Il calcolo propaga la matrice a cinque parametri fino all'epoca HST e nel sistema dei pixel tramite Jacobiani a differenze centrate. Le proiezioni verificano la convenzione storica sulla parallasse negativa. Nel calcolo della covarianza la parallasse resta con il suo segno. [Documentazione Gaia sulla propagazione della covarianza](https://gea.esac.esa.int/archive/documentation/GDR3/Data_processing/chap_cu3ast/sec_cu3ast_intro/ssec_cu3ast_intro_tansforms.html)

| Posa | Chip | Occorrenze | RMS Gaia mediano / P90 | Scarto osservato mediano / P90 |
|---|---|---:|---:|---:|
| 35 s | UVIS1 | 347 | 0,064 / 0,222 px | 0,157 / 0,374 px |
| 35 s | UVIS2 | 277 | 0,074 / 0,237 px | 0,149 / 0,381 px |
| 350 s | UVIS1 | 230 | 0,100 / 0,254 px | 0,190 / 0,459 px |
| 350 s | UVIS2 | 194 | 0,111 / 0,280 px | 0,184 / 0,469 px |

Su 1.048 occorrenze di 624 stelle, 510 superano la distanza normalizzata 3 calcolata con il solo termine Gaia. Il conteggio è descrittivo. Non è un test di significatività poiché manca la covarianza di misura e di registrazione; resta anche da stabilire l'eventuale sovrapposizione con i riferimenti della pipeline d'archivio.

Nelle 424 coppie dello stesso puntamento la stessa covarianza Gaia è condivisa fra le pose. Propagando la differenza dei Jacobiani angolari nello stesso piano dei pixel, il P90 del termine formale differenziale rimane sotto 0,000002 px su entrambi i chip. Gli spostamenti osservati hanno P90 pari a 0,073 e 0,061 px. Il confronto isola il termine formale di catalogo e lascia aperti sistematici Gaia, geometria HST, effetto dell'orbita e misura dei centri. Zero prove native e zero chiusure scientifiche.
