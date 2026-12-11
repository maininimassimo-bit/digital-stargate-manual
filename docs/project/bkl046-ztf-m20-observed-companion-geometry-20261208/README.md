# M20 · Geometria della compagna in coppie stellari osservate

Si riproducono integralmente le 29 coppie PS1 nelle dieci visite ZTF e i tre timbri esclusi dalla maschera. Per ciascuno dei 287 timbri ammessi si confronta un fit nominale con una griglia congelata di larghezze e spostamenti della compagna lungo l'asse della coppia. La sorgente debole conserva posizione e PSF nominali. I due fit usano gli stessi pixel e il medesimo fondo piano. La scelta dei parametri usa metà dei pixel, poi si misura l'errore sull'altra metà. Si invertono le metà.

| Separazione | Coppie | Timbri | Miglioramento in entrambe le metà | Variazione mediana MSE riservato per coppia |
| --- | ---: | ---: | ---: | ---: |
| 2–3″ | 7 | 70 | 47 | −16,0% |
| 3–4,5″ | 7 | 69 | 52 | −19,7% |
| 4,5–6″ | 15 | 148 | 100 | −24,4% |
| Totale | 29 | 287 | 199 | −16,3% |

Lo spostamento scelto è zero in 353 segmenti di verifica su 574. I parametri coincidono fra le due metà in 101 timbri su 287. La larghezza scelta è il limite inferiore 0,85 in 397 selezioni su 574. La griglia non identifica la larghezza fisica. La divisione a scacchiera può condividere rumore correlato. I risultati riguardano il solo campo M20 e lasciano aperte la calibrazione astrometrica e fotometrica. La verifica successiva richiede un riferimento PSF locale da sorgenti disgiunte e un controllo su visite indipendenti.

Per riprodurre usare misura.py con la cartella delle coppie PS1 osservate, le tre cartelle del loro banco originario, nell'ordine indicato nel README di quel banco, e un nuovo output. Impostare OPENBLAS_NUM_THREADS=1. Eseguire sintesi.py con il JSON risultante e un nuovo percorso. Due esecuzioni del fit hanno prodotto byte identici. [Banco delle coppie osservate](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/849dd189be546d13bf2bbc834e15e7f089066be7)
