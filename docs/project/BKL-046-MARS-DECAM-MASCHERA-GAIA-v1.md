# BKL-046 · MARS · Sensibilità della ripetibilità DECam alla maschera Gaia

Si parte dagli stessi campioni SCI comuni e dallo stesso zeropoint del confronto DECam precedente. Si escludono le posizioni entro 3, 6 o 12 arcsec da una sorgente Gaia DR3 con G ≤ 19,5 alla data di almeno una delle due pose. Si applica il moto proprio lineare quando sono disponibili entrambe le componenti. Si omettono parallasse e velocità radiale. I coni da 0,46° contengono 3.306 sorgenti per Orion e 53.306 per M20. I VOTable provenienti da Gaia@AIP e dall'ARI sono conservati con query e impronte. Le risposte troncate sono state escluse.

| Campo | Raggio | Campione mantenuto | Errore di forma centrato |
| --- | ---: | ---: | ---: |
| Orion | senza maschera | 40.436 | 9,33% |
| Orion | 3 / 6 / 12 arcsec | 40.109 / 39.152 / 35.527 | 9,37% / 9,31% / 9,49% |
| M20 | senza maschera | 42.751 | 7,37% |
| M20 | 3 / 6 / 12 arcsec | 36.996 / 23.944 / 5.431 | 7,40% / 6,97% / 6,07% |

In Orion la metrica cambia di poco. In M20 il raggio maggiore riduce la metrica su un campione pari al 12,7% del supporto iniziale. La differenza mediana passa da −57,79 a −72,87 unità strumentali e la scala robusta da 35,72 a 42,03. L'esclusione cambia anche la distribuzione spaziale del campione. Questi risultati non isolano la causa dello scarto e non misurano il flusso assoluto del diffuso. Restano da verificare la PSF, le ali stellari oltre i raggi adottati e la calibrazione indipendente.

Nessun avvio PixInsight. Dati Gaia DR3, ESA/Gaia/DPAC, via [Gaia@AIP](https://gaia.aip.de/tap/) e [ARI](https://gaia.ari.uni-heidelberg.de/tap.html). Immagini NSF NOIRLab Astro Data Archive.

Il ricalcolo ha riprodotto il rapporto byte per byte.

SHA-256 archivio H 2d4da4e4ca71984079b01db8cee26f29ee69a037c57d9ea62f1b3415c898f819.
SHA-256 riscontro bdf328cd50c4830973f628bdad55a09923ab68800bd60d27c58d8e5c410e91c2.
