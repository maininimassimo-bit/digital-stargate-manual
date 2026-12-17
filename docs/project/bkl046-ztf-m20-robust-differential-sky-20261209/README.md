# BKL-046 — Correzione differenziale robusta del fondo celeste M20

Il test mantiene le 154 celle, le quattro visite normalizzate tramite MAGZP, le sei differenze, i quattro settori esclusi a turno e i piani per visita a somma zero. Riproduce il risultato precedente ai minimi quadrati. Le tre varianti Huber impiegano soglie di 1, 1,5 e 2 volte la deviazione assoluta mediana scalata dei residui di addestramento. La scala si stima prima delle iterazioni, senza usare il settore escluso.

Si inietta lo stesso segnale diffuso da 4 DN nelle due posizioni già fissate. Il segnale compare una volta in ciascuna visita e, in un controllo distinto, in tutte le visite. Per soddisfare il criterio congiunto, il P90 sul fondo osservato non deve salire oltre il 10% in nessuno dei 24 confronti. In ognuno degli otto casi il segnale di una sola visita deve conservare almeno il 90% nella visita originale e trasferire al massimo il 5% a ciascuna delle altre.

| Metodo | Massimo aumento del P90 | Minimo flusso conservato | Massimo flusso trasferito | Iniezioni individuali entro soglia |
| --- | ---: | ---: | ---: | ---: |
| Minimi quadrati | 0,00% | 79,14% | 7,00% | 4/8 |
| Huber, 1× scala | 7,16% | 89,81% | 3,60% | 6/8 |
| Huber, 1,5× scala | 4,25% | 88,37% | 4,08% | 4/8 |
| Huber, 2× scala | 3,24% | 86,83% | 4,48% | 4/8 |

Nessuna variante rispetta entrambi i criteri su tutti i casi. La soglia Huber più severa scende sotto il 90% in due delle quattro iniezioni centrali, pur rispettando i limiti relativi al fondo e al trasferimento. La conservazione del segnale comune e della somma tra visite rimane verificata. Queste proprietà non qualificano il fondo assoluto o la risposta astrofisica su osservazioni indipendenti.

Per riprodurre, eseguire `misura.py` passando la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti, del modello sul cielo e del modello congiunto, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `04179e11b91c4aef7c9439c6241acb1141306480ccf07ac5956bec7d7d13cae3`.
