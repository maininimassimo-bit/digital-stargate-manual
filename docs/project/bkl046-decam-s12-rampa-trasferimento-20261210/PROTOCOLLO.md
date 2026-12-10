# DECam S12 · trasporto dei coefficienti tra due notti

Riprodurre integralmente il rapporto v452 da ciascuna copia degli
estratti. Usare soltanto le coppie che hanno superato il controllo
v452 su entrambi gli amplificatori. Usare gli stessi blocchi centrali
da 16 pixel, sull'intersezione dei blocchi utilizzabili in tutte le
16 pose. Richiedere almeno l'80% di copertura per amplificatore.

Definire il residuo spaziale di ogni posa come la mediana del blocco
meno il livello mediano centrale osservato della posa. Usare quel
livello anche sui dati di verifica. Per ogni amplificatore stimare
una mappa di coefficienti su una notte e valutare le otto pose
dell'altra, in entrambe le direzioni. Usare minimi quadrati senza
regolarizzazione. Valutare i modelli livello costante, solo guadagno,
offset più guadagno, e le due varianti con una mappa lineare nel
tempo. Il guadagno usa il livello diviso per la media del training.
Per la regressione temporale usare l'orario osservativo dell'indice
NOIRLab, centrato all'interno di ciascuna rampa e diviso per la
durata della rampa. Ogni direzione riusa gli stessi blocchi e la
stessa posa per tutti i modelli.

Riportare il P95 dell'errore assoluto in frazione del livello
centrale, i numeri di condizionamento, la correlazione livello-tempo
e la variazione della mappa additiva fra notti e modelli. Le
acquisizioni non alternano la sequenza dei livelli fra le notti.
La variabile temporale è diagnostica, senza attribuzione causale.
Nessuna correzione applicata alle immagini e nessuna esecuzione nativa.
