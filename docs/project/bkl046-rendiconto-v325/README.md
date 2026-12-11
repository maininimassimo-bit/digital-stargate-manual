# BKL-046 · Conoscenza e rendiconto v325

La v325 integra le prove NGC 288 e NGC 104 sulla ricomposizione dei nuclei saturi, la distribuzione dei residui Gaia, il replay con gli scostamenti misurati e la scelta del raccordo senza il riferimento breve. Il consolidatore confronta identità, numero di vettori e supporto comune per ogni caso valutato in entrambi i replay NGC 288.

A parità di supporto, il raccordo riduce il residuo al bordo ma può aumentare l’errore fotometrico. Nel test NGC 104, la perturbazione di mezzo pixel rende insufficiente il supporto di tutte le quattro configurazioni originariamente misurabili. SATURATION_BLEND/4 resta aperto. Il rendiconto conserva 25 assi scientifici e 19 criteri finali aperti.

Per riprodurre, salvare gli oggetti di `fonti.json` in `fonti/<chiave>.json` e avviare `consolida.py` con la directory del fascicolo e un nuovo percorso di uscita. L’archivio locale conserva anche gli ingressi verificati.