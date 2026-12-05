# BKL-046 · IC 1805 · Riferimenti a banda larga per MARS DR2

Questo aggiornamento documenta il criterio ancora aperto per il fondo diffuso. Le prove sono state eseguite offline su DSG‑Shared. Il controllo di produzione richiede un riferimento indipendente con copertura, risposta spettrale, maschere e trattamento del cielo verificati.

## CFHT e IGAPS

Tre pose CFHT R da 150 s non coprono il CCD pilota IGAPS di IC 1805. Nel campo ampio, 24 punti di una griglia da 33 × 33 sono geometricamente comuni alle tre pose CFHT e alle due visite IGAPS. Sedici punti passano i controlli a entrambe le aperture, da 2,5 e 5 arcsec. In questo sottoinsieme la similarità di forma tra le pose CFHT è 0,992–0,998, mentre fra strumenti è −0,297–0,121.

La griglia da 129 × 129 esclude i nodi della griglia originaria e produce 179 punti comuni validi. Dopo la sottrazione della mediana di ciascuna combinazione di CCD, la similarità CFHT–IGAPS è 0,041–0,302 a 2,5 arcsec e 0,084–0,206 a 5 arcsec. Il campionamento più fitto riusa le stesse immagini. La concordanza tra le pose CFHT varia con il campione e l’apertura. [Osservazioni CFH12K](https://doi.org/10.3847/1538-4365/aa6d76)

La curva misurata CFHT Mould R e i modelli INT r hanno pivot rispettivamente di 657,20 nm e 621,81–625,71 nm. Per un continuo piatto in Fλ con H‑alfa sintetico di larghezza equivalente 30 nm, il rapporto fra i modelli cambia da −0,40% a +0,56%. Il calcolo usa la trasmissione del filtro CFHT e due modelli INT, uno con QE rappresentativa. Restano da caratterizzare le risposte end-to-end e lo spettro del fondo nel sottocampo. [Misura CFHT](https://www.cfht.hawaii.edu/Instruments/Filters/curves/cfh7603.dat) · [Filtri INT/WFC](https://people.ast.cam.ac.uk/~mike/wfcsur/technical/filters/)

## Esposizioni ZTF r

L’indice pubblico ZTF DR2 contiene 240 esposizioni del campo 808 con il centro entro 0,65° da IC 1805. Un modello basato sui centri misurati di 239 quadranti lascia il centro del pilota scoperto anche aumentando il lato dei quadranti del 5%. Per il lato nominale, il modello indica copertura di 456 punti della griglia pilota su 1.089. La verifica esatta richiede le WCS delle singole esposizioni. [Note ZTF DR2](https://irsa.ipac.caltech.edu/data/ZTF/docs/releases/dr02/src/dr02.html)

Per il campo 1811 sono stati associati sei gruppi Zubercal agli identificativi di esposizione 57841593, 58145515, 100534479, 67828432, 66933856 e 68524886. Nelle 9.682 rilevazioni analizzate, sommando la correzione baricentrica al valore numerico MJD UTC di metà posa, lo scarto massimo è 5,7 ms. La specifica della colonna indica MJD TDB. La differenza di circa 69,18 s con la conversione UTC–TDB completa va verificata sulle intestazioni originali e vale per il Parquet esaminato. Il servizio IBE ha restituito HTTP 502 alla richiesta dei metadati dei sei identificativi. Restano da acquisire i file sciimg e mskimg e verificare la risposta alle scale diffuse. [Schema Zubercal](https://irsa.ipac.caltech.edu/data/ZTF/zubercal/overview.pdf) · [Storico IRSA](https://irsa.ipac.caltech.edu/data/ZTF/ztfpointhist/README)

## Evidenze locali

| Archivio | SHA-256 |
| --- | --- |
| BKL046-MARS-DR2-CFHT-IGAPS-CCD-v1.zip | `0a1003ea07277fc7c2fb185bb9c1cf69c162dc6a922b9672152d287e4d2bc916` |
| BKL046-MARS-DR2-CFHT-IGAPS-bande-v1.zip | `d97e0ceb9fd05a5ea88884d5257486cc1f118af66edb47e3173f270ef4a1f5a9` |
| BKL046-MARS-DR2-ZTF-geometria-808-v1.zip | `5d1203b5804deefd610a1f605f3c874de21c8f95c586164057991d39d0c992f8` |
| BKL046-MARS-DR2-ZTF-puntamenti-1811-v1.zip | `082875a74c22a86b4fa2e530276dd918cdb522b2fb56e2bec63582def735457d` |
| BKL046-MARS-DR2-ZTF-allineamento-righe-v1.zip | `0e514636d4b5943573634a9b23f97ab87109ba6cd806fe70fab0166b74e749a1` |

Verifica scientifica aperta. Zero chiusure scientifiche e zero avvii nativi in questo aggiornamento. Il rendiconto accompagna lo studio. La consegna integrale v571 e della conoscenza v1.146 ha un proprio perimetro di distribuzione.
