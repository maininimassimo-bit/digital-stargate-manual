# BKL-046 · Covarianza congiunta delle righe MUSE a 30 Doradus

Si riproducono integralmente i fit precedenti, poi si propaga il rumore attraverso le matrici di sensibilità locali dei fit gaussiani. La covarianza spettrale AR(1) condivisa collega anche canali appartenenti a finestre di riga diverse. La matrice congiunta include flusso e velocità per Hα e per le due righe [N II]. I 40 confronti di passabanda derivano da cinque aperture e due scenari di rumore, con le stesse quattro epoche HST. La sesta apertura esclusa nel fit precedente rimane esclusa.

L'eccesso differenziale nominale N662 rispetto a F656N varia da +0,842 a +6,445%. La deviazione standard condizionata alla covarianza spettrale è 0,00473–0,0442 punti percentuali. Rispetto alla propagazione con i sei parametri indipendenti, il rapporto tra deviazioni standard è 0,9842–1,0004. Il confronto con le marginali del fit precedente riproduce le varianze entro 1,37e−7 in termini relativi.

Entro questo modello i contributi di incertezza MUSE nelle quattro epoche HST hanno correlazione maggiore di 0,9999999998 per una stessa apertura e uno stesso scenario. Questo misura solo la componente condivisa del fit MUSE. Le immagini HST possono avere altre componenti di errore. Restano aperti covarianza spaziale, incertezza delle curve, fondo e calibrazione assoluta. Il modello non assegna validità universale alla risposta dei filtri.

Riprodurre con `python -I -S -B verifica.py <radice-fonti> <radice-FITS-H> <rapporto>`. Le due esecuzioni danno SHA-256 9c949aa2046fca7b65df5281a90dc08f1b9d98a244c9ca5d7787db594466280b.