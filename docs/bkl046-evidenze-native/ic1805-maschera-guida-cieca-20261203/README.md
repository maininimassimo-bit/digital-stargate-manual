# BKL-046 · Maschera stimata da pose disgiunte su IC 1805

Per ciascuna coppia di valutazione sono state usate le due pose di riferimento escluse dalla coppia. Lo stesso profilo sintetico era presente anche nella guida. Il piano robusto e il taglio unilaterale a 2,5 sigma robusti vedevano solo i dati della guida, senza la maschera vera. La maschera nota è stata usata dopo il fit per contare le celle contaminate. I due modelli sono stati verificati con il criterio congiunto del 5% su flusso e norma relativa, in entrambe le direzioni.

Tutte le 504 coppie-profilo restano valutabili con la soglia spaziale di sei celle, ma nessuna passa con offset o piano. Anche nei profili corti l’esclusione lascia un numero mediano di celle contaminate fra 24 e 32. Quella soglia spaziale da sola non è sufficiente con questa stima della maschera. In condizioni di maschera nota tutti i casi valutabili rispettavano entrambi i criteri.

Il test è offline e riguarda la specifica stima da due pose disgiunte dello stesso dataset, con iniezione comune. È riproducibile con verifica.py, setup-inversione.py, il fascicolo fondo-posizione-v1 e il runtime DLL della replica storica. [Caso con maschera nota](../ic1805-geometria-maschera-20261203/README.md)
