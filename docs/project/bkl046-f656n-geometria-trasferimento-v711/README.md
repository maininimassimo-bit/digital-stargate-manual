# BKL-046 · Geometria F656N di T Pyxidis e M8 v711

Il controllo usa il primo membro effettivamente presente di ogni associazione F656N nelle sette visite T Pyxidis e nelle quattro visite M8 selezionate. Gli header parziali identificano programma, filtro, correzione CTE completata e chip UVIS2. Il verificatore proietta le sorgenti Gaia selezionate in entrambe le immagini con WCS TAN/SIP, margine di 13 pixel e la partizione spaziale v707. Le tabelle aggiuntive di distorsione, i pixel, le maschere DQ e il rapporto segnale-rumore non intervengono in questo controllo. [Programma HST 12446](https://www.stsci.edu/hst-program-info/program/?program=12446) · [Metodo v707](../bkl046-f656n-30dor-profilo-stellare-v707/README.md)

| Campo | Coppie esaminate | Migliore minimo fra i tre gruppi | Candidati comuni nella prima coppia in graduatoria |
| --- | ---: | ---: | ---: |
| T Pyxidis | 21 | 2 | 8 |
| M8 | 6 | 3 | 12 |

In T Pyxidis alcune coppie condividono oltre il 95% della griglia, con al massimo otto candidati nelle coppie in testa. In M8 la coppia in testa condivide 500 punti su 2.601 in entrambe le direzioni. Nessuna delle 27 coppie raggiunge geometricamente il minimo di 20 sorgenti per gruppo necessario al confronto fotometrico v709. Il risultato riguarda i membri e il chip analizzati. Non richiede trasferimenti dei FITS completi. [Protocollo v709](../bkl046-f656n-30dor-intervalli-profilo-v709/protocollo.md) · [Riscontro](riscontro.json)

Il replay usa geometria.py con la radice dell'archivio BKL-046 e il percorso dei pacchetti Python di v708. I cataloghi Gaia, le associazioni e gli header sono conservati su H:. Il rapporto ne registra le impronte e due esecuzioni hanno prodotto lo stesso JSON. Nessuna chiusura scientifica.