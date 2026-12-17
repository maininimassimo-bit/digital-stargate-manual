# BKL-046 · M20 ZTF · Sensibilità alle coppie di visite

I due rapporti sorgente usano le stesse trenta stelle e le stesse dieci visite, raggruppate in cinque coppie disgiunte. Ogni omissione elimina la stessa coppia da tutte e quattro le partizioni e da entrambe le configurazioni spaziali. Il calcolo riproduce prima i conteggi completi delle due fonti e poi esamina le cinque omissioni singole e le dieci doppie. I modelli delle coppie mantenute sono quelli già stimati sulle rispettive stelle di calibrazione. Questo studia la sensibilità del riepilogo al campione temporale.

Con una coppia omessa, l'intercalamento aumenta il numero di confronti favorevoli al modello affine in tutte le cinque omissioni per ciascuna delle otto combinazioni PSF e metrica. Con due coppie omesse lo aumenta in 8–10 casi su dieci, a seconda della combinazione. Anche dopo l'intercalamento il modello affine supera lo zero scalare in una maggioranza di confronti in 0–2 omissioni singole su cinque e in 0–4 omissioni doppie su dieci, secondo la combinazione. La forma spaziale della partizione cambia insieme alla selezione delle stelle.

Le omissioni si sovrappongono e costituiscono un'analisi di sensibilità sullo stesso campo. PixInsight e la validazione su nuovi campi restano da verificare. Nessuna chiusura scientifica.

Riproduzione: python -I -S -B ometti.py fonti riscontro-riprodotto.json. Le fonti corrispondono ai commit in fonti.json. Due esecuzioni hanno prodotto byte identici.