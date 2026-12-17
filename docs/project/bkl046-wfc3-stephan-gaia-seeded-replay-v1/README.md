# BKL-046 · Controllo su posizioni Gaia nel Quintetto di Stephan

Le query del servizio MAST dei ritagli PSF hanno restituito `ERROR` per sei richieste, inclusa la riproduzione dell'esempio ufficiale e un identificatore documentato. Il controllo CAOM ha risposto regolarmente sulla stessa esposizione del Quintetto di Stephan. Le risposte del servizio PSF non permettono di stimare la copertura del catalogo. [Documentazione del servizio PSF](https://spacetelescope.github.io/hst_notebooks/notebooks/WFC3/mast_api_psf/download_psf_cutouts.html)

Il controllo fotometrico usa posizioni Gaia DR3 propagate all'epoca Hubble. Richiede RUWE al massimo 1,4, almeno una componente del moto proprio con significatività 5 e nessun altro oggetto Gaia entro 1,2 secondi d'arco. La ricerca parte da queste posizioni esterne, con i FITS, le soglie di supporto nelle pose ripetute e le condizioni fotometriche dei protocolli già fissati. L'isolamento Gaia è al livello del catalogo e non garantisce l'assenza di vicini più deboli o risolti in HST.

Su tre puntamenti dello stesso programma GO-11502 si contano 65 occorrenze con segnale in almeno una banda, 59 con segnale nelle tre pose di riferimento e 55 con segnale anche nelle sei pose ripetute. Nessuna delle 55 supera il protocollo originale in tutte e tre le bande. I due veti più frequenti sono il vicino nel raggio di isolamento e il flag DQ nei pixel centrali.

Se si prosegue oltre il solo veto di isolamento, otto identificatori Gaia distinti conservano un centro entro due pixel e crescita positiva fra le aperture in ogni filtro, con tutti gli altri controlli fotometrici attivi. La replica conferma che il segnale centrale è ripetibile. Questa procedura diagnostica non attesta che i vicini siano irrilevanti o che le aperture siano incontaminate.

| Chip delle sorgenti | Colore | N | Mediana assoluta 007 | 2026 | Senza correzione |
|---|---|---:|---:|---:|---:|
| UVIS1 | F438W−F814W | 3 | 35,86 | 16,07 | 3,50 |
| UVIS1 | F606W−F814W | 3 | 30,11 | 13,54 | 7,00 |
| UVIS2 | F438W−F814W | 5 | 88,86 | 69,08 | 56,50 |
| UVIS2 | F606W−F814W | 5 | 16,84 | 5,15 | 11,68 |

Le mediane sono espresse in millimagnitudini. Si usa la tabella UVIS2 per le pose a campo intero. La tabella 2026 migliora le quattro mediane rispetto alla precedente, ma supera la correzione zero solo per F606W−F814W su UVIS2. Gli otto casi appartengono a una stessa regione celeste e sono selezionati mediante una variante esplorativa. Le due esecuzioni hanno prodotto lo stesso rapporto. Zero chiusure scientifiche e zero esecuzioni native.

Fonti [Raccolta Hubble del Quintetto di Stephan](https://science.nasa.gov/asset/hubble/galactic-wreckage-in-stephans-quintet/) · [Catalogo Gaia DR3 tramite MAST](https://mast.stsci.edu/api/v0/_services.html#mast-catalogs-gaiadr3-cone) · [Confronto delle tabelle 2026](../bkl046-wfc3-isr2026-02-ee-replay-v1/README.md).

