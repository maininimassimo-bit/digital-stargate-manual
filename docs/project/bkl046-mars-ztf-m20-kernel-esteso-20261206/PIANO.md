# Controllo M20 con kernel di raggio 2 pixel

Ai FITS M20 da 1800 arcosecondi e al medesimo elenco stellare si applica un kernel discreto separabile di raggio 2 pixel, con filtro normalizzato, simmetrico e a pesi non negativi. Il dominio dichiarato comprende varianze da 0 a meno di 2 pixel quadrati per asse. Non si introduce clipping della varianza richiesta.

Il confronto conserva gli stimatori nominali ed empirici, le metà di addestramento e verifica e le aperture fotometriche da 3 e 7 pixel. Tutte le varianti usano una guardia di 2 pixel su entrambe le immagini. Le due coppie sono eseguite con la stessa regola. Restano da conservare i rifiuti per copertura insufficiente e per dominio fuori specifica. Le immagini sono le stesse della prova a raggio 1, quindi il test misura la sensibilità al kernel e non aggiunge nuove epoche.
