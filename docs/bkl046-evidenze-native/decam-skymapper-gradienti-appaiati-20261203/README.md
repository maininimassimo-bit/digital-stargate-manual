# BKL-046 · Gradiente planare su sottotessere appaiate

Diagnostica offline degli stessi campioni usati per il confronto DECam e SkyMapper. Per ogni esposizione si stima un piano sulle sottotessere di addestramento e si calcolano i residui sulle sottotessere escluse. Le esclusioni per righe, colonne e quadranti sono appaiate tra centro e periferia. Ogni stima richiede almeno sei sottotessere di addestramento, un piano identificabile e almeno tre gruppi presenti. La tabella riporta la mediana tra zone delle mediane di Spearman tra strumenti.

| Campo ed esclusione | Zone | Centro grezzo → residui | Periferia grezza → residui |
| --- | ---: | ---: | ---: |
| Orion · colonne | 3 | −0,964 → +0,667 | +0,857 → +0,950 |
| M20 · colonne | 8 | +0,994 → +0,976 | +0,442 → +0,508 |
| M20 · righe | 6 | +0,995 → +0,901 | +0,385 → +0,473 |
| M20 · quadranti | 6 | +0,995 → +0,921 | +0,385 → +0,434 |

In Orion il centro passa da anticorrelazione ad accordo positivo in tutte e tre le zone dopo il controllo per colonne. Lo stesso controllo conserva la ripetibilità DECam al centro (mediana +0,952). La geometria disponibile non consente verifiche per righe o quadranti in Orion e c'è una sola epoca SkyMapper condivisa. La sensibilità allo stimatore planare è osservata, mentre l'origine fisica o strumentale del gradiente resta da stabilire.

In M20 l'accordo periferico resta inferiore a quello centrale con tutte e tre le esclusioni. La stima del piano da sola non spiega il calo. Le zone e le coppie riutilizzano esposizioni. Restano da controllare PSF e fondo con epoche indipendenti. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Passare a `verifica.py` con Python 3.12 il verificatore del confronto precedente, la sua impronta `58c7554264006b4f0b71413b972ef835564216ea5b8d4dc37162ce79db29415a`, il relativo `riscontro.json`, `diagnostica.json` del confronto centrale, `riscontro.json` del confronto a scala comune e un nuovo percorso di uscita. I quadranti storici richiedevano 16 sottotessere complete. Nessuna delle zone appaiate qui soddisfa quel requisito.

