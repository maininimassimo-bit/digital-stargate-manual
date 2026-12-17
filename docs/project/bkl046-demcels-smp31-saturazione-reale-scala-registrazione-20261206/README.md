# BKL-046 · SMP31 · Scala e registrazione nelle pose realmente sature

Si confrontano le quattro combinazioni della scala fotometrica
stellare, stimata a raggio di 2,5″ o di 3,5″, e della correzione
astrometrica stellare della posa da 30 s. Le 17 coppie ammesse delle
otto pose realmente sature restano fisse. Si mantengono il riempimento
dei soli pixel con DQ3 o DQ4, la PSF, il supporto comune e la posa
separata da 590,7106 s con la sua calibrazione già stabilita.
Il recupero con scala da 2,5″ e con correzione riproduce le 51
misure pubblicate alle tre aperture.

| Scala / correzione | Entro ±5% integrato, apertura 2,5″ | Entro ±5% integrato e in ogni quadrante | Residuo assoluto mediano |
| --- | ---: | ---: | ---: |
| 2,5″, assente | 15/17 | 4/17 | 12,51% |
| 2,5″, presente | 14/17 | 6/17 | 12,04% |
| 3,5″, assente | 9/17 | 4/17 | 13,85% |
| 3,5″, presente | 9/17 | 4/17 | 12,99% |

A scala 2,5″ la correzione riduce il residuo assoluto in 16/17
coppie a raggio di misura 2,5″. Nessuna combinazione raggiunge il 5%
sul residuo assoluto dei pixel a 1,5″, 2,5″ o 3,5″. La scala da 2,5″
con correzione era la configurazione di riferimento del confronto e ha il maggior numero di casi entro 5% sul totale e in
tutti i quadranti a 2,5″. Si conservano i risultati delle altre
configurazioni, inclusa la variante senza correzione che passa in un
caso in più per il solo flusso integrato.

Resta una sola posa lunga di confronto. L'esperimento valuta la
sensibilità agli ingressi osservati e non produce una verità coeva
per la struttura delle pose sature o un bilancio d'incertezza.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
ac4f7e57d132febe06d09f9d6893d603cb3eac27c73b6655b7a1fd206bcb26ce.
