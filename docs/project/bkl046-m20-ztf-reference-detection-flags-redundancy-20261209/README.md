# BKL-046 | Flag ZTF e posa ridondante per il riferimento M20

Il limite del 78,48% del banco precedente è riprodotto per lo screening a zero flag. L'header FITS e la documentazione ZTF identificano i bit 1 e 11 come marcatori di sorgente. Questo controllo conserva i pixel finiti con quei soli marcatori, separandoli dai flag strumentali e dai bit riservati. Riporta anche la convenzione IPAC 6141. Le due politiche che conservano la sorgente danno lo stesso esito per la posa misurata. Una maschera di stelle per stimare il fondo rimane un controllo distinto. [Definizione dei bit ZTF](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=78) · [Controllo a zero flag](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/fdf37b9f3c15bf87ea93ecff1a5ed4588df08067)

| Reticolo | Lacune dopo separazione dei flag | Punti recuperati dalla posa del 19 maggio 2025 | Lacune residue |
| --- | ---: | ---: | ---: |
| FITS M20, 66.049 campioni | 105 | 83 | 22 |
| FITS con margine di 64 pixel, 66.049 campioni | 71 | 46 | 25 |

La posa e la maschera del 19 maggio sono state rileggibili e allineate su cinque punti WCS. Il recupero richiede quattro vicini scientifici finiti e senza flag strumentali. Gli altri tre quadranti iniziali restano valutati solo per geometria, quindi i conteggi sono limiti ottimistici. Sul margine esteso 23 lacune residue su 25 presentavano saturazione nella posa principale. I due candidati precedenti della graduatoria non sono stati scaricabili da IRSA.

Restano da verificare la copertura con tutte le maschere, il trattamento delle sorgenti sature, l'allineamento fotometrico e il fondo diffuso. Le due repliche di ciascun riscontro coincidono. Nessuna prova PixInsight.