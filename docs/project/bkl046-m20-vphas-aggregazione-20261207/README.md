# BKL-046 · Effetto delle due aggregazioni sui segnali VPHAS+ iniettati

Il controllo replica il rapporto delle due mediane byte per byte a livello dei record e mantiene supporto, maschere, PSF e geometrie identici nelle quattro varianti. La prima aggregazione combina i campioni OmegaCAM per cella ZTF. La seconda combina le celle ZTF che ricadono nello stesso pixel SHASSA. Per ogni variante si confronta la risposta appaiata con lo stesso operatore applicato al solo segnale iniettato.

| Campioni OmegaCAM | Celle ZTF per pixel SHASSA | Errore L2 della sola aggregazione sui 204 casi validi |
| --- | --- | ---: |
| Mediana | Mediana | 5,7–17,7% |
| Media | Mediana | 2,5–18,7% |
| Mediana | Media | 1,5–6,0% |
| Media | Media | Al massimo 4,6 × 10⁻¹⁵ |

Con due medie e coefficienti congelati, tutti i 68 casi senza riga in r passano il controllo al 5%. Quando r contiene parte della riga, nessuno dei 136 casi corrispondenti lo passa con il termine r. L'errore L2 è 9,5–16,3% con coefficienti congelati e 7,4–34,1% dopo nuova stima. Con due medie e il solo piano, 36 dei 68 casi senza riga in r passano il controllo. Restano 84 casi senza copertura sufficiente in ogni variante.

La media a supporto fisso è lineare nel test. Il comportamento in presenza di contaminazione, pixel anomali e maschere adattive resta da verificare. La PSF è approssimata e la regressione con r può continuare a sottrarre Hα. Il criterio scientifico resta aperto. Due replay hanno prodotto gli stessi byte.

Per riprodurre usare `python -I -S -B confronta.py <radice-fonti-BKL046> <scratch> <cartella-FITS-VPHAS> <riscontro-nuovo.json>`.

- [Iniezione di riferimento sul supporto nativo](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/1733b5986ad0de1b661a79489c0aafa520175103)
