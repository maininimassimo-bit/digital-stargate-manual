# BKL‑046 · Fotometria FLT/FLC sulle pose lunghe di NGC 288

Il confronto usa otto coppie FLT/FLC MAST delle stesse esposizioni ACS/WFC F606W da 130 s, quattro per visita. Le 111 sorgenti provengono dal campione Gaia già fissato. Le aperture hanno lo stesso centro sul rivelatore nei due prodotti e usano i pixel validi in entrambi, le mappe PAM verificate e i due anelli di fondo del confronto sulle pose brevi. Il controllo conserva i valori DQ originali e tutti gli esiti, anche quando il supporto è insufficiente.

| Raggio | Misure valide su 888 valutazioni | Sorgenti con almeno due misure per visita | Mediana FLC−FLT per visita | 90° percentile assoluto per visita |
| --- | ---: | ---: | ---: | ---: |
| 3 px | 314 | 37 | +0,318% / +0,341% | 0,570% / 0,652% |
| 6 px | 303 | 35 | +0,287% / +0,298% | 0,516% / 0,548% |
| 9 px | 291 | 33 | +0,231% / +0,242% | 0,457% / 0,486% |
| 12 px | 287 | 33 | +0,204% / +0,214% | 0,385% / 0,467% |

Le statistiche aggregano prima le singole esposizioni all'interno di ogni sorgente e visita. Si riferiscono al sottoinsieme con supporto comune e almeno due misure per visita. Restano aperti il recupero del flusso per i nuclei saturi, la calibrazione del flusso assoluto e il confronto con una nuova ricalibrazione CTE. Nessuna chiusura scientifica è attribuita a questo controllo.

[Riscontro e impronte degli ingressi](NGC288-FLC-FLT-pose-lunghe-riscontro.json)

## Intervalli appaiati tra le due visite

Il confronto usa le 33 sorgenti con almeno due misure valide per visita a tutti e quattro i raggi. Per ogni sorgente sono state confrontate le mediane delle due visite. Gli intervalli al 95% provengono da 8.192 ricampionamenti delle sorgenti appaiate, condizionati alle due visite e al campione selezionato. Le 16 esclusioni di una posa per visita misurano la sensibilità alle esposizioni disponibili.

| Raggio | Contrasto mediano | Intervallo condizionato al 95% | Intervallo delle 16 esclusioni |
| --- | ---: | ---: | ---: |
| 3 px | +0,054 | -0,001 / +0,151 | +0,038 / +0,079 |
| 6 px | +0,040 | +0,001 / +0,085 | +0,025 / +0,049 |
| 9 px | +0,018 | -0,014 / +0,053 | +0,012 / +0,032 |
| 12 px | +0,015 | -0,037 / +0,058 | +0,010 / +0,028 |

Valori in punti percentuali di FLC−FLT, con contrasto della seconda visita rispetto alla prima. Gli intervalli sono descrittivi per raggio. Restano aperti il recupero del flusso saturo, la calibrazione assoluta e il trasferimento a campi indipendenti.

[Riscontro riprodotto e impronte degli ingressi](NGC288-FLC-FLT-intervalli-appaiati-riscontro.json).

## Sensibilità alla stima del fondo

Ho mantenuto fissi le 33 sorgenti, le esposizioni e i pixel di apertura. Il controllo ha ricostruito il flusso di apertura prima della sottrazione del fondo da entrambi gli anelli in 1.195 misure. Lo scarto massimo della ricostruzione è stato inferiore a 3 × 10⁻¹² elettroni al secondo.

| Raggio | Contrasto con anello 16–22 px | Contrasto con anello 20–28 px | Sorgenti che cambiano segno |
| --- | ---: | ---: | ---: |
| 3 px | +0,055 | +0,054 | 0 su 33 |
| 6 px | +0,040 | +0,038 | 2 su 33 |
| 9 px | +0,015 | +0,025 | 1 su 33 |
| 12 px | +0,014 | +0,028 | 4 su 33 |

I contrasti sono espressi in punti percentuali di FLC−FLT. A 12 px il contrasto mediano resta positivo con entrambi gli anelli, mentre il massimo spostamento tra le singole sorgenti raggiunge 0,114 punti. Gli anelli si sovrappongono e il confronto rimane condizionato allo stesso campo e alle due visite.

[Riscontro riprodotto per anello di fondo](NGC288-FLC-FLT-sensibilita-fondo-riscontro.json).
