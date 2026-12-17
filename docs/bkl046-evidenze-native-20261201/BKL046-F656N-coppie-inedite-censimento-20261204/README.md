# BKL-046 · Coppie F656N indipendenti e controllo DQ su S308

Il censimento fissato contiene 622 dataset scientifici pubblicati con durata catalogata di almeno 300 s. Il confronto fra date distinte trova 5.412 coppie entro 120″, raggruppate sotto 38 combinazioni di nomi di campo. Lo screening di 12 abbinamenti selezionati ha verificato 112 header FLC e 559 coppie di esposizioni effettive sul chip UVIS2. Solo 36 delle 559 coppie hanno entrambe le esposizioni di almeno 300 s. La durata del dataset catalogato può sommare più esposizioni. Il minimo massimo nei tre gruppi di sorgenti è 5 sul chip 2; S308 ha prodotto quel valore.

Un controllo complementare del chip 1 su 21 esposizioni a campo pieno, per 29 coppie di almeno 300 s, ha trovato un massimo di 14 nel gruppo più piccolo, ancora su S308. Una coppia raggiunge la soglia geometrica solo sommando i due chip. Sono state congelate ic2b01alq e ic2b02frq, da 937 s e 1.289 s, prima del download dei due FLC integrali. Il WCS completo conferma 66 sorgenti distinte, con 24, 20 e 22 nei tre gruppi. Le sorgenti sono disgiunte dal catalogo di calibrazione di 30 Doradus. [Programma HST 12875 su S308](https://www.stsci.edu/hst-program-info/program/?program=12875) · [Colonne del catalogo HST](https://archive.stsci.edu/hst/help/quickcol.html)

| Supporto comune nelle due pose | Chip 1 per gruppo | Chip 2 per gruppo | Totale per gruppo |
|---|---:|---:|---:|
| Geometrico | 17 / 16 / 14 | 7 / 4 / 8 | 24 / 20 / 22 |
| DQ zero, raggio 1,85 pixel | 9 / 9 / 6 | 3 / 2 / 5 | 12 / 11 / 11 |
| DQ zero, raggio 3 pixel | 5 / 7 / 2 | 1 / 1 / 1 | 6 / 8 / 3 |
| DQ zero, raggio 5,6 pixel | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |

Il raggio di riferimento di 3 pixel lascia al massimo 17 sorgenti complessive e solo 3 nel gruppo meno numeroso. Il conteggio combinato era un controllo di fattibilità, con calibrazione fra chip ancora aperta. La coppia è stata esclusa prima della stima fotometrica. La soglia di 20 per gruppo è rimasta quella del protocollo.

Inventario geometrico, proiezione sui due chip e verifica DQ sono stati replicati byte per byte. I due FLC, le risposte MAST e Gaia, gli estratti degli header e le impronte restano su H. I sorgenti pubblicati riusano il selettore Gaia e il controllo DQ congelati. Nessuna prova nativa o chiusura scientifica.
