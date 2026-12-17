# BKL-046 · Perturbazioni congiunte di PSF e guadagno relativo su N11B

Il calcolo riproduce 70 confronti precedenti con le stesse maschere, aperture e larghezze PSF. Per ogni combinazione verifica i 16 vertici di perturbazione ±2% delle quattro bande, con guadagni comuni o opposti tra le due visite. Un controllo comune del +2% riproduce la risposta lineare attesa.

Nei 2.240 scenari i segni delle due visite restano quelli del confronto nominale della stessa geometria. Entro 3″ il contrasto resta negativo. Entro 5″ il contrasto resta positivo sul campo completo e negativo quando si esclude il settore x+y−. La differenza fra visite nel campo completo può cambiare segno già negli scenari considerati, con intervalli campionati da −1,46 a +3,45 × 10⁻¹⁶ a 3″ e da −3,69 a +2,55 × 10⁻¹⁶ a 5″. Gli intervalli descrivono gli scenari discreti calcolati. Restano aperti la PSF empirica, le incertezze reali di guadagno e il flusso fisico calibrato.

Per riprodurre, passare a verifica.py una nuova directory di uscita, il runtime Astropy/NumPy, la directory SciPy e la radice dell'archivio fisico. Nessuna prova nativa eseguita.