# BKL-046 · Ricerca di una compagna a posizione ignota sulla Trifida

Il test usa gli stessi pixel ZTF, le stesse maschere e le 1.872 iniezioni sintetiche del confronto a posizioni note. La posizione della primaria è fornita all'algoritmo. La posizione della compagna viene cercata fra 188 spostamenti con passo 0,5 pixel e distanza fra 1 e 4 pixel. Il filtro misura il residuo dopo aver tolto le componenti del modello primario e del fondo costante. La soglia è il 90º percentile dei massimi sui controlli di addestramento. Ogni controllo viene escluso dal modello stellare usato per calcolarne il massimo. Nessuna stella dei settori di verifica contribuisce alla soglia.

Nei 104 ritagli di verifica senza iniezione, 10 superano la soglia.

| Separazione (px) | Compagna al 20%, localizzate | Compagna al 50%, localizzate | Compagna al 100%, localizzate |
| --- | ---: | ---: | ---: |
| 1,25 | 46/208 | 158/208 | 199/208 |
| 2,00 | 57/208 | 193/208 | 206/208 |
| 3,50 | 29/208 | 200/208 | 206/208 |

Una localizzazione richiede superamento della soglia e distanza entro 0,75 pixel dalla posizione iniettata. Per le compagne al 20%, a 3,5 pixel ci sono 72 superamenti della soglia e soltanto 29 entro tolleranza. Il confronto include quindi sia i mancati rilevamenti sia la scelta della posizione sbagliata. I conteggi derivano da varianti sugli stessi ritagli e non stimano una frequenza universale. La ricerca è limitata a una primaria già individuata. Restano aperti il rilevamento a campo intero, le doppie fisiche e l'esecuzione PixInsight.
