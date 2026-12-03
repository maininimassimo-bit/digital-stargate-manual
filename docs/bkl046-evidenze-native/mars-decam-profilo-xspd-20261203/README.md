# BKL-046 · Configurazione XSPD nella copia di lavoro

La candidata esporta il catalogo corrente, attende la verifica del riferimento da parte del padre, esegue il merge del solo frammento DECam e riesporta. Usa esclusivamente Task_ExportXML e Task_MergeXML di FilterManager nel profilo isolato con slot 221. Prima del merge il verificatore confronta semanticamente il catalogo esportato con il catalogo di fabbrica verificato e rigenera il frammento dalla curva di riferimento.

Il percorso si arresta in caso di slot diverso, perdita di autorizzazione, collisione, catalogo iniziale difforme, merge rifiutato o perdita di un filtro durante la rilettura. Il caso valido ha mantenuto tutte le voci di fabbrica, ha aggiunto la curva relativa DECam r e ha conservato Ideal QE curve. Due repliche hanno dato lo stesso esito.

Il catalogo installato e la curva di riferimento sono stati letti realmente. L’API FilterManager e le esportazioni erano simulate. Restano da collegare il consenso del padre e la configurazione Gaia nell’ingresso di profilo e da eseguire il collaudo dopo ammissione R4. Nessuna modifica al catalogo installato o a PixInsight.
