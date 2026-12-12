# 30 Dor A826 · Distinguibilità spettrale Hα e OH

Sono state valutate le 1.152 risposte spettrali per slice della calibrazione LSF archiviata per le pose scientifiche A826. Il modello Hα usa il centro previsto dal doppietto [N II] nel bersaglio. Il modello OH usa i due componenti 6568,774 e 6568,786 Å con pesi relativi dal catalogo ESO, includendo il margine per la correzione baricentrica. La prova varia la larghezza intrinseca di Hα da 0 a 0,75 Å e proietta via livello e pendenza del continuo.

| Finestra | Intervallo delle correlazioni mediane tra le forme | Fattore mediano di inflazione della varianza condizionato al disegno |
| --- | ---: | ---: |
| 5 canali | 0,878–0,936 | 4,35–8,08 |
| 11 canali | 0,900–0,926 | 5,27–7,01 |

La forte correlazione rende il solo profilo locale sensibile al modello di entrambe le componenti. Il fattore deriva dalla geometria delle colonne e da un modello con rumore uniforme e indipendente. Non stima l'incertezza del cubo ESO né include i pesi del drizzle o la covarianza. Questa prova non adatta le ampiezze ai dati osservati e non riproduce la sottrazione del cielo.

La formula della risposta è legata al sorgente MUSE 2.8.7 e l'integrale delle 1.152 risposte è stato riletto e verificato. Le repliche hanno SHA-256 35c2566f7691f836114207aa7e06217179257abb2194d2c627380286314f4a6f.

- [Centro Hα previsto dal doppietto [N II]](../bkl046-30dor-a826-nii-controllo-20261205/README.md)
- [Calibrazioni ESO legate al log A826](../bkl046-30dor-a826-tabelle-effettive-eso-20261204/README.md)