# Previsione della varianza dei flat ASI2600MC

Nell'asse NOISE_FLUX di BKL-046 abbiamo misurato quanto il segnale registrato aiuti a prevedere la varianza di un nuovo flat. Le osservazioni provengono dal [dossier sui calibratori ASI2600MC](../bkl046-asi2600mc-calibrator-covariance-v1/README.md). Il protocollo usa sette coppie cronologiche di flat a 3 s, nove riquadri fissi e quattro parità Bayer per 252 predizioni.

Per ogni predizione si escludono simultaneamente dal fit la coppia intera e il riquadro intero. Il riferimento dark a 3 s per parità usa i riquadri diversi da quello escluso. Il segnale misurato nel caso di test entra come predittore e la sua varianza misurata resta riservata alla valutazione. Ventotto predizioni usano un segnale esterno all'intervallo visto nel fit per quella parità.

| Modello | Errore assoluto relativo mediano | 95° percentile | Errore entro il 10% |
| --- | ---: | ---: | ---: |
| Costante per parità | 3,31% | 11,10% | 237/252 |
| Lineare condiviso | 3,17% | 9,55% | 240/252 |
| Lineare per parità | 2,63% | 9,06% | 242/252 |
| Lineare più quadratico per parità | 2,65% | 8,95% | 245/252 |

Il modello lineare per parità riduce l'errore mediano rispetto alla costante in tutte le sette coppie. Il quadratico migliora la mediana rispetto al lineare in tre coppie su sette. I 252 risultati condividono le sette coppie. La misura riguarda una camera, una sessione, una durata di posa e un livello di illuminazione. Per misurare il guadagno elettronico e verificare la linearità rispetto alla dose servono acquisizioni a dosi indipendenti. Le evidenze sono offline e gli assi scientifici BKL-046 restano aperti.

Su DSG-Shared, eseguire in questa directory con Python e il runtime NumPy già installato in O:/BKL046-ACS-WFC-runtime-7.2.0. Scegliere un file di destinazione assente.

    python -I -S -B misura.py . replica.json

La replica va confrontata byte per byte con riscontro.json. Il programma verifica gli SHA-256 dei due input registrati nel protocollo.
