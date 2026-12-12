# N11B. Controllo del deficit F660N sulla griglia HLA

Sono state verificate le impronte di otto esposizioni FLC e quattro mosaici ACS/HLA. Per ciascuna visita e banda sono state selezionate le stesse due esposizioni elencate dal contesto HLA. Il controllo registra localmente le sorgenti sul piano WCS HLA con una traslazione per esposizione, ricampiona in modo bilineare e misura il flusso di visita 02 rispetto a visita 01 in un’apertura di 5 px. Sono state provate cinque fasi della griglia, con centro nominale e traslazioni di ±0,25 pixel lungo ciascun asse. La fotometria usa fondo planare e normalizzazione con EXPTIME e PHOTFLAM. I rapporti usano la stessa banda e camera tra le visite. Due controlli sintetici verificano l’interpolazione di un piano e il recupero del livello costante quando un contributo DQ è escluso.

| Gaia DR3 4662155977262805504 | Rapporto HLA | Ricostruzione moderna, entrambe le esposizioni | Fasi utilizzabili |
| --- | ---: | ---: | ---: |
| F660N, contributi bilineari tutti validi | 0,7081 | 0,9906–1,0013 | 4/5 |
| F660N, almeno il 90% del peso bilineare valido | 0,7081 | 0,9908–1,0020 | 5/5 |
| F660N, almeno il 75% del peso bilineare valido | 0,7081 | 0,9907–1,0016 | 5/5 |
| F658N, almeno il 90% del peso bilineare valido | 1,0223 | 1,0199–1,0276 | 2/5 |
| F658N, almeno il 75% del peso bilineare valido | 1,0223 | 1,0203–1,0278 | 4/5 |

Per questa sorgente il deficit storico F660N non si riproduce con le FLC moderne sulla griglia HLA. Le due altre sorgenti non superano il requisito di copertura dell’apertura appaiata neppure alla soglia del 75%. La procedura non ricostruisce il rifiuto dei pixel o la combinazione storica HLA. Le versioni CALACS, la registrazione locale e l’interpolazione differiscono. Nessuna prova PixInsight è stata eseguita.

Riproduzione con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare a verifica.py una cartella di uscita vuota, il percorso dei pacchetti Python e la radice dell’archivio fisico H. Il rapporto contiene coperture, traslazioni e misure valide per ogni fase, inclusi i valori nulli.
