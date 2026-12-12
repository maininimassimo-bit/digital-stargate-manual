# BKL-046 — Distinguibilità tra fondo additivo e variazione di sensibilità

Su coppie di pose reali DECam di M83 e NGC 1365, il test inietta un piano additivo, una variazione moltiplicativa sul bersaglio originale o entrambi. Il fit usa una posa di riferimento distinta riportata sulla griglia bersaglio, ed esclude una fascia di 32 pixel. Su 36 ritagli, 12 escono per supporto insufficiente e 24 forniscono una misura.

Nel caso con entrambe le perturbazioni, il modello con piano e guadagno recupera la correzione totale entro il 5% di RMSE in 23/24 ritagli. La componente moltiplicativa, valutata separatamente, è entro il 5% in 0/24. Un piano solo raggiunge il 5% sul totale in 22/24. Una correzione totale accurata nel campione lascia dunque irrisolta l'attribuzione fisica.

Il piano additivo di controllo è rappresentabile per costruzione. Per il guadagno, la perturbazione nota agisce sui pixel bersaglio, mentre il fit usa i pixel della posa di riferimento. Le differenze di registrazione e contenuto possono influire. Restano da verificare un controllo indipendente con calibrazione del detector e una replica nativa. Replica identica byte per byte.
