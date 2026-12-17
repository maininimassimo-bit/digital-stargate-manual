# BKL-046 · Configurazione candidata Gaia e XSPD per DECam

Le impostazioni stabili fissano i quattro cataloghi Gaia DR3/SP, la curva DECam r e la QE unitaria. I due FITS pilota sono stati riletti dagli archivi con verifica SHA-256. I quattro file Gaia sono stati ritrovati nelle posizioni attese e verificati per dimensione. Le loro impronte attese sono quelle del descrittore. La prova in produzione deve riaprire i file con la custodia già prevista.

La candidata lega le esportazioni XSPD del tentativo a entrambe le fasi. Richiede la verifica Gaia, la verifica della curva e la conferma del padre prima di emettere i riferimenti di calibrazione. La lista delle regole console è vuota, quindi una causa M20 non osservata resta indeterminata.

Due repliche con API simulate hanno verificato sette casi e rifiutato impostazioni alterate, roster Gaia differente, curva diversa, perdita di autorità e conferma mancante. Restano da comporre le funzioni native e la conferma sulla pipe del padre. Nessuna modifica al profilo PixInsight, ammissione canonica o esecuzione nativa.
