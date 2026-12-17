# BKL-046 · NGC 1850, controllo fotometrico indipendente con SOAR Goodman

Il programma pubblico NOIRLab 2017B-0147 fornisce sette immagini Goodman della coppia nel campo N103B, due in H-alfa, due in [S II] e tre nel continuo rosso. Sono stati acquisiti tre bias e tre flat per ciascuna banda della stessa notte, con camera, binning, guadagno, rumore dichiarato e finestra corrispondenti. Sono state rilette le impronte di tutti i 19 originali. Nel ritaglio centrale usato per normalizzare, la massima differenza per pixel fra i flat normalizzati e il relativo master ha 95° percentile fra 1,20% e 1,33%, a seconda del filtro. Il master è il mediano dei tre originali selezionati per banda. [Archivio NOIRLab](https://astroarchive.noirlab.edu/) · [Scheda Goodman](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1523_2.pdf)

Le sette immagini sono state registrate separatamente su Gaia DR3 con posizione propagata all'epoca. I campioni astrometrici trattenuti contengono 108–116 riferimenti per posa, con residui RMS di 0,13–0,16 pixel. La coppia resta separata di 3,340–3,341″ nella proiezione. Sono state usate tre aperture con raggi 2–3 pixel e tre corone con fondo locale affine, escludendo la stella compagna dal fondo. Le aperture delle due sorgenti sono disgiunte. Nessuna supera la soglia conservativa di 59000 ADU. [Gaia Archive ESA](https://gea.esac.esa.int/archive/)

| Filtro | Pose | Intervallo del rapporto strumentale 617/61 |
| --- | ---: | ---: |
| H-alfa 6572/25 | 2 | 0,1132–0,1370 |
| [S II] 6734/48 | 2 | 0,1408–0,1532 |
| Continuo rosso | 3 | 0,1488–0,1649 |

Mantenendo la stessa apertura e corona, il doppio rapporto H-alfa/[S II] resta 0,799–0,902 in 36 confronti, e H-alfa/continuo 0,721–0,887 in 54. Si tratta di sensibilità alle pose e alle scelte di misura, senza interpretarli come intervalli d'incertezza. Il risultato è fotometrico e strumentale. Restano da verificare la PSF, il contributo del fondo e le curve di trasmissione per collegarlo alle bande HST o ai flussi sintetici MUSE. Non è stato applicato uno zero point assoluto.

Le due repliche hanno SHA-256 51a6a217069405b8be62896669abc4fa179526e33c5ad5efab43464eb7cadc8c. Gli originali e i metadati sono su H. Lo spettro indipendente della sorgente 617 resta da reperire. Nessuna prova PixInsight è stata eseguita.

[Controllo delle fenditure CTIO](../bkl046-ngc1850-archivi-australia-gemini-20261204/README.md)
