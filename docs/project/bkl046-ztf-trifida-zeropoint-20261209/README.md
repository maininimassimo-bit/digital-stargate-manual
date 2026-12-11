# BKL-046 · Trifida, zero point ZTF e colore Pan-STARRS1

Il calcolo riutilizza le misure Gaia sulle quattro esposizioni ZTF del centro catalografico. Confronta la differenza di magnitudine d'apertura tra le notti dopo aver applicato i due MAGZP FITS e, dove disponibile, il termine di colore (g−r) di Pan-STARRS1 DR2. I coefficienti provengono dai FITS. Non viene stimato uno zero point dalle stelle di addestramento. Il colore proviene da un abbinamento univoco dopo propagazione del moto proprio Gaia all'epoca PS1. Il catalogo conta 38.806 righe e produce 13 corrispondenze valide, di cui sei nel gruppo comune alle quattro notti che supera la soglia per il confronto. [Catalogo PS1 DR2](https://catalogs.mast.stsci.edu/docs/panstarrs.html) · [Calibrazione ZTF](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=74)

| Coppia | P90 a 3 px senza filtro → empirico | P90 a 7 px senza filtro → empirico |
| --- | ---: | ---: |
| Maggio–giugno, zero point e colore | 0,1073 → 0,0599 mag | 0,0268 → 0,0305 mag |
| Giugno–luglio, zero point e colore | 0,1089 → 0,0467 mag | 0,0487 → 0,0522 mag |

Sulle stesse sei stelle, usando solo gli zero point, a 7 pixel la seconda coppia mostra un lieve miglioramento, da 0,0598 a 0,0592 mag. Il peggioramento dopo l'aggiunta del termine di colore dipende dalla calibrazione applicata alla stessa selezione. Tutte le sei omissioni di una singola stella per coppia conservano, con il colore, il miglioramento a 3 pixel e il peggioramento a 7.

Queste sono differenze strumentali corrette per zero point e colore su due coppie, con rivelatore diverso tra le coppie. La correzione d'apertura assoluta e il confronto con PixInsight restano aperti. Il rapporto è stato riprodotto due volte. Il catalogo grezzo è stato archiviato e verificato su H: e K:.
