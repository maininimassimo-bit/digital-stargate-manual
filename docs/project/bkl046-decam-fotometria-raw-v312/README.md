# BKL-046 — Contrasti fotometrici sui grezzi di M83

Per le quattro sorgenti S12 e le tre pose storiche, il test usa lo stesso centro Gaia e la stessa apertura da 5 pixel. Nei grezzi si sottrae l'overscan per riga e per amplificatore. Si confrontano i grezzi così preparati e gli stessi grezzi divisi per il master nella geometria v311. Si mantiene il supporto comune e si usa InstCal come riferimento già archiviato.

| Trattamento | Mediana assoluta dei contrasti differenziali | Massimo assoluto |
| --- | ---: | ---: |
| Solo overscan | 0,3159 mag | 0,8257 mag |
| Overscan e master flat | 0,2029 mag | 0,4059 mag |
| InstCal archiviato | 0,1892 mag | 0,3654 mag |

Il test mantiene tutte le 12 misure stellari e i 18 contrasti per trattamento. Il master riduce il massimo nei grezzi e lascia un residuo ampio. Nei due trattamenti sui grezzi restano esclusi master bias, diafonia, non linearità e starflat. Restano quindi aperte l'attribuzione del residuo e la calibrazione indipendente della sensibilità. Le pose InstCal sono state soltanto lette. Replica identica byte per byte.
