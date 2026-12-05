# BKL-046 — Trasferimento della ripetibilità fotometrica dal 2013 al 2003

Ho fissato il termine empirico di ripetibilità usando solo le quattro coppie del 2013. Il suo coefficiente vale 0,01900 in unità di flusso medio nella differenza divisa per radice di due. L'ho combinato con la varianza locale di fondo delle pose 2003 dopo la correzione di scala tra le pose. La scala è stata stimata su CCD diversi da quello di verifica, con almeno dodici stelle distribuite su almeno due CCD.

| Campo 2003 | Stelle | Entro due sigma con il solo fondo | Entro due sigma con il termine del 2013 |
|---|---:|---:|---:|
| 7192 | 115 | 11 | 109 (94,8%) |
| 0023 | 137 | 7 | 129 (94,2%) |
| 1636 | 160 | 7 | 154 (96,3%) |
| 2881 | 150 | 6 | 147 (98,0%) |

Rientrano 539 stelle su 562, pari al 95,9%. Il dato aggregato è descrittivo. Sono valutabili quattro coppie osservate in banda r con lo stesso strumento. Le durate delle pose differiscono fra le due epoche. La verifica conserva la calibrazione fotometrica locale e non consente di trasferire la scala fra campi. Il campo 0023 è valutabile per questo protocollo a quattro riquadri locali, mentre era rimasto fuori dalla precedente griglia comune che ne richiedeva dodici.

Il replay riproduce sei file byte per byte. Il file di conoscenza e il rendiconto v109 registrano l'esito. Restano da stabilire e verificare criteri a livello di coppia indipendente, ripetere la misura nativamente e conservare gli esiti completi. NOISE_FLUX/3 resta aperto. PixInsight è rimasto chiuso.

Dati della missione ESA Gaia elaborati da Gaia DPAC e distribuiti tramite Gaia@AIP. [Catalogo Gaia DR3](https://gaia.aip.de/metadata/gaiadr3/gaia_source/) · [Indice IGAPS](https://www.star.ucl.ac.uk/IGAPS/images/)