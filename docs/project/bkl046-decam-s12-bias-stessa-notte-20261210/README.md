# BKL-046 · offset DECam S12 misurato da bias indipendenti

L'archivio NOIRLab ha restituito 100 prodotti zero pubblici
per la notte e il programma 2014A-0415. Un prodotto ha durata
archiviata non esattamente nulla ed è escluso. Sono state
fissate otto pose a durata nulla, le due più vicine prima e
dopo ciascuna sequenza. Il rivelatore, la geometria dei due
amplificatori, il binning, il guadagno dichiarato, FPA e
firmware coincidono fra bias e flat. Gli header riportano
filtro u per i bias e r per i flat. [Archivio NOIRLab](https://astroarchive.noirlab.edu/)

| Modello rispetto al solo guadagno | Confronti migliorati | Variazione del P95, punti percentuali |
|---|---:|---:|
| Bias della sequenza di training trasportato al test | 10/16 | −0,00101…+0,00025 |
| Bias indipendente locale a ogni sequenza | 9/16 | −0,00128…+0,00041 |
| Offset stimato dai flat con il guadagno | 0/16 | +0,00549…+0,01781 |

Il bias centrato varia di 0,23–0,24 ADU RMS tra le sequenze e
di 0,25–0,31 ADU RMS fra i controlli prima e dopo. Sui 10.752
blocchi centrali comuni per amplificatore, l'offset misurato
dai bias modifica poco la previsione rispetto al solo guadagno.
L'ampiezza varia con il dominio spaziale. I risultati riguardano
le strutture a blocchi da 16 px e due sequenze della stessa notte.
Non confermano una causa fisica sui pixel delle pose scientifiche.

Gli otto estratti hanno DATASUM valido e CHECKSUM combinato
difforme. Tutte le copie da H: e dal K: fisico e i due rapporti
coincidono. Il registro e la conoscenza v456 conservano aperti
tutti i 25 assi. Nessun avvio PixInsight.

Per riprodurre, conservare come cartelle sorelle v452, v454 e
v455 e usare `cerca.py` e `acquisisci.py` per ricostruire gli
ingressi. `misura.py` accetta le directory degli estratti flat
precoci, flat tardivi e zero, più un nuovo JSON di uscita.
