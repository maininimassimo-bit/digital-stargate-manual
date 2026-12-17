# BKL-046 MARS · Fotometria appaiata sullo stesso supporto

Il banco usa le 566 stelle già abbinate nelle pose originali ZTF Orion e M20. Conserva gli stessi centri di apertura, rifiuta i pixel stellari non idonei in una delle due copie e usa nell'anello di fondo soltanto i pixel finiti con DQ zero in entrambe. Il supporto minimo del banco è il 75% dell'anello, come nel protocollo candidato. I secondi fotogrammi sono costruiti dai pixel originali e simulano un guadagno, uno scostamento additivo o una variazione della maschera.

| Verifica a raggio 7 px | Orion | M20 |
| --- | ---: | ---: |
| Stelle che mantengono supporto dopo la modifica simulata della maschera | 203 | 291 |
| P90 della variazione apparente usando separatamente i due anelli, con soli cambi di maschera | 0,597% | 2,854% |
| Massima variazione apparente con anelli separati, con soli cambi di maschera | 0,823% | 8,036% |
| Variazione appaiata sul supporto comune, con soli cambi di maschera | 0% | 0% |

Il banco ha escluso deliberatamente il 12% dei pixel validi più luminosi nell'anello trattato per esercitare un caso sensibile alla selezione. Con un guadagno introdotto del 2% e un livello additivo di 25 DN, il confronto appaiato ha recuperato il guadagno entro 1,8 × 10⁻¹⁵ in frazione a raggio 7 pixel anche dopo la modifica della maschera. In tutti i 566 casi il verificatore ha respinto la prova con supporto insufficiente e la prova con apertura stellare incompleta.

Due esecuzioni hanno prodotto lo stesso riscontro. Il test misura il comportamento numerico della regola appaiata sotto modifiche note. La provenienza dei prodotti nativi, la loro registrazione effettiva, la scala congelata, le tolleranze scientifiche e l'ammissione R4 richiedono le rispettive verifiche sul soggetto operativo.
