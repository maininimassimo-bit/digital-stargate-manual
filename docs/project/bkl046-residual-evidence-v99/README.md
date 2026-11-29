# BKL-046 · Rendiconto v99 e addendum conoscenza sul programma WFC3 11426

Il rendiconto verifica sei rapporti del programma WFC3 11426 nei rispettivi commit e nelle copie d’archivio. Riconcilia il censimento, la previsione del centro, le due triplette recuperate, la stima di rumore e i controlli a supporto comune.

- Il censimento include 14 visite e 84 FLC. Il seme d’intestazione non fornisce triplette valide. La posizione Gaia propagata sposta il seme di 42,17 pixel in mediana e consente, insieme alla centratura fra bande, di recuperare due dither UVIS1 della stessa visita iaau61. Per F438W−F814W, la correzione congelata del programma 11907 riduce lo scarto medio da 15,45 a 12,48 mmag. [Seme Gaia](../bkl046-wfc3-grw70-11426-propagated-seed-v1/README.md)
- La differenza fra i due dither in F438W−F814W è 20,51 mmag contro 3,84 mmag di rumore formale ERR più fondo per settori. La griglia di spostamenti indipendenti per posa dà da 6,28 a 28,99 mmag, quindi la soglia di tre volte il rumore nominale dipende dalla centratura. [Rumore](../bkl046-wfc3-grw70-11426-dither-noise-v1/README.md) · [Centratura](../bkl046-wfc3-grw70-11426-centering-sensitivity-v1/README.md)
- Per i dieci offset comuni ammessi sia a pixel interi sia con peso frazionario, F438W−F814W va da 13,79 a 20,13 mmag con pixel interi e da 16,04 a 19,14 mmag con peso frazionario. Lo zero nominale manca nel confronto a supporto comune. [Peso frazionario](../bkl046-wfc3-grw70-11426-fractional-aperture-v1/README.md)

I dither appartengono a una sola visita indipendente dal programma 11907. FILTER_COLOR/2 e gli altri 24 assi scientifici restano aperti. Il registro conserva 4.920 requisiti, 14.521 criteri, 19 criteri Owner aperti e zero chiusure scientifiche. [Addendum](conoscenza-v99.json) · [Rendiconto](rendiconto-v99.json)

