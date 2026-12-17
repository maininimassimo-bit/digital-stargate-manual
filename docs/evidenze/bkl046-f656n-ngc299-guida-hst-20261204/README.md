# BKL-046 — Diagnosi della guida HST nelle pose NGC 299

I registri JIF e JIT sono stati associati alle due singole esposizioni e verificati per SHA-256. Per la posa del 28 aprile 2013 il JIF registra il fallimento di acquisizione della stella guida, guida a giroscopi e movimento del telescopio durante la posa. Per quella del 4 agosto registra guida fine e RMS V2 e V3 di 2,5 e 2,8 millisecondi d'arco. [Manuale STScI sui registri di osservazione](https://hst-docs.stsci.edu/hstdhb/5-observation-logs/5-2-using-observation-logs)

| Esposizione | Esito guida | Picchi rilevati con lo stesso criterio |
| --- | --- | ---: |
| ibyy81ixq | GYRO, NOLOCK, SLEWING | 5 |
| ibyy82l3q | FINE LOCK | 565 |

La prima posa lascia troppo pochi picchi per stimare una correzione astrometrica da Gaia. Nella seconda, i due gruppi Gaia riservati contano 29 e 32 corrispondenze con il WCS pubblicato. Una traslazione stimata sul gruppo di calibrazione riduce gli scarti mediani da 0,106 e 0,122 pixel a circa 0,094 pixel senza aumentare i conteggi. Due traslazioni usate come controllo negativo non producono corrispondenze nei gruppi riservati.

Il primo FITS riporta FINE nel campo FGSLOCK. Per l'esito della guida si è usato il registro di osservazione associato alla singola esposizione. La diagnosi documenta una causa osservativa per escludere la visita di aprile da nuovi tentativi con questa coppia. Nessun WCS o dato originale è stato modificato. Due repliche concordano. Nessuna prova PixInsight è stata eseguita.
