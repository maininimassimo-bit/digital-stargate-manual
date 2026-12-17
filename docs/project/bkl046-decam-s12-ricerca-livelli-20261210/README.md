# BKL-046 · rampa DECam S12 a livelli osservati

La ricerca NOIRLab ha trovato 1.054 dome flat r pubblici in 66 notti
delle cinque finestre esaminate. Tre notti hanno più durate. La
selezione fissa 20 pose con la stessa sigla 2013A-9999, in due
notti del 2014, prima di leggere i pixel. [Archivio NOIRLab](https://astroarchive.noirlab.edu/) · [Interrogazione dei metadati](https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html)

Le 16 pose a 1, 4, 8 e 12 s superano il controllo su entrambi gli
amplificatori. La copertura centrale comune è del 100% in ciascuna
notte. Il livello misurato passa da 1.092 a 14.243 ADU sui due
amplificatori e nelle due notti. Il numero di condizionamento misura
3,37–3,40 per notte e amplificatore, contro 97,07–97,27 usando insieme
le sei pose quasi isoilluminate del controllo v451. Entrambe le
coppie a 24 s falliscono il controllo di copertura
sull'amplificatore A e restano nel rapporto.

Lo scarto relativo fra le due letture valide a pari durata arriva
allo 0,943%. Le pose a livelli differenti sono sequenziali e resta
da separare l'effetto del livello da una deriva temporale del campo
di cupola. Il controllo stabilisce che il disegno ha livelli
ben separati. La stabilità dei coefficienti fisici e il confronto
indipendente dei modelli restano da verificare.

Tutti i 20 estratti S12 hanno DATASUM valido e CHECKSUM combinato
difforme. Le copie su H: e sul K: fisico sono identiche per SHA-256,
come i due rapporti di misura. La corrispondenza delle copie e il
DATASUM sostengono l'integrità dei dati misurati. Il CHECKSUM
combinato dell'estratto non è verificato.

Per riprodurre usare `cerca.py` per catalogare le cinque finestre,
`acquisisci.py` per fissare la selezione sul catalogo archiviato e
l'opzione `--acquire` per estrarre gli HDU. Eseguire `misura.py`
con la cartella di acquisizione, `selezione.json` e una nuova
uscita JSON. Il programma usa il runtime congelato dal controllo
v521. Il registro e la conoscenza v452 conservano aperto
DIFFUSE_BACKGROUND/2 e tutti gli altri assi.
