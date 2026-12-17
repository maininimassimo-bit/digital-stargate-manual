# BKL-046 | Sensibilità del confronto fotometrico M20

Il confronto rielabora lo stesso campione congelato di 29 coppie misurate in dieci visite, per 287 timbri con risultati appaiati. La statistica è la mediana delle differenze per coppia rispetto alla PSF nominale, dove ogni scarto per coppia è la mediana degli errori assoluti sulle visite incluse. I valori negativi indicano minore scarto rispetto al catalogo PS1. Il programma ripete il calcolo togliendo una visita oppure una coppia alla volta e descrive anche le singole visite.

| Separazione | Modello | Delta totale su tutte le visite | Intervallo omettendo una visita | Intervallo omettendo una coppia | Visite singole con delta negativo |
| --- | --- | ---: | ---: | ---: | ---: |
| 2–3″ | Globale | −0,01407 | [−0,01461, −0,01356] | [−0,01487, −0,01255] | 9/10 |
| 2–3″ | Locale | −0,00939 | [−0,01458, −0,00421] | [−0,01021, −0,00914] | 7/10 |
| 2–6″ | Globale | +0,00075 | [−0,00016, +0,00161] | [+0,00071, +0,00123] | 4/10 |
| 2–6″ | Locale | +0,00067 | [−0,00004, +0,00098] | [+0,00060, +0,00071] | 3/10 |

Valori in magnitudini dopo la correzione differenziale dello zero fotometrico. Nel gruppo più vicino (sette coppie) il segno favorevole dello scarto totale si conserva in tutte le omissioni per entrambi i modelli. Lo scarto del componente debole cambia segno nelle analisi di sensibilità dello stesso gruppo. Nell'intero campione il delta totale resta vicino a zero e cambia segno in alcune omissioni di visita. Nella fascia 4,5–6″ resta positivo in tutte le omissioni.

Le omissioni riutilizzano i fit originali e gli zeri fotometrici già stimati. Le stesse coppie ricorrono nelle diverse visite. Il test misura la sensibilità sul campione M20 e lascia aperte la trasferibilità a un campo indipendente, l'accuratezza assoluta e la conferma nativa in PixInsight.

Riproduzione con `python -I -S -B misura.py fonte.json esito.json`. Il programma verifica l'impronta SHA-256 della [fonte congelata](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/dace6905b040bdf6939b4ba720715859a57ae2bc/docs/project/bkl046-ztf-m20-donor-psf-differential-zero-20261209/riscontro.json). Due esecuzioni hanno prodotto lo stesso JSON.
