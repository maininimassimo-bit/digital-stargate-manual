# Copertura ZTF, VPHAS+ e SHASSA nel campo M8

Sei coppie FITS ZTF r, campo 282, CCD 7, quadrante 2, sono state verificate contro i metadati IRSA. Il rapporto conserva le impronte delle coppie, gli offset interi delle maschere, gli scarti WCS e il numero di stelle accettate. Le regioni senza maschera sono escluse. Astropy ha segnalato una scheda non convenzionale PDAY. Il controllo di identità usa ORIGNAME, filtro e OBSJD.

La PSF è misurata sui momenti in stelle isolate per quanto verificabile dal catalogo pilota Gaia DR3, con moto proprio applicato. L'ammissione richiede almeno 40 misure stellari per visita. Tre notti del 2018 soddisfano la soglia (57, 58 e 56 stelle). Le tre del 2019 ne hanno rispettivamente 34, 32 e 35 e restano escluse secondo lo stesso criterio. La copertura stellare dipende dall'estensione del ritaglio e del catalogo. Diverse altre richieste IRSA hanno restituito HTTP 503.

A 4 secondi d'arco nominali, il campionamento richiede centro DQ valido, almeno il 95% della massa del kernel e deviazione fino al 5% su sei modi di prova. Nei tre filtri VPHAS+ richiede qualità almeno 90 e nella cella almeno 20 campioni comuni. Il 2018 conserva 318 celle e 7 302 campioni con almeno una notte (165 e 176 pixel SHASSA nei campi 119 e 153). Con almeno due notti conserva 247 celle e 5 563 campioni (141 e 140 pixel SHASSA). L'intersezione fra i due anni è ancora assente con queste visite. Il confronto fotometrico indipendente M8 resta da eseguire.

La seconda esecuzione sui medesimi byte ha prodotto un JSON identico alla prima. Il rapporto presenta copertura effettiva delle maschere e una PSF nominale. L'esecuzione riguarda dati d'archivio e non ha richiesto PixInsight.

- [API IRSA ZTF e prodotti FITS](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html)
