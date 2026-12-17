# BKL-046 — GaiaXPy 2.2.0 tramite API pubblica ed export FITS

La prova usa `gaiaxpy.calibrate` su un VOTable DR3 locale, fissato da SHA-256, del caso storico v1.146. Il test è eseguito nella VM con un ambiente separato. Tutte le chiamate socket censite dal controllo Python sono bloccate durante l’esecuzione. Il pacchetto legge gli ingressi locali e genera il FITS con le correlazioni abilitate. [Documentazione GaiaXPy sulla calibrazione](https://gaia-dpci.github.io/GaiaXPy-website/tutorials/Calibrator%20tutorial.html)

| Controllo | Esito |
| --- | --- |
| Campioni e correlazioni | 343 campioni e 58.653 elementi del triangolo inferiore |
| Rilettura FITS | Griglia, flusso e correlazioni coincidono con l’API. Gli errori sono salvati in float32, con arrotondamento relativo massimo di 5,43 × 10⁻⁸. |
| Effetto del flag di correlazione | Flussi ed errori coincidono esattamente quando il flag è disabilitato. |
| Covarianza ricostruita | Distanza relativa di Frobenius 2,97 × 10⁻¹⁶ rispetto alla propagazione condizionale archiviata. |
| Spettro dei modi | Autovalore minimo della correlazione −4,58 × 10⁻¹⁵, compatibile con l’arrotondamento. 90 modi superano la soglia relativa di 10⁻¹⁰. |

La distanza relativa L2 del flusso rispetto ai campioni ESA archiviati è 1,46 × 10⁻⁶. Questo accordo riguarda una sorgente e dati dello stesso catalogo. L’identità delle basi, la validazione fisica su un riferimento indipendente e le misure native PixInsight restano aperte.

Nel primo ambiente, HdfsCLI 2.7.0 impediva l’importazione su Python 3.12 perché usava il modulo `imp`. La prova riuscita usa HdfsCLI 2.7.3, costruito dall’archivio sorgente PyPI verificato, in una nuova directory. La configurazione conserva 46 wheel con SHA-256, comprese le due wheel costruite da sorgente per HdfsCLI e docopt. [HdfsCLI su PyPI](https://pypi.org/project/hdfs/2.7.3/)

Per ripetere la verifica, installare le wheel dal lock offline nello stesso tipo di runtime e passare a `verifica.py` i percorsi dell’ambiente, del lock e dei due ingressi identificati nel protocollo. Le matrici, il VOTable, le wheel e le due uscite FITS sono custoditi sullo storage fisico. Due esecuzioni hanno prodotto lo stesso JSON di riscontro.
