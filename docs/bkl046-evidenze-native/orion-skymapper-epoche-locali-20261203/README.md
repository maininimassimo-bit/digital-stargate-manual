# BKL-046 · Seconda epoca SkyMapper locale in Orion

Il controllo usa le stesse tre maschere di sottotessere, le stesse quattro esposizioni DECam e la stessa esclusione per colonne usati nel confronto precedente. Aggiunge un'epoca SkyMapper per regione già presente nei vettori archiviati. L'epoca aggiuntiva del centro è 20161127150000 sul CCD 14. Quella periferica è 20160911182235 sul CCD 13. L'epoca di riferimento è 20151231124802, sul CCD 10 al centro e sul CCD 13 in periferia. Il codice verifica entro 10⁻¹² tutte le coppie della precedente epoca di riferimento, sia nei dati grezzi sia nei residui.

| Seconda epoca locale | Intervallo delle mediane di Spearman fra strumenti, grezzo | Dopo il controllo del fondo lineare |
| --- | ---: | ---: |
| Centro | −0,964 a −0,383 | +0,690 a +0,967 |
| Periferia | +0,702 a +0,917 | +0,786 a +0,976 |

La seconda epoca centrale riproduce il cambio di segno in tutte e tre le zone, usando le stesse esposizioni DECam. Tra le due epoche SkyMapper centrali la correlazione rimane positiva, ma passa da +0,917–+0,976 nei valori grezzi a +0,467–+0,500 nei residui. In periferia i residui SkyMapper mantengono correlazioni comprese tra +0,952 e +1,000. Il JSON conserva le correlazioni per coppia e per zona.

Le due epoche aggiuntive sono diverse e non costituiscono una seconda coppia appaiata centro–periferia. Le zone riutilizzano le stesse esposizioni e il numero di sottotessere per zona è 8–9. Il risultato stabilisce la ripetizione del cambio di segno nel campione centrale e lascia aperta l'origine del gradiente. Nessuna prova nativa o chiusura scientifica.

## Riproduzione

Passare al verificatore, nell'ordine, i due script `verifica.py` dei fascicoli ripetibilità e gradienti appaiati, i rispettivi `riscontro.json` nello stesso ordine, `diagnostica.json` del confronto centrale, `riscontro.json` del confronto a scala comune e un nuovo percorso di uscita. Le impronte dei sei ingressi sono fissate nello script e riportate nel JSON.

