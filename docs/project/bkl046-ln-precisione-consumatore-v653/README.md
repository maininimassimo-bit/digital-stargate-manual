# BKL-046 — Precisione numerica di ImageIntegration con LocalNormalization

La ricostruzione riproduce bit per bit **786.432 campioni in 12 output XISF** di PixInsight build 1706. Il test copre le otto integrazioni spaziali e quattro integrazioni affini con e senza XNML. Sono stati usati i file archiviati, con pesi unitari e senza pixel rejection.

Il modello numerico coerente con tutti i file legge i campioni in Float32. Quando si usa XNML, applica in Float64 scala e offset interpolati e riporta il campione normalizzato in Float32. Combina quindi i campioni con media Float64. Per gli ingressi già normalizzati, la media Float64 dei campioni prima della conversione Float32 ha riprodotto zero campioni negli otto confronti spaziali con le uscite. I risultati contengono il conteggio per ciascuna ipotesi e le impronte dei campioni riprodotti.

Nel caso affine a tre immagini, la divisione della somma per tre riproduce tutti i campioni. La moltiplicazione per il reciproco ne riproduce 53.711 su 65.536, con scarto massimo 2,78e-17.

Il modello è valido per i file archiviati di questa prova. Restano da verificare altri domini di input, pesi diversi, rejection, CFA, DrizzleIntegration e dati reali. Nessun avvio PixInsight.

Il verificatore richiede NumPy 2.3.5 e riceve la directory degli archivi storici, i verificatori v652, v649 e v648, la directory del runtime Python e il percorso di un nuovo JSON.

[Riscontro](riscontro.json) · [Verificatore](verifica.py)
