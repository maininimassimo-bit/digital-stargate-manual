# Cigno | Effetto fotometrico della PSF DAOPHOT ricostruita

Sulla visita del 1 luglio 2018 ho confrontato il FITS centrale IRSA, la gaussiana integrata e la gaussiana con tabella DAOPHOT. Tutti i 63 fit delle stesse 21 coppie sono riusciti. I tre modelli usano le stesse maschere, posizioni, regole di selezione e 62 stelle isolate. In ciascuna delle quattro divisioni spaziali, 31 isolate stimano lo zero e 31 lo verificano. I nuclei sono normalizzati dopo la stessa limitazione ai pesi non negativi. [Descrizione dei prodotti ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)

| PSF | RMS dei pixel del fit congiunto, DN | Scarto totale dopo calibrazione, mag | Scarto di contrasto, mag | Scarto dopo calibrazione sulle isolate escluse dalla stima, mag |
| --- | ---: | ---: | ---: | ---: |
| FITS centrale IRSA | 24,69 | 0,0578 | 0,0361 | 0,0547 |
| Gaussiana integrata | 34,31 | 0,0475 | 0,0521 | 0,0601 |
| Gaussiana con tabella DAOPHOT | 34,38 | 0,0643 | 0,0668 | 0,0534 |

I dati sono mediane tra le quattro mediane di scarto assoluto, tranne l'RMS, che riassume i residui in DN dei ritagli. La ricostruzione con tabella produce un errore mediano leggermente minore sulle isolate, ma peggiora il fit dei pixel e il contrasto delle coppie. Prima dello zero differenziale, la magnitudine totale delle coppie cambia di 0,0457 mag in mediana assoluta rispetto al FITS centrale. La gaussiana da sola mostra a sua volta un compromesso tra totale, contrasto e fit dei pixel.

Il controllo riguarda la stessa esposizione e non convalida la sostituzione del FITS mancante per il 15 luglio. Per riprodurre usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B` con `misura.py`, passando in ordine Cigno-Coppie-PS1-PSF, Filamenti-Campo-Indipendente, M20-Coppie-PS1-Osservate, Orion-Poisson-GLS/fonti, il runtime scientifico NumPy/Astropy e un nuovo output.
