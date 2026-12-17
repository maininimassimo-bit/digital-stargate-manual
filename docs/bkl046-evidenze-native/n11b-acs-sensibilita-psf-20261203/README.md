# BKL-046 · Sensibilità di N11B alla PSF

Le otto immagini ACS sono convolute prima del ricampionamento, usando kernel gaussiani circolari calcolati in quadratura per tre FWHM obiettivo (0,15″, 0,20″, 0,30″). Si usano due basi per le FWHM iniziali: le mediane delle sorgenti accettate per immagine e le mediane delle due sorgenti comuni. Il calcolo mantiene la traslazione già congelata e usa gli stessi pixel validi in ogni scenario. Il controllo senza convoluzione riproduce il risultato allineato entro la tolleranza relativa di 1e-10.

| Raggio | Segno nel campo completo | Comportamento nelle esclusioni |
| --- | --- | --- |
| 3″ | Negativo in entrambe le visite in 6/6 configurazioni | Negativo in entrambe in tutte le 24 combinazioni |
| 5″ | Positivo in entrambe in 6/6 configurazioni | Negativo in entrambe escludendo x+y− in 6/6 configurazioni. Positivo nelle altre 18 |

A 5″, il contrasto nell'apertura completa passa da +1,149/+1,311 a +1,007/+0,780 × 10⁻¹⁵ alla risoluzione simulata di 0,30″ con le mediane per immagine. L'ampiezza varia con il modello, mentre la dipendenza dal settore permane. I risultati si riferiscono a kernel gaussiani circolari e alla geometria testata. Restano aperte la calibrazione del flusso e la validazione della PSF empirica.

Riproduzione con directory di uscita, runtime Astropy/NumPy, directory SciPy e radice dell'archivio fisico. Gli ingressi sono vincolati alle impronte dell'[allineamento](../n11b-acs-allineamento-visite-20261203/) e della [diagnostica PSF](../n11b-acs-diagnostica-psf-20261203/).
