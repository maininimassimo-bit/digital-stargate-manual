# Riscontro indipendente delle somme FITS

La verifica calcola la somma FITS a complemento a uno direttamente sui byte di ogni HDU. Usa Astropy per trovare gli offset, con decompressione disattivata, senza chiamarne i verificatori delle somme. Conferma la discordanza di CHECKSUM e DATASUM in tutte e sei le tabelle compresse IMAGE. Le dodici estensioni di controllo BACKGROUND_MODEL e MASK_MODEL superano entrambe le verifiche.

La convenzione FITS conserva in ZHECKSUM e ZDATASUM i valori dell’immagine originale prima della compressione. Qui IMAGE riporta quegli stessi valori anche nelle carte della tabella compressa. Il pattern è compatibile con valori ereditati dall’immagine originale. L’originale prima della quantizzazione non è disponibile tra gli input acquisiti e la causa a monte resta da accertare. La verifica riguarda i file distribuiti e non cambia lo stato delle misure esplorative. [Convenzione FITS per immagini compresse a tasselli](https://fits.gsfc.nasa.gov/registry/tilecompression/tilecompression2.0.pdf)

La query SIAP ridotta, anche con una regione di 0,01 gradi centrata sulla sorgente 567, restituisce gli stessi URL get_fits per le sei pose. I servizi pubblici elencati non mostrano un secondo endpoint per questi frame ridotti. [Servizi VO J-PLUS DR2](https://archive.cefca.es/catalogues/jplus-dr2/vo_services.html)
