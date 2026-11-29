# BKL-046 ? Coorte IGAPS per il confronto dei due ordini di posa

L'inventario esteso trova 28 coppie con offset per primo in 20 notti, tutte in banda r e con pose di circa 30 secondi. Non ci sono quadruple con entrambi gli ordini sullo stesso campo e nella stessa notte. Anche il confronto sullo stesso campo entro 90 notti restituisce zero con i limiti fissati per durata, intervallo e seeing.

Ho individuato 12 notti con abbinamenti fra campi diversi ma vicini, osservati nella stessa notte. Ho escluso una notte perche' l'abbinamento riusava il campo 7594, gia' riservato nello studio. La coorte fissata contiene 11 notti, 22 coppie, 44 pose e 176 frame CCD. Ogni notte confronta i due ordini a distanza di non piu' di un'ora, con separazione fra i centri da 1,25 a 4 gradi, differenza di seeing entro 0,5 arcsec e differenza d'intervallo entro 90 secondi.

Gli header DATE-OBS, RUN e IMAGEID concordano con l'indice e confermano l'ordine in tutte le 22 coppie. Quattro pose del 2004 hanno uno scarto MJD-OBS oltre 10 secondi, con massimo 14,35 secondi. L'ordine viene verificato tramite DATE-OBS. Sono stati acquisiti tutti i 176 frame e le otto mappe di confidenza.

Il confronto fissato conserva la posa nominale al numeratore in entrambi gli ordini. Per ciascuna coppia stima la scala sulle stelle che escludono CCD 2 in entrambe le pose e misura il residuo sulle stelle che restano sul CCD 2. Per ciascuna notte confronta le due mediane, con almeno 12 stelle ammissibili per coppia. La misura deve ancora essere eseguita. Rimangono possibili effetti di campo e di sequenza, e la coorte non si estende alle pose brevi del 2003. NOISE_FLUX/3 resta aperto. [Indice delle immagini IGAPS](https://www.star.ucl.ac.uk/IGAPS/images/).
