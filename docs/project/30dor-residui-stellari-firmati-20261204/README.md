# 30 Doradus · Residui stellari con segno nelle mappe DeMCELS

Il precedente studio cercava un nucleo positivo dopo la sottrazione del continuo. Qui si misura un’ampiezza con segno nelle stesse 44 posizioni stella–tessera. Il fit mantiene centro Gaia e larghezza del nucleo N662, usa i pixel nativi entro 2,1″ e stima insieme un fondo piano. I controlli sono 16 posizioni candidate a distanze fissate di 6″ e 9″, escluse entro 3″ dalle stelle della selezione Gaia disponibile. Ogni misura ha almeno otto controlli validi. [Studio precedente](../../bkl046-evidenze-native/30dor-psf-continuo-sottratto-20261203/README.md)

| Tessera | Ampiezza negativa | Residuo negativo più estremo di tutti i controlli locali |
| --- | ---: | ---: |
| T09 | 15/16 | 13/16 |
| T08 | 26/28 | 11/28 |

Tra le 15 stelle comuni, sei superano tutti i rispettivi controlli in entrambe le tessere e hanno segno negativo in entrambe. Il risultato rende misurabili residui deboli o negativi che una ricerca limitata a nuclei positivi avrebbe scartato. I controlli sono locali, riusano lo stesso campo e la soglia è descrittiva. Il modello non misura la PSF del prodotto sottratto, l’origine del residuo o il suo contributo alle aperture diffuse.

Le due esecuzioni hanno prodotto lo stesso SHA-256. Per riprodurre usare verifica.py con un percorso di uscita nuovo, il runtime Python 3.12 con NumPy e Astropy e la radice dell’archivio coordinatore. Vengono verificate le impronte del catalogo, della selezione e dei due ritagli pubblici. La validazione scientifica e le prove native restano aperte.