# BKL-046 · Profili ACS di N11B prima e dopo il drizzle

Otto FLC MAST nelle bande F658N e F660N sono stati confrontati con i mosaici HLA. Le aperture sono espresse in arcosecondi usando la scala locale ricavata dal WCS di ogni stampo del rivelatore. Tutti i profili sono normalizzati al flusso entro 0,25″. Il controllo esclude anche i flag DQ diversi dalla saturazione in prossimità dell'apertura.

Dodici dei 24 stampi superano il controllo. Una sola sorgente ha due esposizioni accettate per visita in entrambe le bande, la sorgente Gaia DR3 4662155977262805504. Le altre due sorgenti restano fuori dal confronto appaiato completo.

| Banda | Differenza visita 02 meno 01 della frazione entro 0,10″ nei singoli FLC | Intervallo delle quattro coppie tra FLC | Differenza nei mosaici HLA |
|---|---:|---:|---:|
| F658N | +6,34 punti percentuali | da +4,97 a +7,72 | +8,20 |
| F660N | +6,96 punti percentuali | da +6,11 a +7,80 | +2,28 |

Per questa sorgente il segno positivo in F658N è già presente nelle esposizioni calibrate prima del drizzle. Il confronto non isola l'effetto del drizzle perché i FLC MAST sono stati ricalibrati rispetto alle versioni usate dai mosaici HLA. Restano aperti il profilo empirico su un campione più ampio e l'effetto delle diverse versioni di calibrazione.

Eseguire verifica.py con una directory nuova, il runtime Astropy/NumPy e la radice dell'archivio. I FLC e i riscontri DQ sono riletti per impronta. Nessuna prova nativa eseguita.