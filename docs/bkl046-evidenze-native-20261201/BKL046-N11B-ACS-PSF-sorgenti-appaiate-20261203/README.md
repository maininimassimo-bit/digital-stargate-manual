# BKL-046 · Larghezze di sorgenti appaiate nelle immagini ACS di N11B

Il calcolo riproduce le otto mediane per immagine e le mediane delle due sorgenti comuni a tutte le immagini. Misura poi la differenza di larghezza sulle sole sorgenti che passano i controlli in ciascuna coppia di immagini, senza richiedere che passino nelle altre sei. Il confronto conserva le singole misure e la sensibilità all'eliminazione di una sorgente.

| Banda | Sorgenti comuni alle due visite | Mediana appaiata della differenza visita 02 meno 01 | Differenza tra mediane su campioni diversi |
|---|---:|---:|---:|
| F550M | 15 | −0,0242″ | −0,0200″ |
| F658N | 6 | −0,0255″ | −0,0167″ |
| F660N | 8 | +0,0077″ | +0,0126″ |
| F814W | 9 | +0,0047″ | −0,0049″ |

Le sei sorgenti appaiate F658N misurano tutte una larghezza minore nella visita 02. In F814W l'appaiamento cambia il segno rispetto alle mediane per immagine e la mediana appaiata resta positiva togliendo una sorgente alla volta. Questi risultati dipendono dalla selezione di sorgenti compatte e dal fit gaussiano. Il campione comune di due sorgenti e la mancanza di un controllo indipendente sulla saturazione lasciano aperta la stima di un kernel PSF empirico.

Eseguire verifica.py con Python 3.12 passando riscontro.json della diagnostica PSF e un nuovo percorso di uscita. Nessuna prova nativa eseguita.