# BKL-046 · Sensibilità del contrasto alla risoluzione a 30 Doradus

Lo script riproduce esattamente il confronto non filtrato. Campiona una griglia angolare estesa e applica a ciascuna immagine la stessa gaussiana nominale a FWHM 1,5″, 2,5″ o 3,5″. Esclude pixel stellari e non validi dal filtro, richiede almeno il 75% della massa del kernel campionata e conserva la soglia originaria del 50% di supporto comune sia in apertura sia in anello. Per ogni prova ammessa conserva anche la misura non filtrata sugli stessi punti.

A 1,5″ passa una sola delle 12 aperture, il raggio 5″ al centro MUSE (160,288). Negli altri due scenari zero su dodici. Nell’unico confronto, sugli stessi punti, T08 scende da 98,6 a 31,0 DN, T09 sale da 626,3 a 675,0 DN e le quattro misure HST restano negative. I campioni angolari sono ottenuti per vicino più prossimo e la convoluzione è uno scenario di sensibilità. Non è stato applicato un kernel derivato da PSF misurate. L’esito delimita dove questo confronto è praticabile e lascia aperta la replica con supporto sufficiente.

Per riprodurre usare verifica.py con gli stessi argomenti del confronto delle aperture e un nuovo output. [Confronto originario](../30dor-aperture-diffuse-hst-demcels-20261203/README.md) · [Metadati PSF del rilascio](../30dor-demcels-metadati-psf-20261203/README.md)
