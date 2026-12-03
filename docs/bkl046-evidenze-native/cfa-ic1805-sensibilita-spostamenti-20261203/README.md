# BKL-046 · IC 1805, sensibilità ai residui di registrazione

Il replay conserva gli stessi 1.066 ingressi stellari, le stesse calibrazioni, metà temporali, aperture raw e larghezze dei kernel. Per ogni ingresso prova lo spostamento nominale e due spostamenti aggiuntivi opposti, ciascuno pari a metà della differenza G1/G2 osservata sulla stella. L’ampiezza aggiunta ha P90 0,133 pixel e massimo 0,150 pixel. Il differenziale guida una prova di sensibilità e non identifica l’errore geometrico vero o una distribuzione di incertezza.

Tutti e tre gli stack selezionati mantengono lo stesso numero di finestre utilizzabili per parità. Sulle 199–200 finestre comuni e sulle 31 aperture stellari comuni, il massimo cambiamento nel rapporto fra le dispersioni del bilineare e dei depositi filtrati è 0,0214. Il confronto cambia direzione una volta su otto per ciascun deposito nel nucleo 5 × 5. Nel nucleo 3 × 3 la direzione resta uguale in tutti gli otto casi per ciascun deposito.

Nel caso più sensibile, il P90 dello scarto di flusso tra kernel cambia di 0,582 punti percentuali, e il P90 dello scarto di raggio RMS cambia al massimo di 0,227 punti percentuali. Le posizioni alterate agiscono sulla ricostruzione delle stesse aperture già estratte. La prova non include una nuova localizzazione della stella, l’errore comune alle parità o uno spostamento oltre il dominio del taglio.

La baseline originale coincide e due esecuzioni hanno prodotto lo stesso nuovo rapporto. Per riprodurre usare verifica.py con gli stessi argomenti del replay precedente, mantenendo il rapporto delle due parità e cambiando il percorso di output. La calibrazione resta provvisoria. Nessuna prova nativa è stata avviata. [Replay a numero di pose confrontabile](../cfa-ic1805-replay-parita-20261203/README.md)
