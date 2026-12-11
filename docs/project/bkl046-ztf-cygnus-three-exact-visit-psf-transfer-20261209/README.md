# Cigno | Trasferimento della correzione PSF su tre visite esatte

Il confronto usa le PSF centrali IRSA del 1 luglio, 30 luglio e 14 agosto 2018. Tutti i 189 fit delle 21 coppie per tre visite e tre larghezze sono riusciti. Il campione comune di calibrazione contiene 59 stelle isolate, ripartite in quattro divisioni spaziali con insiemi di stima e verifica disgiunti in ciascuna divisione. Lo zero nominale rimane stimato nella visita di destinazione. La sola correzione dovuta alla larghezza è stimata dalle altre due visite.

| Visita | Larghezza | Zero comune | Correzione locale | Correzione trasferita |
| --- | ---: | ---: | ---: | ---: |
| 1 luglio | 0,90 | 0,1104 | 0,0365 | 0,0522 |
| 30 luglio | 0,90 | 0,1415 | 0,0844 | 0,0677 |
| 14 agosto | 0,90 | 0,1147 | 0,0490 | 0,0492 |
| 1 luglio | 1,10 | 0,0815 | 0,0741 | 0,0791 |
| 30 luglio | 1,10 | 0,0584 | 0,0937 | 0,1038 |
| 14 agosto | 1,10 | 0,0855 | 0,0824 | 0,0688 |

I valori sono mediane, in magnitudini, delle mediane degli scarti assoluti delle coppie nelle quattro divisioni. A larghezza 0,90, la correzione trasferita riduce lo scarto rispetto allo zero comune in tutte le visite. A larghezza 1,10, il 30 luglio conferma la divergenza tra coppie e stelle isolate. Nelle isolate tenute fuori dalla stima, lo scarto della stessa visita scende da 0,1551 a 0,0470 mag. I gruppi riusano gli stessi oggetti attraverso le visite e le divisioni, perciò il confronto è descrittivo.

La visita del 15 luglio resta esclusa dal confronto con FITS centrali. Questo risultato mantiene aperta la verifica congelata a quattro visite. Per riprodurre usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B` con `misura.py`, passando in ordine Cigno-Coppie-PS1-PSF, Filamenti-Campo-Indipendente, M20-Coppie-PS1-Osservate, Orion-Poisson-GLS/fonti, il runtime scientifico NumPy/Astropy e un nuovo output. [PSF centrali ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
