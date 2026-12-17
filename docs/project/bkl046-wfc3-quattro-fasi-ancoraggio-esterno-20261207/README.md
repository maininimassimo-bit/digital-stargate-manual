# 47 Tuc · Verifica del banco subpixel con riferimento di una visita distinta

Il confronto usa un riferimento WFC3 F606W separato di circa 2,2 giorni, lasciando invariato il banco delle quattro pose GO-11444. L'astrometria del confronto tra visite è riprodotta byte per byte. I vettori usano le stesse sorgenti nella coppia di pose, con moto proprio e parallasse considerati nel confronto precedente, poi vengono espressi nel piano della prima posa del banco.

Sul chip UVIS1, le tre pose ammesse separatamente hanno solo 13 stelle comuni, sotto la soglia fissata di 20. Si usa la prima coppia con 167 stelle. Sul chip UVIS2, solo la prima coppia è ammessa, con 144 stelle comuni. Le altre due pose del banco mantengono le fasi nominali.

| Chip | Punti nominali sopra soglia | P10, mediana, P90 con fixed7 e correzione di traslazione | Scenari con almeno un punto perso |
| --- | ---: | --- | ---: |
| UVIS1 | 37 su 78 | 33, 35, 37 | 155 su 167 |
| UVIS2 | 44 su 86 | 39, 44, 48 | 95 su 144 |

I quantili del conteggio ripetono quelli ottenuti usando il riferimento interno alla visita. Il risultato riguarda la stessa coppia e lo stesso campo. L'ancoraggio differente conferma la sensibilità sul supporto già congelato. Servono ancora copertura congiunta delle quattro pose e un banco di dither indipendente. Il riscontro conserva gli esiti di tutti e tre i metodi di centratura, con e senza correzione di traslazione. Due esecuzioni hanno prodotto lo stesso JSON.

Per riprodurre, passare a propaga.py la directory del confronto tra visite, quella delle fasi, quella dei pesi, le dipendenze Astropy 7.2.0 e la directory di lavoro, in quest'ordine. La riproduzione legge i FITS e il catalogo dalle copie locali già sigillate.
