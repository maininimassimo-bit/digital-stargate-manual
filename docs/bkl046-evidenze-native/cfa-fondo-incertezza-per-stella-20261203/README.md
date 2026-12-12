# BKL-046 — incertezza della misura CFA del fondo per stella

Il confronto rilegge per impronta i rapporti delle finestre esterne sui due mosaici e appaia mediana e media tagliata al 10% per coda sulle stesse finestre. Le 4.096 repliche ricampionano intere stelle entro campo, preservando insieme le finestre, le parità e le calibrazioni disponibili. Il calcolo è stato eseguito due volte con risultati identici.

| Campo e metrica P90 | Media tagliata meno mediana | Percentili 2,5–97,5 del ricampionamento |
| --- | ---: | ---: |
| IC 1805, residuo assoluto esterno (ADU) | +4,39 | +0,72 a +20,11 |
| M8–M20, residuo assoluto esterno (ADU) | −8,30 | −13,67 a +2,30 |
| IC 1805, variazione della frazione d’ala (punti percentuali) | +0,136 | −0,118 a +0,470 |
| M8–M20, variazione della frazione d’ala (punti percentuali) | −0,271 | −1,267 a +1,451 |

Il residuo su IC 1805 favorisce la mediana nel ricampionamento delle 32 stelle osservate. L’effetto di segno opposto sulle 29 stelle di M8–M20 mantiene il segno escludendo una stella alla volta, ma l’intervallo ricampionato include zero. Per le ali su M8–M20, lo scarto puntuale cambia da −0,271 a +0,237 punti percentuali passando da 856 finestre comuni ai due stimatori a 854 comuni a tutti e quattro. Entrambi gli intervalli includono zero, quindi il confronto non stabilisce un ordinamento stabile delle ali.

Le finestre condividono il mosaico. Gli intervalli descrivono la sensibilità in questi due campi e non correggono una possibile correlazione spaziale fra stelle. Restano da verificare un fondo indipendente e il confronto nativo. [Evidenza delle finestre esterne](../cfa-fondo-finestre-esterne-due-campi-20261203/README.md)
