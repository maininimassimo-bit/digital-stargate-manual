# BKL-046 — Controllo empirico della covarianza su flat e dark brevi M8/M20

Il replay riproduce il rapporto di varianza delle pose di calibrazione. Su finestre Bayer disgiunte applica quattro fasi bilineari e misura la dispersione delle aperture compensate. Le 51 combinazioni coppia-riquadro di verifica per condizione sono escluse dalla stima della correlazione. La previsione usa in tutti i metodi le varianze misurate sui dati di verifica.

| Metodo | Mediana del P90 dell'errore relativo nelle 48 condizioni frazionarie |
| --- | ---: |
| Varianza dei pixel ricampionati sommata senza covarianza | 31,32% |
| Varianze d'ingresso indipendenti propagate attraverso il ricampionamento | 14,25% |
| Correlazione d'ingresso stimata su altre coppie e altri riquadri | 14,15% |

In tutte le 48 condizioni frazionarie, i due metodi che tengono conto dei pixel d'ingresso condivisi riducono il P90 rispetto alla diagonale in uscita. La correlazione empirica migliora la propagazione con ingressi indipendenti in 22 condizioni su 48. Il suo vantaggio aggiuntivo varia per condizione e non è dimostrato in modo uniforme.

Le finestre provengono da flat e dark brevi già acquisiti, con fasi numeriche fissate. Il risultato riguarda la dispersione sui dati di calibrazione e usa stime di varianza nei dati di verifica. Non misura il rumore UVIS o la prestazione di PixInsight. Zero chiusure scientifiche.
