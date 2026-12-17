# BKL-046 · ZTF M20, sensibilità alla larghezza gaussiana della PSF

Il test parte dalle 28 coppie del piano congelato. Usa il seeing nel FITS e una PSF gaussiana circolare come approssimazione. Ogni coppia ha due scenari, larghezza nominale della visita peggiore e la stessa aumentata del 10%. La convoluzione resta sulla griglia nativa. Ogni campione richiede dati validi per l'intero stencil, con le maschere originali. Il confronto prima e dopo usa esattamente il supporto sopravvissuto in entrambe le immagini. [Protocollo](protocollo.json) · [Piano e FITS](../bkl046-ztf-m20-complete-frozen-cohort-20261208/README.md) · [Unità e prodotti ZTF](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/dr06/src/dr06.html#caveats)

| Larghezza obiettivo | Gruppo | Coppie che superano le soglie | Stencil con più di un peso | Mediana prima sullo stesso supporto (DN) | Mediana dopo (DN) | Massima variazione assoluta di coppia (DN) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Pari alla visita peggiore | Luna alta | 21 / 21 | 9 | +873,05 | +873,35 | 0,41 |
| Pari alla visita peggiore | Controlli | 7 / 7 | 3 | −9,46 | −9,46 | 0,89 |
| 10% oltre la visita peggiore | Luna alta | 15 / 21 | 15 | +904,71 | +905,07 | 0,87 |
| 10% oltre la visita peggiore | Controlli | 4 / 7 | 4 | −12,95 | −12,97 | 0,32 |

Tutte le coppie lunari ammissibili conservano il segno positivo. Nel primo scenario, gli stencil di un solo pixel sono dovuti a differenze di larghezza troppo piccole rispetto al campionamento discreto. Nel secondo scenario la convoluzione è attiva per ogni coppia ammissibile, ma si perdono sei coppie lunari e tre controlli per il supporto. Per interpretare le mediane occorre quindi tenere separati il cambio di supporto e la convoluzione. La prova misura la sensibilità del fondo locale alla larghezza di un nucleo gaussiano. Ali, anisotropia e variazione spaziale della PSF richiedono un controllo empirico. [Riscontro](riscontro.json)

Il caso a larghezza nulla riproduce esattamente il campionatore originale in tutte le visite. Sono state rilette e verificate le impronte di tutti i 112 FITS. Due esecuzioni hanno prodotto lo stesso file. Per riprodurre, passare al generatore questa directory, gli ingressi del piano completo, il campionatore locale 2019 e un nuovo percorso di uscita. Nessuna prova nativa o chiusura scientifica.