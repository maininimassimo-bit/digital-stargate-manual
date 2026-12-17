# BKL-046 · Scie di saturazione oltre la finestra in NGC 104

Nel registro v762, quattro casi GO-9433 erano stati esclusi perché il componente di saturazione connesso al nucleo toccava il bordo della finestra. Il nuovo controllo riproduce 34 stati di riferimento e la fotometria dove disponibile, poi estende la semiampiezza da 40 a 56 e 72 pixel. Restano fissi i centri, gli ingressi FITS SCI/DQ/ERR, la mappa PAM, l'anello di fondo e i criteri di rifiuto del metodo congelato.

Tutti e quattro i casi con scia al bordo restano esclusi anche a 72 pixel di semiampiezza. Fra i 26 controlli appaiati per visita, i rapporti sono identici con semiampiezza 56. A 72 pixel i 25 controlli con finestra interamente sul rivelatore mantengono lo stesso rapporto e uno diventa EDGE. L'estensione provata non recupera i casi con scia lunga. Nessun flusso è stato attribuito a quei quattro casi.

Per riprodurre, passare al verificatore la directory di uscita, l'archivio fisico contenente i dossier GO-9433 v756, v757, v759, v762 e il runtime Astropy/NumPy. Il codice sorgente e il registro v762 sono verificati per impronta. Nessuna prova nativa eseguita.
