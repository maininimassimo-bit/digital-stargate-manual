# BKL-046 · Effetto delle revisioni filtro e QE con il throughput totale WFC3/UVIS

Il calcolo precedente usava solo filtro e QE. Questa prova usa le sei curve di throughput totale pubblicate da STScI, due chip e tre filtri, per la data di riferimento del 26 giugno 2009. Mantiene i tre spettri CALSPEC e l’intervallo comune da 2.000 a 10.900 Å. Per simulare separatamente le revisioni storiche, ciascuna curva di sistema resta fissa e viene moltiplicata per il rapporto fra le rispettive tabelle 002 e 003. Il rapporto fornisce una perturbazione controllata della risposta pubblicata e non ricostruisce il throughput assoluto della configurazione storica. [Curve di sistema STScI](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs) · [Spettri CALSPEC](https://www.stsci.edu/hst/instrumentation/reference-data-for-calibration-and-tools/astronomical-catalogs/calspec)

| Colore | Solo revisione filtro | Solo revisione QE | Entrambe |
| --- | ---: | ---: | ---: |
| F438W−F606W | +0,766 mmag | da −34,370 a −32,907 mmag | da −33,604 a −32,141 mmag |
| F438W−F814W | +20,378 mmag | da −31,071 a −29,793 mmag | da −10,693 a −9,415 mmag |
| F606W−F814W | +19,612 mmag | da +1,922 a +4,554 mmag | da +21,534 a +24,167 mmag |

Il massimo scarto assoluto rispetto al calcolo precedente è 0,173 mmag per la revisione QE e meno di 0,000001 mmag per la revisione solo filtro. I denominatori storici non escludono peso fotonico nominale nel dominio integrato. Gli ordini di quadratura 8 e 16 concordano entro 4,45 × 10⁻¹⁶ nei rapporti e le due esecuzioni producono gli stessi byte. [Protocollo](protocollo.json) · [Risultati per spettro e chip](riscontro.json)

L’effetto della pesatura spettrale entro questo dominio è quantificato per tre spettri fissi. Il test non misura la deriva in volo, l’incertezza dei throughput o l’accordo fotometrico su sorgenti indipendenti. L’asse FILTER_COLOR/2 resta aperto.
