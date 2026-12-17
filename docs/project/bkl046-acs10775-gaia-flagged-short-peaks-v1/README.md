# BKL-046 — Controllo Gaia dei picchi brevi ACS10775 con DQ 4096

Il confronto usa Gaia DR3 acquisito tramite ARI, con moto proprio lineare propagato all'epoca del FLT. Il campione di calibrazione usa sorgenti isolate nel catalogo e aperture centrali senza flag incompatibili. I tasselli di verifica sono esclusi dall'adattamento affine. Il P90 dei residui di verifica è compreso tra 0,310 e 0,734 px sui quattro chip, sotto il limite fissato di 0,75 px.

| Campo | Picchi con corrispondenza Gaia univoca entro 2 px | Controlli con spostamento di 20 px |
|---|---:|---:|
| NGC6397 | 59/62 | 0/248 |
| NGC7078 | 299/430 | 1/1713 |

Le corrispondenze sono contate per posizione con DQ 4096. Richiedono che il secondo vicino Gaia sia distante almeno 4 px. I controlli sono traslazioni su quattro direzioni della stessa posizione, con esclusione del bordo. Condividono il campo e non sono un campione casuale indipendente.

Il confronto mostra che molti picchi respinti hanno una controparte astrometrica esterna. La coincidenza non esclude un raggio cosmico sovrapposto, non qualifica l'intensità del pixel per la fotometria e non cambia i criteri di ammissibilità. Serve ancora una misura breve indipendente per verificare il recupero del flusso. Nessuna esecuzione nativa o chiusura scientifica.

Il pacchetto su H: contiene le query, le risposte Gaia e il protocollo. Il dossier precedente fornisce i FLT e le posizioni, verificati per SHA-256. [Gaia DR3](https://doi.org/10.17876/gaia/dr.3/1) · [Servizio ARI](https://gaia.ari.uni-heidelberg.de/help.html) · [Provenienza dei flag](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/e3ff127167994bfdbcc38698496a5eaff1242d65/docs/project/bkl046-acs10775-raw-flt-flc-flag-lineage-v1)
