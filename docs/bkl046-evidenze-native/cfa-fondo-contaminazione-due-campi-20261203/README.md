# BKL-046 · Gradiente e contaminazione controllati nelle misure CFA

I controlli aggiungono al profilo bilineare un gradiente lineare fissato dalla dispersione robusta locale, una contaminante gaussiana confinata all’anello di fondo oppure entrambi. La componente stellare è identica prima e dopo l’iniezione. La differenza fra le due misure quantifica la perdita di stabilità dello stimatore sullo stesso cielo ricostruito.

| Iniezione | Modello con P90 più basso per la variazione della frazione d’ala | IC 1805, punti percentuali | M8–M20, punti percentuali |
| --- | --- | ---: | ---: |
| Solo gradiente lineare | Piano locale | ≈0 | ≈0 |
| Solo contaminante nell’anello | Mediana | 0,172 | 0,289 |
| Gradiente e contaminante insieme | Media tagliata al 10% per coda | 0,493 | 1,193 |

Nel caso combinato la mediana arriva a 0,746 e 1,867 punti percentuali. Sono state rilette 256 aperture IC 1805 e 218 M8–M20 con copertura sufficiente. Le quattro posizioni della contaminante riusano la stessa apertura. Il risultato vale per le ampiezze e geometrie dichiarate. Non fornisce il livello assoluto del cielo né una scelta universale dello stimatore.

Per riprodurre usare verifica.py con il nome del campo IC1805 o M8_M20 seguito dagli argomenti del replay originale e da un nuovo percorso di output. I due JSON compressi contengono le singole misure e sono stati riletti dopo decompressione. [Controllo su finestre esterne](../cfa-fondo-finestre-esterne-due-campi-20261203/README.md)
