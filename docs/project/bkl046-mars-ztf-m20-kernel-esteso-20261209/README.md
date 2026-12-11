# BKL-046 M20 ZTF · Diagnostica del kernel a cinque coefficienti

Sono state rilette le esposizioni e le maschere già archiviate per le due coppie di notti M20, conservando il roster e le partizioni originali. Il ricalcolo riproduce i precedenti 17 e 16 appaiamenti e gli esiti di esclusione. Una ricetta esplorativa a cinque coefficienti ammette l'aggiunta di varianza fino a 2 pixel quadrati e verifica la somma unitaria e il secondo momento del filtro. Il confronto applica a tutte le ricette una guardia comune di due pixel e mantiene il minimo congelato di cinque stelle per addestramento e cinque per verifica.

Nella seconda coppia la varianza massima richiesta è 1,0019724 pixel quadrati. Il kernel più largo consente di calcolare le misure, ma rimane una sola stella sul supporto fotometrico comune. Nella prima coppia il supporto comune scende da nove a due stelle con la guardia più ampia. Nessuna partizione soddisfa la soglia 5+5, quindi M20 rimane insufficiente per verificare il trasferimento tra notti visto in Orion. Le misure isolate non costituiscono una verifica fotometrica.

Il replay usa SciPy 1.16.3 per CPython 3.12 Windows x64, wheel SHA-256 56edc65510d1331dae01ef9b658d428e33ed48b4f77b1d51caf479a0253f96dc. [Pacchetto SciPy](https://pypi.org/project/scipy/1.16.3/#scipy-1.16.3-cp312-cp312-win_amd64.whl)
