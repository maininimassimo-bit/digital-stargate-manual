# BKL-046 · Orion e M20, copertura Gaia e sensibilità DQ al centro subpixel

Il lettore offline ha verificato gli SHA-256 dei quattro archivi Gaia DR3/SP Small Set. Sui FITS candidati, a G ≤ 19,5, ricadono 404 record con spettro codificato positivo in Orion e 3.426 in M20. I calcoli usano le WCS e le maschere DQ fissate nel fascicolo. La valutazione con centro subpixel conta i centri dei pixel all'interno di dischi interamente contenuti nel fotogramma, senza pesi d'area.

| Campo | Limite Gaia G | Raggio 7 e anello pulito, centro arrotondato | Centro subpixel | Entrate | Uscite |
| --- | ---: | ---: | ---: | ---: | ---: |
| Orion | 14,91 | 255 | 262 | 8 | 1 |
| Orion | 19,5 | 283 | 289 | 8 | 2 |
| M20 | 14,91 | 2.748 | 2.750 | 11 | 9 |
| M20 | 19,5 | 3.135 | 3.134 | 13 | 14 |

L'apertura ammette i bit DQ 1 e 11. Per l'anello a 8–12 pixel è richiesto che almeno il 75% dei centri dei pixel coperti sia valido e a DQ zero. Entrate e uscite confrontano il medesimo insieme di record. In M20 il piccolo cambiamento del totale accompagna 27 cambi di stato a G ≤ 19,5. ARB e RQ hanno approvato il confronto geometrico offline, sui byte vincolati nel riscontro.

Le prove native dovranno ancora verificare il catalogo caricato, i calibratori selezionati, la risposta ZTF r, i prodotti SPFC e la diagnosi MARS di M20. Questo riscontro contiene conteggi aggregati e impronte. Nessuna esecuzione PixInsight, ammissione R4 o chiusura scientifica. [Confronto fotometrico Orion](../bkl046-ztf-orion-aperture-ratio-20261206/README.md)

I dati Gaia provengono dalla missione ESA Gaia e dal consorzio DPAC, finanziato dalle istituzioni nazionali del Gaia Multilateral Agreement. [Crediti del rilascio Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/) · [Dati e crediti ZTF](https://irsa.ipac.caltech.edu/Missions/ztf.html)

Eseguire `python verifica-aggregato.py riscontro-aggregato.json` per ricontrollare le impronte del rapporto e le 12 tabelle di transizione.
