# Orione | Estensione della ricerca agli angoli dei ritagli esistenti

La query PS1 DR2 copre un cono di 0,50° e ha restituito tutte le 14.179 righe dichiarate dal conteggio MAST. Le 6.509 righe del catalogo della prova precedente sono presenti e identiche. Il raggio dei candidati è 1.700″, con 100″ di margine nominale per il controllo dei vicini. Le quattro immagini ZTF da 2.400″, le PSF, le maschere, i criteri delle coppie e la calibrazione sono gli stessi della prova precedente. [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)

| Separazione | Candidate | Complete in tutte le visite e a tutte le larghezze |
| --- | ---: | ---: |
| 2–3″ | 3 | 1 |
| 3–4,5″ | 7 | 4 |
| 4,5–6″ | 15 | 10 |
| Totale | 25 | 15 |

Le 10 coppie precedenti sono tutte presenti e se ne aggiungono cinque. Il totale supera il minimo di 12 coppie, ma nella fascia 2–3″ le altre due candidate cadono fuori dai ritagli in tutte e quattro le visite. La soglia di tre coppie per fascia resta aperta. Questo risultato non qualifica il confronto indipendente con il Cigno.

I file di lavoro e il catalogo originale sono stati salvati su H:. Il pacchetto compresso è stato verificato su H: e K:. Per riprodurre, usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B` con `misura.py`, passando in ordine Orion-Poisson-GLS/fonti, Orione-Coppie-PS1-PSF, M20-Coppie-PS1-Osservate, Orion-PSF-Stelle-Reali, Orione-PSF-Zero-Differenziale e un nuovo output.
