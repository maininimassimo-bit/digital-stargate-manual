# BKL-046 · Centratura fra bande nelle visite GRW+70°5824 del programma 11426

Il controllo usa gli stessi prodotti FLC già verificati nel censimento 11426. I gruppi conservano visita, chip, dither e limite temporale. Ogni gruppo deve contenere esattamente una posa per ciascuna delle tre bande. Il metodo di previsione del centro riusa la funzione fissata nel programma 11907 con la soglia di 1.000 elettroni per il picco locale, il rapporto minimo di prominenza pari a 3 e il limite di accordo di 1,5 pixel. Nel 11426 la ricerca parte dalla posizione WCS del bersaglio in intestazione. Il risultato si riferisce a questa inizializzazione. [Censimento 11426](../bkl046-wfc3-grw70-11426-screening-v1/README.md) · [Protocollo](protocollo.json)

Dei 29 gruppi con un centro iniziale disponibile, sette non contengono un’associazione univoca nelle tre bande e 22 rispettano raggruppamento e vincolo temporale. Tutti i 66 candidati di questi 22 gruppi hanno un picco locale inferiore alla soglia fissata. La classificazione diagnostica è stata confrontata con l’esito della funzione originale, senza cambiare le soglie. Nessuna tripletta è recuperata. [Riscontro](riscontro.json)

Il trasferimento della correzione d’apertura ricavata dalle due visite UVIS1 del programma 11907 resta senza un confronto indipendente nel 11426. FILTER_COLOR/2 resta aperto. Il replay ha rigenerato il rapporto byte per byte dagli archivi su H del pacchetto e del censimento.

