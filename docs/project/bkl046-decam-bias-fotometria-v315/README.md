# BKL-046 — Scala e contributo fotometrico del master bias S12

Le due letture zero vengono corrette per overscan e confrontate con il master bias allineato, in due fasce di ciascun amplificatore. Le otto pendenze stimate sulle componenti ad alta frequenza spaziale sono circa 0,97–1,03. In tutte le fasce la sottrazione a scala unitaria riduce l'RMS. Questo attesta la coerenza numerica nella prova. I grezzi zero potrebbero aver contribuito alla costruzione del master.

Sulle tre pose scientifiche e sulle quattro sorgenti S12, la sottrazione del bias prima del flat cambia ciascun flusso di al massimo 1,99% rispetto al trattamento overscan e flat. Il massimo contrasto differenziale passa da 0,4059 a 0,4049 mag e la mediana da 0,2029 a 0,1795 mag. InstCal resta a 0,3654 mag di massimo e 0,1892 mag di mediana.

Il master bias migliora alcuni indicatori e lascia il massimo pressoché invariato. Il confronto non include diafonia, non linearità o starflat e non determina l'origine del residuo. I file InstCal sono rimasti intatti. Il riferimento v312 e la replica v315 sono stati riprodotti byte per byte.
