# BKL-046 · Prime cause di esclusione nei tre campi riservati F656N

L'audit ripete la fotometria congelata su sei FITS delle tre coppie selezionate in anticipo con guida HST verificata. La strumentazione registra il primo controllo fallito per 1.088 osservazioni di sorgente con copertura geometrica comune. Il risultato originale viene confrontato per intero per escludere effetti della strumentazione. Le due repliche producono lo stesso SHA-256.

In 624 osservazioni il primo controllo fallisce per i soli flag DQ. In 435 di queste compare il valore 16, che identifica i pixel caldi UVIS. Il conteggio per flag può includere più flag per sorgente. In cinque esposizioni prevalgono le esclusioni DQ. Nella posa più breve di NGC 6302 il primo controllo fallisce per rapporto segnale-rumore inferiore a 12 in 12 sorgenti, contro 10 esclusioni DQ. [Definizione dei flag WFC3 UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-2-wfc3-data-structure/2-2-wfc3-file-structure)

| Campo | Ritagli utilizzabili nei tre gruppi | Candidati appaiati includendo tutte le prime esclusioni per il solo bit 16 |
| --- | ---: | ---: |
| LH95 | 3 / 2 / 2 | 27 |
| NGC 6302 | 4 / 3 / 4 | 33 |
| NGC 6440 | 12 / 9 / 13 | 154 |

La terza colonna assume che ogni prima esclusione per il solo bit 16 diventi un ritaglio valido e mantiene gli altri esiti fissi. È un limite ottimistico per quel singolo intervento sulle prime esclusioni, senza nuova fotometria né verifica dei controlli successivi. LH95 e NGC 6302 restano sotto il minimo totale di 60. NGC 6440 ha margine numerico per un futuro confronto con pixel caldi trattati esplicitamente, da calibrare su dati separati e verificare nei tre gruppi congelati. Nessun flag è stato rilassato, nessuna copertura degli intervalli è stata stimata e nessun criterio scientifico è stato chiuso.
