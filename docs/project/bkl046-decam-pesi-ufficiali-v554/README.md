# DECam S12 — mappe di peso ufficiali

BKL-046, asse NOISE_FLUX/1. Per ciascuna delle sei visite di v553, l’archivio NOIRLab ha restituito un unico prodotto InstCal wtmap della stessa versione del DQ, con esposizione, data e identità FITS corrispondenti. Sono state acquisite soltanto l’intestazione primaria e l’estensione S12. Il manuale NOAO identifica questo prodotto come varianza inversa per pixel. [NOAO Data Handbook, tabella 4-3](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf#page=93)

Gli estratti pesano circa 4,3 MB ciascuno. L’MD5 del catalogo identifica il prodotto completo. Gli SHA-256 nel registro sono calcolati sui singoli estratti scaricati. Gli header logici S12 degli estratti non espongono DETSEC, CHECKSUM o DATASUM. Il codice registra esplicitamente l’assenza di verifica FITS interna e usa gli SHA-256 per il riesame locale.

Per verificare le coordinate si confrontano i pixel DQ diversi da zero con quelli privi di peso positivo finito. Per ogni visita si esaminano 25 traslazioni intere da −2 a +2 pixel su ciascun asse usando lo stesso supporto. Lo spostamento nullo è il migliore univoco in 6/6 visite secondo l’indice di Jaccard. I due criteri di validità vanno comunque applicati insieme. In ogni immagine ci sono da 1 a 36 pixel con DQ 0 e peso non valido e da 23.769 a 139.659 pixel con DQ diverso da zero e peso positivo.

Lo script di acquisizione usa il dossier v519 come ingresso. La modalità `capture acquisizione.json` recupera gli estratti. La modalità `replay replica.json` rilegge gli stessi byte offline e genera un registro identico. Il controllo spaziale si ripete con `allineamento.py` passando lo SHA-256 del registro come argomento.

- Registro di acquisizione SHA-256 `595b18540f6ce5eab0e9325fc9b2f2f0cc6e8fda2047f86a9f7d7fff6c99839b`
- Rapporto di allineamento SHA-256 `b63d0c0753daa316c9003594fff3364d1d93f9132f7fd5ba00f510776a83f48e`

Gli estratti FITS e le risposte integrali del catalogo sono custoditi sullo storage fisico. Il confronto fra la varianza prevista e la dispersione delle aperture scientifiche resta da eseguire.
