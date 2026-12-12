# NGC 1850, proiezione dei profili H-beta MUSE nella banda HST F487N

La risposta e la tabella completa del sistema HST/WFC3 UVIS2 F487N all'epoca di riferimento STScI del 26 giugno 2009, estratta da UVIS.zip. Il FITS della risposta e fissato per SHA-256 4d70386091ff85199ac81a2b75f76d59a9093f4fafcb210cb59b6c2b5b385789. La tabella usa lunghezze d'onda nel vuoto; i centri spettrali MUSE AWAV sono convertiti con l'indice dell'aria standard. L'integrale pesa il profilo normalizzato per la risposta fotonica e ammette tre pendenze di continuo e tre scarti residui di lunghezza d'onda. Dove manca il profilo si assume continuo senza righe. [Throughput totale STScI](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs) ? [Convenzione in vuoto](https://hst-docs.stsci.edu/wfc3ihb/appendix-a-wfc3-filter-throughputs/a-2-throughputs-and-signal-to-noise-ratio-data) ? [Indice di rifrazione NIST](https://emtoolbox.nist.gov/wavelength/EquationA22.asp)

Nei due prodotti MUSE temporalmente disgiunti, il profilo completo di 617 proietta un contrasto tra -9,49% e -9,05%. Il tratto spettrale usato contiene da 98,28% a 98,98% del peso fotonico per queste ipotesi. La proiezione limitata a 4848?4882 Angstrom da -9,49% a -8,88%. Il combinato e riportato come controllo separato e sovrapposto alle epoche.

| Confronto diagnostico | Contrasto HST | HST meno proiezione MUSE, profilo completo |
| --- | ---: | ---: |
| HST raggio 5 px, MUSE raggio 2 px | -14,88% | -5,83 a -5,62 punti percentuali |
| HST raggio 8 px, MUSE raggio 3 px | -10,78% | -1,66 a -1,29 punti percentuali |

Nel caso nominale, il residuo HST a 5 px di 617 e piu negativo di quelli dei quattro o sei controlli abbinabili nelle due visite. A 8 px il residuo di 617 ricade nell'intervallo dei tre controlli abbinabili in ciascuna visita. Le aperture hanno scale fisiche diverse, le PSF e le date non coincidono, e il modello confronta due misure di continuo diverse. Il calcolo non attribuisce il residuo a una variazione della sorgente o a un singolo contributo e non qualifica un flusso di emissione.

Due esecuzioni hanno prodotto lo stesso SHA-256 815578e71f42a59bde84113e3c4edcd3c4ccfb9bdf6eec9ccf3af1c4f58336c6. Usare il FITS UVIS2 esterno con il pin indicato, NumPy 2.3.5 e Astropy 7.2.0.

    python -B proietta.py DIRECTORY_FILTRO PROFILI_MUSE CORREZIONI_HST CONTROLLI_HST nuovo-riscontro.json
