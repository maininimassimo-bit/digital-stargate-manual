# BKL-046 | Ripetibilità sulle pose J-PLUS DR2 del coadd 62598

Sei pose ridotte CEFCA del campo J-PLUS-00579, 30 dicembre 2019, tre in J0378 e tre in J0395. Gli ID e le impronte dei FITS sono in `acquisizione.json`. Le coordinate ICRS delle due sorgenti 567 e 626 provengono dal riscontro J-PLUS DR2 precedente. I FITS originali sono archiviati sullo storage fisico H. Una seconda lettura HTTPS, con richiesta senza cache, ha restituito dimensione e SHA-256 identici per tutti i sei file.

## Integrità e maschere

Il valore delle carte CHECKSUM e DATASUM della tabella compressa IMAGE coincide con l'inventario TAP, ma la verifica sulle tabelle compresse fallisce per entrambe le carte su tutte le sei pose. Al contrario, BACKGROUND_MODEL e MASK_MODEL superano entrambe le verifiche. PRIMARY e MASKED_PIXELS non hanno queste carte. CHECKSUM/DATASUM di IMAGE duplicano ZHECKSUM/ZDATASUM. Il riscontro HTTPS identifica i file distribuiti e lascia aperta la causa della difformità FITS.

I pixel con esattamente il valore 64 in MASKED_PIXELS e zero in MASK_MODEL sono ammessi condizionatamente nella fotometria. In tutte le aperture questi pixel rappresentano dal 17,5% al 90,9% dell'area. Applicando il criterio più conservativo, le porzioni escluse comprendono il nucleo delle sorgenti. Gli anelli di cielo e le aperture di controllo usano solo pixel senza bit impostati e con MASK_MODEL diverso da zero. La semantica ufficiale del bit 64 resta da confermare.

## Fotometria differenziale esplorativa

Aperture centrate alle coordinate di catalogo via WCS, integrazione 8×8 per pixel e stima del cielo in un anello da 6 a 9 secondi d'arco. Il colore è la differenza, J0378 meno J0395, delle magnitudini differenziali 626 meno 567. Le coppie sono ordinate per orario in ciascuna banda.

| Raggio | Tre coppie, mag | Deviazione standard campionaria, mag | Coadd, mag |
| --- | --- | ---: | ---: |
| 1,50″ | +0,243 / +0,110 / +0,299 | 0,097 | +0,204 |
| 2,25″ | +0,338 / −0,001 / +0,393 | 0,213 | +0,231 |
| 3,00″ | +0,423 / +0,099 / +0,397 | 0,180 | +0,276 |

La variante che sottrae BACKGROUND_MODEL prima della correzione locale cambia ciascuna coppia di meno di 0,0002 mag. Le nove combinazioni incrociate documentano la sensibilità all'abbinamento delle pose e riutilizzano gli stessi sei FITS. Le pose alimentano il coadd e appartengono alla stessa notte. La dispersione limita il confronto tra il valore sintetico con tutti i campioni XP (+0,245 mag) e quello con i campioni negativi azzerati (+0,090 mag). La verifica resta esplorativa e nessun criterio di chiusura scientifica è promosso.

## Riproduzione

Eseguire `fotometria.py <directory-runtime-astropy> <directory-FITS-e-manifest>` con Python 3.12 e Astropy 7.2.0. Il programma verifica l'identità di ciascun FITS prima di misurarlo. `ricontrolla-sorgente.py <manifest>` rilegge gli stessi URL senza salvare un'altra copia. PixInsight e il coordinatore sono esclusi da questo insieme di misure offline.

Fonte primaria [Servizi VO CEFCA J-PLUS DR2](https://archive.cefca.es/catalogues/jplus-dr2/vo_services.html).
