# BKL-046 · Sensibilità spaziale del contrasto Hα di N11B

Il calcolo riproduce i valori [allineati](../n11b-acs-allineamento-visite-20261203/) usando lo stesso supporto e la stessa risposta lineare a quattro bande. A ogni replica assegna pesi esponenziali ai blocchi spaziali, condivisi tra le visite. Per ciascuna visita ricalcola la media pesata nell'apertura e la mediana pesata nell'anello. Confronta la pesatura per punto con blocchi di lato 0,20″, 0,40″ e 0,80″ in due fasi del reticolo, con 1.536 repliche per configurazione. Il lato 0,20″ conserva lo stesso numero di unità della pesatura per punto.

A 3″ il contrasto resta negativo nelle due visite in tutte le repliche. A 5″ il contrasto è positivo in entrambe in circa l'87% delle repliche con blocchi da 0,80″, rispetto al 100% circa con pesi per punto. Con i blocchi da 0,80″ la dispersione della differenza appaiata resta nell'ordine di 0,20–0,21 × 10⁻¹⁵ a 3″ e 0,27–0,29 × 10⁻¹⁵ a 5″. Le frazioni descrivono la sensibilità sul supporto osservato, condizionata alla costruzione dei blocchi. Restano aperte le incertezze di PSF, passabanda, calibrazione e registrazione.

Riproduzione con directory di uscita, runtime Astropy/NumPy, directory SciPy e radice dell'archivio fisico. Nessuna prova nativa eseguita.
