# BKL‑046 · Controllo indipendente della geometria di apertura M51

Ho applicato l’apertura circolare M51 di raggio 6 pixel e l’anello di fondo medio 9–13 pixel alle differenze fra coppie RAW Canon EOS 40D di IC 1805. Ogni coppia intera resta esclusa dalla stima della maschera e del rumore. Il confronto usa cinque fasi imposte sulla griglia CFA, rosso e blu, cinque coppie a 1 s e otto a 60 s. I supporti sono disgiunti dentro ciascun riquadro e fase. [Controllo M51 e provenienza](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/a7afc2f583598b6e0a8fb134142b98a7670dc333)

Nelle 20 combinazioni di serie, colore e fase, includere i pesi RAW condivisi aumenta la deviazione standard prevista di 2,44–2,89 volte. La dispersione robusta normalizzata mediana delle coppie vale circa 0,88–1,04 con la covarianza e 2,18–2,92 con la sola diagonale. Anche alla fase nominale zero l’uscita a piena risoluzione interpola la sottogriglia Bayer.

Il replay del controllo storico 2×2 con la DLL Microsoft presente nella VM ha riprodotto tutti i 2.340 record byte per byte. Il nuovo controllo conserva la geometria dell’apertura, mentre le trasformazioni sono traslazioni imposte e i dati sono differenze di pose scure. Le misure stellari e il prodotto nativo PixInsight restano da verificare.
