# BKL-046 · Aggancio astrometrico del Tripletto del Leone a Gaia

Il catalogo Gaia DR3 Lite di GAVO ha restituito 565 stelle con moti propri e G inferiore a 13,5 entro 1,8° da M66. Si applicano i moti propri all'epoca delle pose e si riusa il motore astrometrico di M51. Sono cambiati il catalogo, il centro della proiezione e le impronte del protocollo. Le regioni usate per stimare la geometria sono distinte da quelle usate per verificarla. [M66 in SIMBAD](https://simbad.u-strasbg.fr/simbad/sim-id?Ident=NGC+3627) · [Gaia DR3 Lite di GAVO](https://reg.g-vo.org/__system__/dc_tables/show/tableinfo/gaia.dr3lite)

Le singole pose verificano 63, 60 e 61 identità Gaia, con P90 astrometrico di 0,85, 0,79 e 0,94 pixel nativi. Le identità comuni di verifica in tutte e tre le pose sono 53.

| Confronto con la prima posa | Identità di verifica comuni | P90 traslazione (pixel) | P90 similarità (pixel) |
| --- | ---: | ---: | ---: |
| Seconda | 57 | 4,95 | 0,62 |
| Terza | 55 | 9,96 | 0,77 |

Il campo fornisce un secondo campione associato a Gaia per misurare il trasferimento cromatico da M51. Il residuo della similarità resta sopra 0,30 pixel. Restano aperti la verifica fotometrica, la qualificazione subpixel e il collaudo nativo. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output`. Verifica i RAW, il VOTable, il motore e il protocollo mediante SHA-256. Il rapporto conserva i centroidi e i ruoli astrometrici per l'analisi di trasferimento.
