# BKL-046 · Modello di covarianza per le aperture Bayer di M51

Il controllo propaga il rumore attraverso le trasformazioni comuni verificate di M51 e la media a peso uguale delle tre pose. Ogni campione RAW ha varianza unitaria ed è indipendente dagli altri campioni e dalle altre pose nel modello. L'apertura usa il fondo medio nell'anello 9–13 pixel, così il flusso è una funzione lineare. La propagazione esatta raggruppa i pesi di tutte le occorrenze dello stesso campione RAW. La stima diagonale mantiene la varianza di ciascun pixel interpolato e ignora le covarianze fra questi pixel.

Su 285 delle 315 posizioni della griglia, entrambe le parità hanno supporto geometrico completo nelle tre pose. Per l'apertura a raggio 6 pixel, la deviazione standard esatta è **2,62–2,63 volte** quella diagonale in mediana, secondo canale e trasformazione. I quantili P05–P95 sono circa 2,56–2,69. Le mediane sono circa 2,42–2,43 a raggio 3 e 2,60–2,61 a raggio 8.

Lo studio quantifica la covarianza introdotta dall'interpolazione sotto un modello di rumore uniforme. Il fondo medio rende possibile il calcolo esatto e differisce dal fondo mediano usato nella fotometria M51. Restano da verificare la varianza RAW effettiva, l'effetto delle maschere e la propagazione nel prodotto nativo. Il fattore calcolato non è una correzione universale. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages` e un nuovo `--output` e verifica il rapporto geometrico tramite SHA-256.
