# Rumore in aperture sui bias grezzi DECam S12

Su 30 bias grezzi si formano 15 coppie disgiunte, cinque per notte. Dopo la sottrazione dell'overscan per amplificatore si calcola la differenza divisa per la radice di due. Si misura la varianza della somma di pixel in aperture quadrate non sovrapposte, in finestre interne e separate per amplificatore. Come riferimento si usa l'area dell'apertura moltiplicata per la varianza marginale. La permutazione deterministica conserva i valori e rimuove il vicinato spaziale.

| Lato dell'apertura | Rapporto osservato rispetto al modello indipendente | Rapporto dopo permutazione |
| --- | ---: | ---: |
| 4 pixel | 1,12–5,00 | 0,991–1,006 |
| 8 pixel | 1,32–7,93 | 0,987–1,016 |
| 16 pixel | 1,75–12,34 | 0,988–1,068 |

Il modello di pixel indipendenti sottostima la varianza in tutte le combinazioni di coppia, apertura e amplificatore esaminate. Le differenze rimuovono il bias fisso comune, mentre possono mantenere variazioni temporali e rumore introdotto dall'overscan. I rapporti quindi non isolano la sola componente elettronica e non valgono come fattori universali per dati scientifici o altri strumenti. Sono archiviati i risultati per notte, amplificatore e coppia. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova nativa con PixInsight.
