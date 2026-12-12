# BKL-046 · Errore di registrazione delle coppie ACS di Orione

Le stesse coppie F658N e la stessa selezione congelata del confronto in apertura forniscono 17 sorgenti nelle pose da 150 s e 5 nelle pose da 509 s. Per ogni sorgente è stata rimisurata la posizione nelle due esposizioni con il WCS del chip e il centro sul rivelatore. La previsione iniziale porta il centro della prima esposizione nel cielo della seconda. La previsione corretta aggiunge la traslazione mediana Est–Nord stimata dalle altre sorgenti della coppia, escludendo sempre quella valutata.

| Coppia | Mediana senza correzione | Mediana con correzione | P90 senza correzione | P90 con correzione | Sorgenti migliorate |
|---|---:|---:|---:|---:|---:|
| 150 s | 3,68 mas | 2,72 mas | 5,50 mas | 6,40 mas | 11/17 |
| 509 s | 9,38 mas | 2,18 mas | 11,68 mas | 5,44 mas | 5/5 |

Ho propagato il solo spostamento del centro direttamente sul rivelatore della seconda esposizione, con la stessa mappa PAM, lo stesso fondo e lo stesso raggio. Per ciascuna sorgente la misura di riferimento usa il centro misurato sulla seconda esposizione. A 0,10″ la variazione assoluta mediana passa da 0,266% a 0,180% per la coppia da 150 s e da 1,523% a 0,177% per quella da 509 s. Nella coppia breve la correzione aumenta il P90 dello scarto in apertura a 0,10″, da 0,885% a 1,156%. A 0,25″ rimane un massimo del 2,370% dopo la correzione. La variazione massima passando da 48 × 48 a 96 × 96 suddivisioni è 0,065 punti percentuali. Tutte le aperture del campione ammesso hanno copertura ai tre centri valutati.

La selezione riusa due coppie, con tre sorgenti in comune. Le misure includono errore di registrazione, rumore del centro e variazioni del profilo tra pose. Occorrono altre stelle, altre visite e una propagazione dedicata degli errori del centro per separare questi termini. Non è stato eseguito Drizzle in questo confronto. Resta aperto il confronto nativo a scala comune dopo ammissione R4.

## Rettifica delle coordinate

Il campo skyIcrs del precedente riscontro su Orione contiene i valori numerici di ascensione retta e declinazione del WCS nativo FK5. Il codice della misura originaria conservava correttamente l'oggetto con il suo sistema di coordinate durante proiezioni e fotometria. I ratei sul rivelatore sono stati riprodotti dai FLC. Interpretare i due numeri come ICRS produce un errore di 0,02874″ circa nel campione. Il nuovo riscontro indica il sistema nativo e conserva anche le coordinate trasformate esplicitamente in ICRS. [Trasformazioni di coordinate Astropy](https://docs.astropy.org/en/stable/coordinates/transforming.html)

Per riprodurre, usare verifica.py con radice archivio, file di uscita nuovo e directory del runtime Astropy/NumPy. Il codice rilegge le impronte del protocollo, dei quattro FLC, delle PAM e del riscontro precedente. Due esecuzioni hanno prodotto lo stesso file.
