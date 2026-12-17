# BKL-046 · 30 Dor A826 · Profilo di memoria della combinazione MUSE

La combinazione originale ha letto quattro tabelle di pixel in formato FITS immagine. EsoRex 3.12.3 misura i file in byte e applica il fattore 0,000001 per il valore in MB. I 37424,86 MB del log corrispondono quindi a 34,855 GiB di file in ingresso. Il cubo ESO pubblicato contiene 319 × 321 × 3801 voxel. Le due estensioni float32 DATA e STAT occupano insieme 3.113.748.792 byte di payload. [Cubo ESO A826](https://dataportal.eso.org/dataPortal/file/ADP.2016-07-14T14-17-17.826) · [Sorgenti EsoRex](https://ftp.eso.org/pub/dfs/pipelines/libraries/esorex/)

Nel kit pubblico MUSE 1.6.2 il ciclo di muse_exp_combine carica tutte le esposizioni prima di combinarle. Il loader crea colonne in memoria dalle estensioni FITS immagine. Il filtro in lunghezza d'onda viene applicato dopo aver caricato l'intera singola tabella. Il merge inserisce i dati prima di liberare la tabella in ingresso. Ridurre soltanto il numero di thread o impostare un intervallo spettrale breve non trasforma quel percorso in un caricamento a finestre. [Distribuzioni ESO MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/)

La dimensione su disco non stima il picco di memoria residente. Durante il controllo DSG-Shared aveva 16 GiB visibili, 9,72 GiB fisici liberi e circa 13,54 GiB di commit disponibile. In queste condizioni la combinazione integrale con quel caricatore non è un primo test appropriato. Serve una prova isolata con risorse adeguate e misura del picco, oppure un caricatore limitato in memoria la cui equivalenza sia misurata contro la ricetta di riferimento. L'equivalenza deve coprire WCS, flussi, varianze e trattamento dei bordi del ricampionamento, oltre alle ricostruzioni senza ciascuna posa.

Due letture hanno prodotto lo stesso SHA-256 b9badc78a7fc39868481b8b28d11a1d02640a876e52ff4959cc66fe1885f920b. L'analisi usa il log storico e il sorgente pubblico 1.6.2. La ricetta 1.6.1, il picco RSS e la parità scientifica restano da verificare.

[Script](verifica.py) · [Riscontro](riscontro.json)
