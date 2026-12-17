# BKL-046 — verifica delle lacune ZTF sulle pose DECam della Trifida

I 94 punti scartati dalle tre pose ZTF r sul centro reale di M20 sono stati riproiettati sulle tre immagini grezze DECam r già archiviate. Per ogni posa si verifica la copertura di DATASEC, la finitezza e la soglia RAW di saturazione dell'amplificatore. Si controllano sia i quattro pixel di interpolazione sia il riquadro di 6 × 6 pixel che li contiene. Il CSV riporta le coordinate ICRS e l'esito per posa. [Identificazione delle 94 lacune ZTF](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/33488443b5e92945ec3c5ee29d70337e2f73cd9b)

| Condizione | Saturazione ZTF | Alone ZTF |
| --- | ---: | ---: |
| Gruppo | 40 | 54 |
| Riquadro 6 × 6 sotto soglia in almeno una posa DECam | 40 | 54 |
| Riquadro 6 × 6 sotto soglia in almeno due pose DECam | 19 | 51 |

La posa da 30 s su S22 copre 20 punti del gruppo saturato. Le due pose da 50 s su N15 forniscono rispettivamente 21 e 20 riquadri validi del gruppo saturato e 53 e 52 del gruppo alone. Il replay JSON e CSV è identico byte per byte.

La verifica riguarda immagini grezze e soglie RAW, con strumenti e risposte r distinti. I riquadri sotto soglia del gruppo alone possono ancora contenere luce diffusa. Per usare i campioni come riferimento restano da verificare calibrazione, risposta, PSF e fondo. Non è stato eseguito PixInsight e nessun criterio scientifico viene chiuso.