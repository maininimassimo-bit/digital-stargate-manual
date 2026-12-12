# BKL-046 — Bande strette Gaia XP e STIS NGSL

La prova v660 confronta nove spettri Gaia XP DR3 con gli stessi riferimenti osservativi HST STIS NGSL già verificati in v575. Il piano fissa le finestre prima dell'esecuzione. Si integra il flusso su ciascuna griglia nativa con trasmissione rettangolare e peso proporzionale alla lunghezza d'onda. Nessuna rinormalizzazione è stata adattata ai dati. Il codice ha riprodotto tutti i 54 residui di banda larga v575 entro 4,20 × 10⁻¹⁶ prima di accettare il risultato.

| Osservabile | Mediana e massimo dello scarto assoluto a 3 nm | Mediana e massimo dello scarto assoluto a 9 nm |
| --- | ---: | ---: |
| 500,7 nm | 1,43% / 33,04% | 0,76% / 18,64% |
| 656,3 nm | 5,00% / 18,18% | 0,84% / 10,94% |
| 672,4 nm | 1,48% / 7,44% | 0,82% / 8,61% |
| Rapporto 500,7 / 656,3 nm | 2,62% / 43,47% | 1,74% / 33,22% |
| Rapporto 672,4 / 656,3 nm | 3,84% / 17,31% | 0,33% / 2,89% |

Il massimo sul rapporto 500,7 / 656,3 nm a 3 nm riguarda HD123657. La sensibilità alla larghezza è descrittiva. I dati provengono da osservazioni distinte e l'indipendenza della calibrazione resta da dimostrare. Le finestre rettangolari non rappresentano le curve dello strumento e la risoluzione STIS non è stata degradata a quella effettiva di Gaia. Le incertezze Gaia sono formali e la covarianza incrociata BP–RP resta ignota. La prova non motiva un criterio di accettazione o un uso nativo in PixInsight.

Il riscontro conserva tutti i 54 residui di finestra e i 36 rapporti, senza escludere sorgenti. Due esecuzioni hanno prodotto lo stesso JSON. Il verificatore usa gli ingressi v573 e v575, l'ambiente GaiaXPy 2.2.0 fissato in v571 e l'integratore di v659. I FITS STIS e le righe originali Gaia rimangono nello storage di progetto.