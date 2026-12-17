# BKL-046 · Copertura e selezione fotometrica su nove pose ripetute di M15

Ho riletto i nove FLC del programma 12751, visita ibv402, verificando le impronte degli ingressi, l’identità delle pose, il chip UVIS2 e il pixel area map. Le pose F438W, F606W e F814W durano rispettivamente 340, 47 e 83 secondi e si distribuiscono su 0,03059 giorni. [Provenienza e acquisizione](../bkl046-wfc3-association-triplets-v1/README.md)

Ho proiettato nelle nove pose una griglia con passo di 8 pixel ancorata alla prima F606W. Con il margine di 40 pixel fissato dal protocollo fotometrico, 13.805 dei 14.042 punti del reticolo sono coperti in tutte le pose, pari al 98,31% del reticolo interno. La griglia dà una stima geometrica, distinta dai controlli su qualità e segnale.

Dei 17.272 massimi locali iniziali in F606W, 17.157 cadono nella copertura comune. Nessuno supera i controlli fotometrici ereditati in una delle nove pose. I massimi locali iniziali contano anche rumore, picchi ambigui e più massimi della stessa sorgente. Le 154.413 valutazioni posa–candidato riportano il primo veto incontrato.

| Primo veto | Valutazioni |
| --- | ---: |
| Spostamento del picco | 61.382 |
| Qualità del nucleo | 48.505 |
| Vicino entro il raggio di isolamento | 44.242 |
| Segnale centrale insufficiente | 284 |

Il confronto dei picchi fotometrici resta senza campione misurabile per questa visita. Le due esecuzioni hanno prodotto risultati identici. I veto rimangono applicabili alle quattro visite già qualificate a livello di intestazione. [Protocollo](protocollo.json) · [Esito per posa](riscontro.json)
