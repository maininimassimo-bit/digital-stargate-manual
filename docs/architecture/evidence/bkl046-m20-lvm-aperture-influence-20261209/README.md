# BKL-046 M20 — Influenza delle singole aperture sul confronto LVM/VPHAS+

La prova ricostruisce le 53 aperture di supporto completo dell'esposizione LVM 15922, verifica le quattro impronte degli input e riproduce i risultati dei due quadranti precedentemente valutabili. Per ciascun quadrante ricalcola la riduzione di RMSE rispetto al modello che usa r e i, eliminando a turno una sola apertura dall'addestramento o dalla verifica.

Con la somma diretta delle tre righe LVM il guadagno resta positivo in ogni omissione. Nel quadrante nord-ovest varia dal 21,8% al 58,2% omettendo una posizione di addestramento e dal 38,5% al 91,5% omettendone una di verifica, rispetto al 50,8% sul campione intero. Nel nord-est gli intervalli sono 53,8–91,7% e 66,3–67,3%, rispetto al 66,8%. La somma DAP conserva lo stesso segno. Due esecuzioni hanno restituito il medesimo JSON.

Gli intervalli misurano la sensibilità in questa coorte, non l'incertezza statistica o la trasferibilità a esposizioni indipendenti. Due quadranti non sono valutabili. Restano aperte la calibrazione fotometrica assoluta, le prove native e la chiusura scientifica.

Replicare con Python 3.12 e NumPy 2.3.5 passando a verifica.py la radice degli archivi BKL-046.
