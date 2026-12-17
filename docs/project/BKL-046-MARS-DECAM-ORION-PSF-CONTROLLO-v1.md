# BKL-046 · MARS · Controllo sulla PSF della coppia Orion

La larghezza del filtro gaussiano aggiunto alla seconda posa, 0,726″, è stimata su 116 stelle. Le altre 119 sono riservate alla verifica. I pixel SCI mascherati o non finiti sono esclusi. Ai bordi e nelle lacune la convoluzione è ammessa solo con almeno il 95% del peso del filtro. Il confronto usa le stesse posizioni campionate prima e dopo.

| Misura | Prima | Dopo |
| --- | ---: | ---: |
| Differenza mediana appaiata della FWHM stellare | −0,131″ | +0,049″ |
| Errore di forma centrato sulle 40.122 posizioni comuni | 9,323% | 9,321% |
| Errore di forma dopo esclusione Gaia di 6″, 38.853 posizioni | 9,326% | 9,315% |

È stato possibile ricalcolare la PSF per 117 delle 119 stelle di verifica. Nei due casi esclusi mancava il supporto nel nucleo o nel fondo locale. Lo scarto mediano del nucleo si riduce in valore assoluto, con inversione di segno. Restano 314 posizioni escluse dal confronto per supporto insufficiente. La metrica di forma resta circa al 9,3% anche allontanandosi dalle stelle catalogate. Il filtro gaussiano è un controllo sulla larghezza del nucleo. Ali della PSF, calibrazione assoluta e trasporto tra strumenti restano da qualificare.

Nessun avvio PixInsight e nessuna chiusura scientifica. Dati Gaia DR3, ESA/Gaia/DPAC, via Gaia@AIP. Immagini NSF NOIRLab Astro Data Archive.

Il ricalcolo ha riprodotto il rapporto byte per byte.

SHA-256 archivio H 620ff191c61cb5a9e5b53632a187c824fe9a6f84480027982d29528d958ffbaa.
SHA-256 riscontro 4f950e400c0bdb605f4665c74b7443ee45e5bdeae1c81fc596b92e86d022b306.
