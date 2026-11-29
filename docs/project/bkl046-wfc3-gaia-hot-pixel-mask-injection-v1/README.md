# BKL-046 · Maschere di pixel caldi su aperture WFC3 con riferimento noto

La prova usa le otto sorgenti Gaia del Quintetto di Stephan e rilegge le 72 misure precedenti. Le maschere provengono da aperture che contengono esclusivamente il flag DQ 16. Sono trasferite per offset interi rispetto al massimo misurato sulla posa di riferimento. La verità di confronto è il valore dei pixel validi prima del mascheramento. Centro e fondo sono mantenuti fissi. I tre rifiuti nel nucleo, compreso il caso saturo, non sono trattati.

Dei 28 donatori di maschere d'apertura, quattro sono fuori dalla geometria dell'apertura di riferimento dopo la traslazione. Rimangono 24 misure in una banda, 39 occorrenze di pixel mascherati e otto combinazioni sorgente e replica con tutte e tre le bande valutabili per almeno un metodo. Le soglie fissate prima del calcolo sono l'1% di errore su entrambe le aperture e 10 millimagnitudini su ciascuna differenza di colore.

| Metodo | Casi con errore di flusso entro 1% | Casi con tutti i colori entro 10 mmag | Errore massimo di colore |
|---|---:|---:|---:|
| Omissione | 24/24 | 8/8 | 0,87 mmag |
| Mediana locale su vicini validi | 24/24 | 8/8 | 1,15 mmag |
| Mediana per anello radiale | 24/24 | 8/8 | 1,51 mmag |
| Riflessione con interpolazione bilineare | 21/21 | 6/7 | 10,78 mmag |

Il massimo errore sul flusso a 10 pixel è 0,43% con omissione, 0,12% con mediana locale e 0,13% con mediana radiale. L'omissione dà il massimo errore di colore più basso del lotto. La riflessione si astiene in tre misure a banda singola per supporto insufficiente. La prova stima solo l'effetto di mascherare o sostituire pixel d'apertura validi, in questo campo e con queste geometrie. Non è una correzione applicata a pixel difettosi reali e non comprende centroidi ricostruiti, difetti del nucleo, propagazione dell'incertezza o campi indipendenti. Zero chiusure scientifiche.

Le due esecuzioni hanno prodotto byte identici. Il rapporto conserva le maschere valutate, i conteggi dei casi esclusi, gli esiti per banda e le differenze di colore. [Audit DQ precedente](../bkl046-wfc3-gaia-dq-aperture-audit-v1/README.md)

