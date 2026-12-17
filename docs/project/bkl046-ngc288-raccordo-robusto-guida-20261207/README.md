# BKL-046 · Scelta del raccordo robusta ai residui Gaia

La regola sceglie il raccordo più largo che varia il flusso della posa lunga di al massimo il 2% su tutti i vettori della famiglia in esame. Usa solo posa lunga e guida. Il riferimento breve entra in seguito e il confronto tra metodi usa lo stesso supporto. In assenza di raccordi ammissibili si usa la somma diretta.

| Vettori | Casi verificati | Entro 5% per tutti, somma diretta | Scelta nominale | Scelta robusta |
| --- | ---: | ---: | ---: | ---: |
| Mediane dei tasselli | 40 | 36 | 34 | 34 |
| Residui direzionali delle ancore | 30 | 26 | 22 | 24 |

Nel gruppo direzionale la strategia robusta preferisce la somma diretta in 18 casi su 30. La mediana del massimo residuo al bordo è 352,3 e−/s, rispetto a 250,7 e−/s con la scelta nominale e 399,2 e−/s con la somma diretta. Il controllo mostra il compromesso tra accuratezza fotometrica e continuità del bordo nello stesso campo. Il criterio SATURATION_BLEND/4 resta aperto.

Eseguire `verifica.py` con la radice dei pacchetti ACS, `protocollo.json` e un nuovo rapporto. Gli ingressi includono il fascicolo del commit `01d3daa8ad40e11eba7f8c88d67d43d9beadc98e`. Le repliche sono identiche.