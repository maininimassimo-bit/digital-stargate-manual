# BKL-046 · N11B · Registrazione, fase e flusso Drizzle

Il confronto usa una sorgente Gaia nelle otto esposizioni ACS/WFC FLC del programma 9419, in F658N e F660N. Riproduce il rateo a 48 suddivisioni del riferimento congelato e applica due spostamenti per esposizione. Il primo è la distanza tra la posizione Gaia e il centro misurato nel FLC. Il secondo è lo spostamento angolare del caso estremo di Orione applicato come controllo, senza assumerlo come errore reale di N11B. [Programma HST 9419](https://www.stsci.edu/hst-program-info/program/?program=9419)

Si confrontano apertura sul rivelatore, apertura spostata sulla stessa ricostruzione e nuova ricostruzione Drizzle con mappa traslata. Fondo, DQ e raggio sono fissi in ogni confronto. L'area sul rivelatore conserva il Jacobiano WCS del riferimento. Tutti i 128 casi hanno supporto alle due risoluzioni della quadratura. Le configurazioni condividono la stessa sorgente e le stesse pose.

| Spostamento | Mediana assoluta su griglia fissa | Mediana assoluta dopo ricostruzione | Massima differenza fra i due metodi |
| --- | ---: | ---: | ---: |
| Da Gaia al centro misurato | 0,737 pp | 1,508 pp | 4,148 pp |
| Controllo con lo spostamento di Orione | 0,451 pp | 1,333 pp | 3,112 pp |

Con la posa F660N j8dj01xgq, raggio 0,25″, pixfrac 0,7 e scala 0,025″, la differenza fra i due metodi passa da −4,148 pp a fase zero a +3,822 pp a mezzo pixel. Il rateo sul rivelatore cambia di +0,224 pp nei due casi. La differenza a fase zero varia di 0,00027 pp passando da 48 a 96 suddivisioni. Sullo stesso set di parametri e con lo spostamento di Orione la differenza ha entrambi i segni fra le otto pose. La fase e la configurazione devono quindi essere tenute fisse nel confronto nativo.

Il calcolo riproduce il fenomeno in un secondo campo con una sola sorgente N11B. Gli ingressi e gli esiti delle repliche sono archiviati su H:. Il test usa Drizzle 2.2.0 offline. La propagazione dell'incertezza del centro e il confronto nativo PixInsight con ammissione R4 restano aperti. [Motore Drizzle STScI](https://spacetelescope-drizzle.readthedocs.io/en/latest/api/drizzle.resample.Drizzle.html)