# BKL-046 · Ripetizione dei residui F656N in 30 Doradus v703

Diagnosi sulle 51 stelle di verifica comuni alle due coppie di visite v702. Si usano gli stessi flussi, varianze e zero point già misurati. Le coppie non condividono esposizioni. Le stelle, il campo e le possibili distorsioni locali sono condivisi.

| Diagnostica fra coppie | Valore |
| --- | ---: |
| Spearman dei residui log-flusso con segno | −0,115 |
| Spearman dei residui assoluti | +0,222 |
| Spearman degli assoluti standardizzati per ERR | +0,049 |
| Stelle con segno concorde | 22/51 |
| Esclusioni dall'intervallo diagonale, prima / seconda / entrambe | 25 / 20 / 10 |
| Esclusioni da ciascun intervallo scalare trasferito, prima / seconda / entrambe | 7 / 7 / 1 |

La sovrapposizione di 10 esclusioni diagonali è vicina a 9,8, riferimento descrittivo ottenuto dal prodotto delle frequenze marginali. Il riferimento non è un test d'indipendenza e qui non corrisponde a un valore p. Omettendo a fini di sensibilità le cinque stelle più estreme su almeno una coppia, lo Spearman con segno è −0,023. Si conserva comunque il risultato primario con tutte le 51 stelle.

Se si usa lo scarto di una coppia come correzione additiva per l'altra, la mediana dell'errore assoluto in log-flusso diventa 0,0543, rispetto a 0,0263 e 0,0384 delle coppie separate. Il controllo suggerisce di non riusare i due scarti come correzioni fisse per stella. La metà con ERR propagato più basso ha minori residui assoluti mediani, ma maggiore tasso di esclusione nominale in entrambe le coppie. La diagnosi non identifica il termine fisico responsabile, né separa variazioni di acquisizione, geometria e fondo.

Eseguire confronta-residui.py con la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy e SciPy. I risultati v700 e v702 sono fissati tramite SHA-256. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova nativa PixInsight e nessuna chiusura scientifica BKL-046. [Protocollo e risultati v702](../bkl046-f656n-verifica-visite-30dor-v702/README.md)
