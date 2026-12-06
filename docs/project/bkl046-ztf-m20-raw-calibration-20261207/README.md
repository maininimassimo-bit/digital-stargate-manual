# BKL-046 — Fondo di M20 nelle esposizioni grezze ZTF

La misura appaia 59 celle di cielo da 64 × 64 pixel fra quattro esposizioni M20 di ZTF in banda r, CCD08/Q1. Ogni cella impiega almeno l’80% di pixel DQ=0 e finiti. Le estensioni FITS 1 e 5 contengono i pixel sensibili e l’overscan dell’amplificatore F. Il legame fra ritaglio e quadrante è verificato tramite WCS e quello fra coordinate del quadrante grezzo e calibrato tramite correlazione dei gradienti. Per tutte le pose la correlazione con l’orientamento identico supera 0,975 salvo arrotondamento, con correlazione massima 0,016 sugli orientamenti ribaltati.

| Riferimento rispetto al 22 giugno 2018 | Grezzo (DN) | Dopo overscan (DN) | Dopo bias (DN) | Dopo flat ad alta frequenza (DN) | Immagine d’archivio (DN) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 19 giugno | 232,62 | 234,08 | 234,04 | 234,19 | 234,01 |
| 8 luglio | 187,39 | 238,24 | 238,25 | 238,29 | 238,23 |
| 9 luglio | 182,70 | 233,61 | 234,28 | 234,41 | 234,33 |

Valori mediani delle differenze fra celle corrispondenti. L’overscan è la mediana dei 30 pixel di ogni riga. I bias e i flat sono quelli identificati nei metadati dei prodotti scientifici. Il replay si ferma prima del flat a bassa frequenza e della correzione di non linearità. La tabella mostra che il rialzo precede la calibrazione e che l’offset elettronico osservato nell’overscan ne attenuava l’entità nei confronti con luglio. La causa fisica del rialzo resta da stabilire.

I quattro FITS grezzi e il quadrante scientifico del 19 giugno sono identificati da URL e SHA-256 in `inputs.json`. La verifica rilegge questi file e le acquisizioni congelate di bias, flat e ritagli. Eseguire `misura.py riscontro.json` con Python e l’ambiente Astropy 7.2.0 e NumPy 2.3.5 indicati nello script. Due letture hanno prodotto lo stesso SHA-256 per il rapporto, `501ce3831d4379a6ebe32a0974db8ca4c9d66276a3a7e66ebb12ead72157ac2a`.

Evidenza offline per DIFFUSE_BACKGROUND. PixInsight/MARS non è stato eseguito. Nessuna chiusura scientifica.

- [IRSA — ZTF Metadata](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)
- [The ZTF Science Data System, §13.2](https://web.ipac.caltech.edu/staff/fmasci/ztf/ztf_pipelines_deliverables.pdf#page=97)
