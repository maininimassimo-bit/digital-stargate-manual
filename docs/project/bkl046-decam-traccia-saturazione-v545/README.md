# Traccia della saturazione tra grezzo e InstCal su DECam S12

Il controllo SATURATION_BLEND/3 lega grezzo, SCI e DQ delle stesse sei esposizioni. Usa il confronto geometrico già verificato per il ritaglio e la convenzione DQ a codici delle versioni InstCal esaminate. Compara il codice 3 con i valori numerici SATURATA/B prima dell'overscan, dopo l'overscan e nel prodotto calibrato.

Fra centro e fascia 16–64 pixel senza angoli, tutti i 28.396 campioni con DQ 3 raggiungono il valore numerico grezzo dell'amplificatore prima dell'overscan. Dopo l'overscan restano sopra quel valore 28.311 campioni. In InstCal tutti e 28.396 hanno un valore finito, diverso da zero e inferiore al rispettivo SATURATA/B calibrato. Altri 13 campioni periferici raggiungono la soglia calibrata e hanno DQ 1. I campioni sono occorrenze pixel per posa e possono ripetersi fra esposizioni.

Il solo valore calibrato può quindi perdere la traccia del codice di saturazione in questo insieme. La prova non ricostruisce la risposta fisica, non dimostra recupero di flusso o colore e non equivale a una prova nativa. Le due repliche del calcolo coincidono byte per byte.

[NOIRLab, convenzioni DQ per immagini DECam non impilate](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf#page=97)
