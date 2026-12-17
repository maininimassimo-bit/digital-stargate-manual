# BKL-046 — Maschera indipendente SHASSA per il fondo celeste M20

Il riferimento è la mappa Hα levigata e con continuo sottratto del campo SHASSA 153. La copia locale coincide byte per byte con quella custodita su H:. I 154 centri delle celle ZTF già fissate corrispondono a 154 pixel validi del riferimento, fra 43,6 e 81,9 Rayleigh. I pixel della mappa levigata sono spazialmente correlati. I valori servono a ordinare le posizioni della maschera. [Prodotti SHASSA del campo 153](https://amundsen.swarthmore.edu/ImagePages/153.html)

La prova esclude soltanto dalla stima i 30, 51 o 77 pixel SHASSA più luminosi. Il controllo esclude lo stesso numero di pixel più deboli. Le celle di verifica rimangono identiche. Il criterio richiede di conservare il 90–110% del segnale sintetico in entrambe le coppie e di aumentare al massimo del 10% il P90 in ciascun settore escluso rispetto al modello senza maschera.

| Maschera dal riferimento | Celle dell’apertura centrale protette su 28 | Configurazioni che superano entrambi i criteri su 6 |
| --- | ---: | ---: |
| 30 più luminose | 7 | 2 |
| 51 più luminose | 11 | 0 |
| 77 più luminose | 15 | 0 |
| 30 più deboli | 9 | 0 |
| 51 più deboli | 10 | 0 |
| 77 più deboli | 13 | 0 |

Nessuna configurazione raggiunge il 90% di conservazione per l’iniezione centrale. La risposta nelle singole coppie varia fra 46,04% e 86,90%. I due esiti congiunti positivi riguardano il modello costante e quello affine per l’iniezione spostata, con il 20% più luminoso. Quella posizione rispettava la tolleranza di flusso anche senza maschera. La regola SHASSA provata qui non qualifica una protezione generica del segnale diffuso. Il riscontro riguarda queste forme sintetiche e questa scala angolare. Il confronto non assegna ai valori Hα una misura di flusso ZTF r.

Per riprodurre, eseguire `misura.py` passando la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti, del modello sul cielo e della prova con maschere note, il runtime scientifico NumPy/Astropy, il FITS SHASSA compresso e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `11cc4be600f544a457df3474d156a372bb6386f5f5f1a7ced89fe92f893ece45`. Nessun avvio PixInsight o chiusura scientifica.
