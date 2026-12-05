# BKL-046 · NGC 1850, confronto con cinque controlli MUSE

Sono stati acquisiti i ritagli spettrali delle tre stelle isolate fra 0,5 e 1 magnitudine G dalla sorgente 617 che avevano superato la selezione nel continuo in tutte e quattro le visite. Con le due stelle entro 0,5 magnitudini i controlli disponibili diventano cinque. Le 12 nuove acquisizioni e le otto già archiviate sono vincolate al manifesto SHA-256. I cinque modelli, le bande e la variazione della coppia 617/61 sono stati ripresi dal confronto precedente. Le estrazioni delle prime due stelle sono state riprodotte esattamente. [Selezione nel continuo e confronto con due stelle](../bkl046-ngc1850-muse-controlli-campo-esteso-20261204/README.md)

La tabella conta i modelli in cui l'ampiezza della variazione logaritmica F673N/F656N della coppia 617/61 è superiore a ogni differenza assoluta tra due controlli, rispetto alla visita del 6 febbraio 2021.

| Visita | Due stelle entro 0,5 mag | Quattro stelle sempre idonee | Tutte le stelle idonee per modello |
| --- | ---: | ---: | ---: |
| 7 dicembre 2020 | 2/5 | 1/5 | 0/5 |
| 18 dicembre 2020 | 4/5 | 2/5 | 1/5 |
| 20 dicembre 2020 | 1/5 | 0/5 | 0/5 |

Il 18 dicembre lo scarto della coppia supera da 7 a 10 delle dieci differenze tra controlli, a seconda del modello. In un modello il risultato supera ogni differenza anche in tutte le selezioni ottenute escludendo a turno una delle cinque stelle. Il 20 dicembre una stella è respinta dal criterio di estrazione in quattro modelli. Il confronto include solo le stelle con estrazione idonea per quel modello.

I ranghi sono descrittivi. I modelli riusano le stesse osservazioni e le coppie condividono stelle. La tenuta del confronto dipende dalla composizione del campione. Manca uno spettro indipendente della 617. La prova è offline e lascia aperta la validazione scientifica.

I FITS sono archiviati su H. Per riprodurre la misura, passare a misura.py la radice dell'archivio coordinatore, questa directory, i percorsi dei pacchetti Astropy/NumPy e SciPy, un nuovo JSON di uscita e l'impronta del manifesto 287bdd63824739787dbd29512a08738c25780a7f037bdabb0d03096869265ca0. Un secondo JSON con suffisso -ranghi contiene denominatori, ranghi e sensibilità all'esclusione di una stella.
