# Ripristino del runtime scientifico per il replay DECam v519

Sei wheel sono state scaricate da PyPI e confrontate con le dimensioni e gli SHA-256 del lock preesistente. Le librerie sono state estratte in una directory nuova. Il replay ha usato i 12 FITS già recuperati direttamente da NOIRLab nel collaudo v543 e il verificatore scaricato da GitHub. Si sostituisce in memoria soltanto il percorso delle dipendenze nel verificatore fissato per impronta.

Entrambe le esecuzioni hanno riprodotto esattamente il JSON remoto. Astropy, NumPy, FITS, WCS, ERFA e packaging risultano caricati dalla nuova directory. L'interprete Python 3.12.14 proviene dalla VM ed è identificato per SHA-256. I byte dei pacchetti e dei FITS sono recuperabili dalle relative fonti pubbliche. Nessuna libreria è stata installata a livello di sistema. Restano aperti il recupero del corpus completo dalla sola destinazione GitHub e le prove native PixInsight.

[PyPI](https://pypi.org/) · [Archivio NOIRLab](https://astroarchive.noirlab.edu/)
