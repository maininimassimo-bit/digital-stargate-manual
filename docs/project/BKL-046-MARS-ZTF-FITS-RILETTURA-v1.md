# BKL-046 · Rilettura FITS del confronto ZTF con scala fissa

Il [riscontro con Gaia XP](BKL-046-MARS-ZTF-XP-FOTOMETRIA-v1.md) richiede una scala di riferimento comune ai due rami. Il controllo la misura attraverso 566 aperture stellari congelate e osserva il fondo in 4 287 riquadri fissati dalla maschera originale. Sui pixel reali, i casi sintetici di identità, offset +64 DN, guadagno +2% e trasformazione combinata separano l'aumento del fondo dall'aumento del segnale stellare.

Nel successivo collaudo si scrivono FITS temporanei float32, con copia di identità e copia elaborata. Il lettore verifica lunghezza, impronte, checksum e unità, confronta il WCS in 16 641 posizioni e verifica la codifica sull'identità prima di applicare la stessa conversione all'uscita. L'errore massimo dell'identità è 0,00196 DN per entrambe le immagini. Il guadagno mediano recuperato è +2,0000% in entrambi i campi. Un fattore di scala errato, un WCS traslato di un pixel, un checksum alterato e un'unità diversa sono respinti.

L'archivio interno BKL046-MARS-ZTF-FITS-paired-v1.zip, SHA-256 `bb6b1856be122a9e6583172b18f3eef1858d699aed3790ef4315a58292f4f6c1`, ha riprodotto il rapporto byte per byte. L'archivio BKL046-MARS-ZTF-oracolo-paired-v1.zip conserva il controllo numerico sui pixel prima della codifica FITS.

La convenzione DN della prova è sintetica. Restano da verificare la codifica e i checksum dell'esportazione PixInsight, l'identità delle proprietà SPFC, il legame dei prodotti con la sessione ammessa e l'effetto scientifico di MARS.
