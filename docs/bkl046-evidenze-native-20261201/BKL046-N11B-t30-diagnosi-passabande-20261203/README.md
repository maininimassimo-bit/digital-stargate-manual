# BKL-046 · Diagnosi per banda sulla fibra t30 di N11B

Il calcolo riproduce i 180 risultati appaiati già archiviati. Conserva separatamente i contributi delle quattro bande alla stima di Hα e [N II]. Valuta tutti i 16 vertici di perturbazione indipendente del guadagno di ogni banda da −2% a +2% e prova un guadagno grigio di controllo, che lascia invariato il rapporto.

Gli intervalli [N II]/Hα delle due visite rimangono disgiunti in tutti i 90 scenari appaiati. La banda F660N guida gran parte dello scarto. Nei casi esaminati il suo contributo a [N II] nella visita 02 è maggiore del 64–85%. Nel caso centrale con correzione Gaia, seeing aggiunto da 1″ e 299 km/s, il contributo passa da 4,26 a 7,65 × 10⁻¹⁵, mentre il contributo F658N cambia da −3,44 a −3,49 × 10⁻¹⁵. I PHOTFLAM F660N riletti dagli originali sono 5,0945196 × 10⁻¹⁸ e 5,0855422 × 10⁻¹⁸, una differenza di circa −0,18%.

Nello stesso caso, se si agisse solo su F660N, la visita 01 richiederebbe circa +81% per raggiungere il rapporto della visita 02. La visita 02 richiederebbe circa −46% per raggiungere quello della visita 01. Questi sono controfattuali algebrici. Il rapporto strumentale GIRAFFE è usato come secondo riferimento numerico e non come scala di calibrazione. Restano da verificare l'origine dello scarto F660N e la calibrazione assoluta.

Eseguire verifica.py con una directory nuova, i runtime Astropy/NumPy e SciPy e la radice dell'archivio. I mosaici originali, le passabande, il FITS ESO, i riferimenti astrometrici e i risultati da riprodurre sono riletti per impronta.