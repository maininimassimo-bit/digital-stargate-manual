# BKL-046 · Identità Gaia e affollamento dei controlli SMP31 sul CCD N6

Il controllo usa i 24 massimi stellari del censimento N6, pose DeMCELS 810113 (800 s) e 810107 (30 s). Una query Gaia DR3 con un cono di 6″ per posizione restituisce 130 sorgenti sia dall’archivio ESA sia dalla copia GAVO. Le risposte concordano per identificativi, coordinate e magnitudine G entro le tolleranze registrate dal verificatore. Le due risposte sono copie della stessa release Gaia.

Il verificatore propaga il moto proprio disponibile all’epoca della posa da 800 s, arrotondata al secondo, e richiede una sola sorgente Gaia entro 1″. Le 24 associazioni sono distinte e hanno distanze di 0,022–0,140″. Gaia segnala sette sorgenti come variabili. Lo screening esplorativo conserva nove sorgenti senza flag VARIABLE o duplicazione e con rapporto totale di flusso dei vicini catalogati in banda G entro 2,5″ non superiore all’1%. Per tutte e nove lo scarto fra pose rimane negativo. La mediana passa da −4,16% sull’intero campione a −4,53% sul sottoinsieme, con estremi −6,54% e −2,26%.

La replica produce lo stesso SHA-256, `4ec237f291e96caa1dade9d8d10224ab994ba21474c28799113efae984e68669`. I due file ADQL e le risposte CSV conservano gli ingressi. I flag Gaia senza classificazione lasciano aperta la variabilità, e l’affollamento stimato in G non misura la contaminazione in N662. Rimangono da misurare gli effetti della PSF, della risposta spettrale e della linearità del rivelatore. Il nucleo saturo resta fuori da questo confronto.

Fonte dei campi: [documentazione Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html). Le misure Gaia provengono dalla missione ESA Gaia e dal consorzio DPAC.
