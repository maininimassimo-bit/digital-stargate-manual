# BKL-046 · Copertura SkyMapper su sottocampi di Orion

Interrogazioni SIAP DR4 in banda r sul centro e su nove posizioni periferiche già fissate. Ogni richiesta usa un quadrato nominale di 0,05° e il filtro COVERS. Nelle tre zone periferiche già utilizzate con DECam:

| Zona | Epoca comune aggiuntiva da 100 s | Epoca comune aggiuntiva da 5 s |
| --- | --- | --- |
| [1,0] | Nessuna restituita | 20191105170223 |
| [1,2] | Nessuna restituita | 20191105170223 |
| [2,0] | 20161127150000 | 20191105170223 |

L'epoca 20161127150000 era già archiviata al centro (CCD 14). Il servizio ha restituito in [2,0] il CCD 13, che è stato scaricato con la relativa maschera. Per l'epoca del 2019 sono stati scaricati immagine e maschera al centro e nelle tre zone. Il JSON registra gli URL, le impronte e le dimensioni dei dieci file, che occupano complessivamente 2.105.280 byte. L'archivio operativo conserva anche i CSV originali.

I controlli verificano blocchi FITS, dimensioni, completezza dell'array primario, filtro ed epoca degli HDU scientifici. La copertura SIAP è geometrica. Il numero di pixel utilizzabili dopo il controllo WCS, le maschere e il taglio Gaia resta da misurare. I 5 s rimangono un controllo distinto dai 100 s. Nessuna prova nativa o chiusura scientifica.

[SkyMapper DR4 e accesso SIAP](https://skymapper.anu.edu.au/how-to-access/)

