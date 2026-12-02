# BKL-046 — Rilettura XNML e ImageIntegration

Due archivi di PixInsight build 1706 sono stati riletti sul disco fisico H. Il verificatore controlla lo SHA-256 dei due ZIP e di 137 artefatti, legge i campioni Float64 di 33 XISF e decodifica le griglie Float32 dei quattro modelli XNML. Nei quattro modelli ogni griglia è uniforme. L'applicazione di scala e offset così decodificati ricostruisce le immagini normalizzate salvate entro 2e-7 per campione.

| Confronto ImageIntegration | Errore massimo | RMSE |
| --- | ---: | ---: |
| Input originali con XNML rispetto a input già normalizzati | 1,118e-8 | 2,265e-9 |
| Input originali con XNML rispetto a input originali senza normalizzazione | 3,000e-2 | 3,983e-3 |
| Output con il modello combinato assente rispetto alla media ricostruita dei tre input rimanenti | 1,135e-8 | 1,745e-9 |

Con il modello combinato assente, la ricevuta API indica tre immagini integrate. I quattro output di integrazione coincidono bit per bit con i campioni delle ricevute disponibili. L'output iniziale senza normalizzazione era stato recuperato e la prima ricevuta non contiene il conteggio API originale. I quattro input originali coincidono con le rispettive copie di riferimento.

Nella matrice affine, i 16 XISF di uscita e il riferimento coincidono bit per bit con gli export. Nei due casi PSF con scala attiva e ritorno falso, additivo e combinato, l'uscita coincide anche con i campioni di ingresso. Le scene sono varianti affini di una stessa morfologia di riferimento; griglie con coefficienti spazialmente variabili e casi operativi rimangono da validare.

Il verificatore usa Python e la sola libreria standard. Passare la cartella che contiene gli archivi storici e il percorso di un nuovo file JSON. Nessuna nuova prova PixInsight.

[Riscontro](riscontro.json) · [Verificatore](verifica.py)
