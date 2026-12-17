# BKL-046 · Conoscenza e rendiconto v323

La v323 integra la verifica della covarianza per blocchi in 30 Doradus, il trasferimento verso NGC 1850 e il confronto con la stima locale. Il consolidatore verifica tutte le 426 corrispondenze tra quest’ultima prova e il trasferimento, preserva i 50 casi esclusi e conserva i risultati separati per prodotto.

Per le aperture 5×5 la stima locale ha raggiunto la soglia alla mediana in ciascuno dei tre prodotti NGC 1850. Il 90º percentile resta sopra soglia in tutti e tre. La prova riguarda residui di continuo e l’asse NOISE_FLUX/3 resta aperto. Il rendiconto mantiene 25 assi scientifici e 19 criteri finali aperti.

Per riprodurre, salvare ciascun oggetto GitHub di `fonti.json` in `fonti/<chiave>.json`, poi eseguire `consolida.py` con la directory del fascicolo e una nuova directory di uscita. L’archivio locale conserva anche gli ingressi verificati.