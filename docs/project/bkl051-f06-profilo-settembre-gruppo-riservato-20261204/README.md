# BKL-051 F06 · Profilo per riga dei dark di settembre, un gruppo alla volta riservato

Il verificatore rilegge i 20 dark originali del 16 settembre 2026 e controlla le impronte del file e dell'header. Per ogni posa sottrae la mediana delle altre quattro pose del gruppo, calcolata per pixel, e proietta il profilo per riga risultante sulla media dei profili delle prime pose degli altri tre gruppi. Le cinque pose del gruppo riservato non contribuiscono al profilo di riferimento con cui sono ordinate.

| Variante | Gruppi in cui la prima posa ha la proiezione più alta | Rango della prima posa negli altri gruppi |
| --- | ---: | --- |
| Tutte le 2.160 righe | 3/4 | Green, seconda |
| Escludendo 64 righe per bordo | 3/4 | Green, seconda |
| Escludendo i bordi e sottraendo la media locale ogni 64 righe | 0/4 | Ranghi 3, 4, 3 e 3 |

La ricorrenza è quindi osservabile anche senza riusare i bias di ottobre come riferimento. Il risultato dipende dalla componente rimossa sottraendo le medie locali per blocchi di righe. Le 625 riassegnazioni delle etichette sono una sensibilità descrittiva. I tempi fra le pose storiche separano già i primi fotogrammi dagli altri, quindi da questa serie non si può isolare l'effetto dell'ordine da quello della pausa, della durata di posa o della riconnessione. [Confondimento tra ordine e pausa](../../bkl046-evidenze-native-20261201/BKL051-F06-confondimento-ordine-pausa-20261204/README.md)

Due riletture hanno prodotto lo stesso rapporto su K, SHA-256 ac1a957b55ba1f21220e9dfac02d971a68801478b6cd976f44cb1571caa54524. Il verificatore accetta la directory del runtime con NumPy e un nuovo percorso JSON di uscita. Restano necessari il seriale attestato, gli originali controllati e i log della camera. Nessun master operativo o filtro di esclusione è stato ricavato da questa prova. Zero esecuzioni native e zero chiusure scientifiche.
