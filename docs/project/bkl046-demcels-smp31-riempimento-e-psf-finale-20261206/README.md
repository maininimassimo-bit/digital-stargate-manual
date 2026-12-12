# BKL-046 · SMP31 · Riempimento e PSF finale combinati

Si confrontano le 17 coppie delle otto pose realmente sature con
lo stesso riferimento da 590,7106 s. Il gaussiano originario
e i due kernel riportati alla griglia del detector sono provati
con entrambe le rappresentazioni della PSF per la convoluzione
reciproca finale. Restano fissi i pixel validi, le maschere DQ3/4,
le scale, le registrazioni e il supporto di misura. Il ramo di
riempimento originario riproduce le misure già archiviate per
entrambe le famiglie di PSF finali, entro 1e-12.

| Kernel di riempimento | PSF finale | RMS di forma mediano | Scarto per pixel assoluto mediano | Flusso e scarto per pixel entro 5% |
| --- | --- | ---: | ---: | ---: |
| Gaussiano originario | Gaussiana | 4,42% | 4,69% | 10/17 |
| Gaussiano originario | Empirica | 1,27% | 2,16% | 15/17 |
| Gaussiano riportato | Gaussiana | 4,46% | 4,74% | 10/17 |
| Gaussiano riportato | Empirica | 1,29% | 2,02% | 15/17 |
| Empirico riportato | Gaussiana | 4,31% | 4,20% | 12/17 |
| Empirico riportato | Empirica | 1,18% | 1,72% | 17/17 |

Le misure sono a raggio di 2,5 arcsec dopo la convoluzione
reciproca. Per lo scarto assoluto dei pixel, l'interazione
mediana fra le due scelte è circa +0,001 punti percentuali. La
variazione tra singole coppie va da −0,81 a +0,69 punti percentuali.
Il risultato di accordo alla risoluzione finale non sostituisce le
misure precedenti a diversa PSF, in cui quattro coppie rispettavano
la soglia spaziale. I kernel finali delle due famiglie possono
avere momenti effettivi differenti dopo il campionamento.

Le 17 coppie riusano alcune pose. Entrambi i rami confrontano
con una sola immagine da 590,7106 s, acquisita separatamente.
Restano da verificare la fedeltà alla posa da 800 s prima
della saturazione, l'incertezza e la trasferibilità a campi
indipendenti.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
ef3874e3a098e4d70793bfb5ddddce910f7ad4f98eb1e11f63f0c48619afd1d6.
