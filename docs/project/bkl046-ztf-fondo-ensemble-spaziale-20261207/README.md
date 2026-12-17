# BKL-046 · Mediana delle stime spaziali del fondo su tre campi

L'alternativa calcola la mediana, cella per cella, di quattro predizioni affini ottenute omettendo un quadrante diverso nell'addestramento. Si misurano sugli stessi 112 casi sia il recupero del filamento iniettato nella notte valutata, sia l'artefatto quando l'iniezione riguarda esclusivamente le altre notti. Le aperture, i benchmark iniettati, le maschere DQ e le quattro partizioni spaziali restano quelli del controllo congelato.

| Campo | Entro il 5% su entrambi gli esiti, stima a pieno campo | Entro il 5%, mediana delle quattro stime |
|---|---:|---:|
| Orione | 18/32 | 13/32 |
| M20 | 0/32 | 0/32 |
| Cigno | 27/48 | 23/48 |

La mediana riduce i massimi di perdita o sovrastima e di artefatto in Orione e Cigno, ma non aumenta i casi entro la soglia su entrambi gli esiti. In M20 l'errore massimo di recupero sale dall'81,5% al 91,2% e l'artefatto massimo dal 2,49% al 4,22%. Il metodo non è qualificato come sostituto della stima a pieno campo. Il Cigno rimane un controllo distinto dai due campi di sviluppo. Le frazioni sono misure di risposta nel dominio iniettato e non stime della frequenza nel cielo reale.

Riproduzione con `python -I -S -B prova.py <radice-fonti> <rapporto>`. Il riscontro delle omissioni è ricostruito esattamente. Le due repliche producono SHA-256 c3534409de672ce33b7359287cf3b4b9b444deee0a3ec0e9485f9120f0f99f12.