# BKL-046 · Riscontro degli originali storici da GitHub e archivio locale

La verifica parte da un archivio Git bare nuovo, acquisisce l’albero del commit indicato e scarica 672 blob originali in una sola richiesta Git per gli oggetti. Per ciascuno controlla il percorso nell’albero, la dimensione, SHA-256 e l’identità del blob. Il riscontro remoto copre 93.603.358 byte.

Il verificatore legge altri 36 originali dallo ZIP residuo e applica gli stessi controlli sui contenuti. I due insiemi, disgiunti, verificano tutti i 708 originali del perimetro storico. Lo ZIP locale resta custodito su H e O e la sua impronta è pubblicata. La consegna integrale da GitHub da solo resta aperta per i 36 originali soggetti a decisione di distribuzione. Il riscontro non modifica gli stati scientifici.

Per riprodurre, preparare un archivio Git bare nuovo, acquisire il commit indicato con filtro blob:none e passare a git fetch --stdin, con righe LF, le impronte gitBlob dei record che hanno exactPaths. Usare verifica.py con l’archivio Git, l’inventario storico, lo ZIP residuo e un percorso di output assente.
