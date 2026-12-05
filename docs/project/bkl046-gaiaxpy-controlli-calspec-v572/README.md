# BKL-046 — verifica GaiaXPy e CALSPEC sulle stelle di ancoraggio

GaiaXPy 2.2.0 ha calibrato tramite l’API pubblica le righe continue DR3 di GD153 e GD71. Si confrontano i flussi assoluti integrati in sei intervalli larghi con i FITS CALSPEC osservativi fissati nel protocollo. Le curve sono integrate sulle rispettive griglie senza adattare una normalizzazione. Gli intervalli larghi riducono la sensibilità alle differenze di risoluzione e non sostituiscono un modello della risposta spettrale. [CALSPEC, STScI](https://www.stsci.edu/hst/instrumentation/reference-data-for-calibration-and-tools/astronomical-catalogs/calspec)

| Intervallo nm | GD153, scarto GaiaXPy da CALSPEC | GD71, scarto GaiaXPy da CALSPEC |
| --- | ---: | ---: |
| 400–500 | −0,426% | −0,596% |
| 500–600 | +0,018% | +0,150% |
| 600–700 | −0,379% | −0,129% |
| 700–800 | +0,239% | +0,507% |
| 800–900 | +0,042% | −0,134% |
| 900–950 | +1,448% | +0,764% |

L’uso della covarianza per propagare l’incertezza integrata produce un sigma formale compreso fra 0,560 e 1,158 volte quello stimato con la sola diagonale. Il sigma Gaia è formale e non include le sistematiche o l’incertezza di CALSPEC. La prova non assegna significatività statistica agli scarti.

GD153 e GD71 sono due delle stelle che ancorano la scala SPSS a CALSPEC. La calibrazione esterna Gaia DR3 usa quella scala. Le misure sono quindi controlli di coerenza su una scala condivisa. La validazione esterna richiede una coorte con esclusione documentata dalla calibrazione e un riferimento osservativo adeguato. Anche la sola appartenenza a PVL è insufficiente, perché parte di quella libreria è stata usata nella calibrazione. [Pancino et al. 2021](https://academic.oup.com/mnras/article/503/3/3660/6177670) · [Montegriffo et al., calibrazione esterna BP/RP, §3](https://arxiv.org/html/2206.06205#S3)

I quattro ingressi con impronte fissate sono archiviati sullo storage fisico. Il calcolo usa l’ambiente verificato nel dossier API v571 e l’opzione `--site` del verificatore. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna chiusura scientifica o chiamata nativa PixInsight.
