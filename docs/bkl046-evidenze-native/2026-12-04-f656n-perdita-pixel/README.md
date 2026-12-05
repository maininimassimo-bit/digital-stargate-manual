# BKL-046 · Sensibilità del flusso F656N alla perdita di un pixel

Quattro esposizioni WFC3/UVIS2 di 30 Doradus già fissate nel protocollo v708 forniscono 117 sorgenti Gaia distinte per la valutazione. Per ciascuna coppia i profili gaussiani e Moffat sono stimati nel blocco 1; la perdita di un pixel alla volta è simulata solo nel blocco 2. Ogni misura riusa la centratura del ritaglio completo e ricalcola l'ampiezza del profilo sui soli pixel rimasti. L'incertezza della differenza appaiata include sia i pixel sorgente sia la covarianza dovuta al fondo stimato dallo stesso anello. Il riferimento è la stessa misura sul ritaglio completo.

Le due esecuzioni su DSG-Shared producono lo stesso JSON. Le 31.796 simulazioni contano ciascun modello ed esposizione; molte simulazioni riusano la stessa sorgente. Nessuna ampiezza risulta non positiva. Il P90 dello scostamento massimo per sorgente, espresso come variazione moltiplicativa ricavata dal valore assoluto del log-rapporto, ricade negli intervalli seguenti fra le quattro esposizioni.

| Informazione di profilo conservata | Gauss | Moffat |
| --- | ---: | ---: |
| Meno dell'80% | 11,0–15,3% | 6,9–11,4% |
| Dall'80% a meno del 95% | 6,0–8,6% | 3,3–4,5% |
| Almeno il 95% | 1,9–2,4% | 1,5–2,2% |

Il controllo con almeno il 95% di informazione conserva scostamenti misurabili anche in condizioni favorevoli. Quasi tutte le sorgenti hanno almeno una maschera oltre la fascia nominale di 1,96 sigma. Il conteggio considera molte maschere per sorgente e non è una stima della copertura al 95%. Prima di trasferire il metodo a NGC 6440 resta da verificare la centratura sui pixel realmente disponibili, la risposta a maschere multiple e la calibrazione fuori campione. Nessun campo NGC 6440 è stato usato qui. Nessuna soglia operativa è stata adottata e nessun criterio scientifico è stato chiuso.
