# BKL-046 · 30 Dor, larghezze e provenienza dei prodotti MUSE

Gli header dei sei prodotti conservano gli identificativi delle esposizioni grezze e le misure QC per sorgente del piano intorno a 6975 Å. Le coppie A818/A785, C003/C037 e C987/C057 hanno insieme vuoto di esposizioni grezze in comune. Nei quattro ritagli estesi i metadati QC e la provenienza sono identici ai ritagli originali. Le larghezze sono state ricalcolate dai valori positivi per sorgente con la media geometrica X/Y. Gli header mantengono le posizioni di alcune sorgenti con larghezza −1. Queste sorgenti restano registrate come fit falliti. [Definizione dei campi QC MUSE](https://ftp.eso.org/pub/dfs/pipelines/instruments/muse/muse-pipeline-manual-2.2.pdf#page=114)

Per A818/A785 e C003/C037 sono stati scaricati ritagli spettrali intorno al piano QC senza ritaglio spaziale. I WCS permettono di appaiare le posizioni QC entro 0,35″, richiedendo una distanza dal secondo candidato di almeno 0,60″. Usare l'origine pixel 0 o 1 restituisce gli stessi identificativi appaiati. I quattro controlli traslati di 5″ restituiscono al massimo un abbinamento.

| Coppia | Sorgenti appaiate sull'intero campo | Variazione mediana FWHM del secondo rispetto al primo | Entro 13″ | Variazione mediana entro 13″ |
| --- | ---: | ---: | ---: | ---: |
| A818/A785 | 38 | −0,059″ | 6 | −0,053″ |
| C003/C037 | 16 | +0,008″ | 1 | −0,021″ |

Le sei misure locali della coppia A hanno tutte segno negativo. L'unica misura locale della coppia C è insufficiente per descrivere la dispersione locale. Le misure QC danno un riferimento empirico per la dipendenza fra visite a 6975 Å. La PSF di H-alfa e un eventuale kernel comune con DeMCELS richiedono ancora evidenza a lunghezza d'onda e posizione pertinenti. [Controllo nelle bande laterali di H-alfa](../bkl046-30dor-muse-psf-continuo-appaiata-20261204/README.md)

I nuovi FITS sono archiviati su H con il manifesto delle impronte. Due esecuzioni per ciascun rapporto hanno prodotto gli stessi byte. Nessuna prova nativa e nessuna chiusura scientifica.
