# BKL-046 · Fotometria sui pixel J-PLUS DR2 nel campo 62598

Per le sorgenti 567 e 626 si usano otto ritagli scientifici e otto mappe di peso dei coadd CEFCA J-PLUS-00579, nelle bande J0378, J0395, gSDSS e rSDSS. Sono state rilette due risposte HTTP identiche per ogni prodotto e registrate le SHA-256. I ritagli scientifici restituiti dal servizio hanno CHECKSUM e DATASUM non validi, mentre le mappe di peso non riportano quei campi. I byte originali sono conservati. La verifica d'integrità è la ripetibilità delle risposte e la rilettura per SHA-256, non il checksum FITS incorporato.

Le aperture circolari sono centrate sulle posizioni del catalogo CEFCA tramite WCS e hanno raggi di 1,50, 2,25 e 3,00 secondi d'arco. I pesi servono a escludere pixel senza esposizione utile. Sono stati controllati i pixel saturi, la corrispondenza WCS delle mappe e l'identità del coadd per entrambe le posizioni. Le maschere complete non sono incluse. I flag di catalogo delle due sorgenti risultano a zero nelle bande usate. Il fondo locale è stimato nell'anello 6–9 secondi d'arco. Le aperture vuote misurano il rumore empirico di fondo e non includono ogni sorgente di errore.

| Raggio | Differenza di colore J0378−J0395, sorgente 626 meno 567 | Stima dell'errore da fondo |
| --- | ---: | ---: |
| 1,50″ | 0,2040 mag | 0,0802 mag |
| 2,25″ | 0,2307 mag | 0,1063 mag |
| 3,00″ | 0,2765 mag | 0,1875 mag |

Il catalogo dello stesso campo dà 0,1949 mag. Il modello Gaia XP con segno dà 0,2454 mag e quello con azzeramento 0,0904 mag. Nel colore J0378−J0395 il modello con segno è più vicino alle misure a tutti e tre i raggi. Le aperture dello stesso campo e la fotometria di catalogo condividono i dati osservativi. Il confronto non costituisce una conferma indipendente ripetuta e resta limitato a due sorgenti.

Riproduzione con Python 3.12, Astropy e NumPy. Eseguire fotometria.py DIRECTORY_FITS ACQUISIZIONE_DR2_JSON DIRECTORY_PACCHETTI SHA256_MANIFEST. Il manifest e i FITS sono archiviati per impronta su H:. Nessuna prova PixInsight è stata eseguita.

Fonte [servizio SIAP CEFCA, J-PLUS DR2](https://archive.cefca.es/catalogues/jplus-dr2/vo_services.html).
