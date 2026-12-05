# NGC288 · Riproduzione delle misure dai FITS del pacchetto nativo

Il riduttore offline già congelato rilegge soltanto i piani FITS esportati, il protocollo e le due pose brevi di riferimento. Riconduce le coordinate locali dei ritagli al rivelatore e confronta l'intero esito di ogni variante, inclusi supporto, aperture, fondo e tassi fotometrici.

| Piano DQ | Misure riprodotte | Supporto insufficiente |
| --- | ---: | ---: |
| FLT originale | 41 | 23 |
| Replay AstroDrizzle su FLC | 41 | 23 |
| Bit 4096 azzerato | 51 | 13 |

I 192 esiti corrispondono esattamente agli originali, con scarto massimo zero sui tassi. Due copie del pacchetto e dei riferimenti producono lo stesso rapporto. Questo riscontro fornisce i valori attesi per la prova di lettura e fotometria in PixInsight. L'esecuzione nativa resta soggetta ad ammissione R4.
