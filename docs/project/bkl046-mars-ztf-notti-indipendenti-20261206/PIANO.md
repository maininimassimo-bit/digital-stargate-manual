# Verifica su quattro nuove coppie di notti ZTF

Il piano è stato congelato prima di scaricare i FITS delle nuove epoche. I metadati pubblici IRSA selezionano esposizioni r da 30 s, stesso campo, CCD 8, quadrante 1, INFOBITS di catalogo pari a zero. Si cercano notti entro 120 giorni dalla vecchia epoca di riferimento, entro 0,45 arcosecondi di seeing e 0,15 di airmass. Sono escluse tutte le date già misurate, riferimenti inclusi.

| Campo | Prima coppia | Seconda coppia |
| --- | --- | --- |
| Orion | 2018-09-04 e 2018-11-25 | 2018-12-28 e 2019-01-07 |
| M20 | 2018-06-19 e 2018-06-22 | 2018-07-08 e 2018-07-09 |

Si accoppiano le quattro notti ammissibili più vicine al riferimento precedente. La scelta avviene solo attraverso metadati. I due membri di ogni coppia sono nuove immagini, senza riutilizzo dei pixel del riferimento precedente. L'elenco stellare e la divisione in settori restano congelati. I criteri di verifica comprendono il momento stellare a 6 px, la fotometria a 3 e 7 px e il confronto fra dati senza filtro, kernel nominale e kernel stimato sui settori di addestramento. Rifiuti e problemi di copertura resteranno in evidenza.

Lo script seleziona.py ripete la selezione con i due CSV archiviati, usando la modalità verify. Questa consegna fissa il piano per una prova esterna alle notti usate finora. Le quattro coppie condividono campi e strumentazione ZTF. La loro elaborazione e il confronto con PixInsight/MARS restano da verificare.
