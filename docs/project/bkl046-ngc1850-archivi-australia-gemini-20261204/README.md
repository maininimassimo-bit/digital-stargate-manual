# BKL-046 · NGC 1850, controllo delle fenditure CTIO su originali NOIRLab

La ricerca NOIRLab senza filtro sulla modalità include cinque esposizioni CTIO RC con intestazione NGC 1850A V5 e modalità non valorizzata nei metadati di ricerca. Una seconda ricerca per sos_slit trova due spettri COSMOS di N103B. Gli originali sono stati scaricati e verificati contro gli MD5 dell'archivio. Sono state acquisite anche le due immagini dirette immediatamente precedenti e l'immagine della fenditura. [NOIRLab Astro Data Archive](https://astroarchive.noirlab.edu/) · [Gaia Archive ESA](https://gea.esac.esa.int/archive/)

Per COSMOS, le due immagini dirette sono state registrate separatamente su Gaia DR3 con moto proprio applicato. Le soluzioni usano rispettivamente 165 e 154 corrispondenze di stima. I 87 e 86 riferimenti tenuti fuori dalla stima hanno RMS di 1,22 e 1,25 pixel, pari a circa 0,35 e 0,36 arcsec. La fenditura 3pxB è visibile direttamente nell'immagine 55392 con dispersore aperto. Il suo centro varia dalla riga 1600 alla 1605 nei segmenti esaminati. I due spettri conservano posizione del rotatore e identificativo della fenditura. I puntamenti dichiarati si spostano di circa 0,11 arcsec fra l'immagine della fenditura e gli spettri. [Manuale COSMOS](https://www.ctio.noirlab.edu/noao/sites/default/files/instruments/spectrographs/COSMOS/KOSMOS-Manual-v1.8.pdf#page=21)

| Famiglia | Distanza trasversale sorgente 617 | Distanza trasversale sorgente 61 |
| --- | ---: | ---: |
| CTIO RC, cinque pose | 4,37–18,57″ | 3,05–17,25″ |
| COSMOS, due immagini dirette contro la fenditura osservata | 170,93–171,60″ | 172,08–172,75″ |

Per CTIO RC la distanza è nominale e deriva da RA, Dec e PA nei grezzi. La larghezza nominale indicata, 150 µm, corrisponde a circa 1″. Non è stato applicato un WCS di riduzione né calibrato l'asse spettrale. Per COSMOS si usa invece la traccia misurata sul rivelatore. I tre originali Goodman esaminati corrispondono a immagini H-alfa, [S II] e continuo con grating e maschera assenti. Restano un ingresso fotometrico da calibrare. [Manuale CTIO RC](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc0285-en.pdf)

L'accesso Gemini ha restituito HTTP 403 anche sul controllo positivo. Non consente quindi una conclusione sui dati Gemini. Il riferimento spettrale indipendente delle due sorgenti resta aperto. I grezzi e le risposte delle interrogazioni sono su H. Nessuna prova PixInsight è stata eseguita.

[Posizioni di riferimento](../bkl046-ngc1850-wifes-posizione-617-corretta-20261204/README.md)

Le due repliche del rapporto coincidono, con SHA-256 
13aac595029b302476ba649283069a5c185f47f6b355a0107b3eacbdae613b5b
.
