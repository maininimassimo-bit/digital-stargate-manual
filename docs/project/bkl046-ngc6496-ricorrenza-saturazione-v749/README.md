# BKL-046 — NGC6496, ricorrenza delle scie sature nella visita A9

Sono state acquisite le cinque pose ACS/WFC F606W da 340 secondi della visita A9, verificando lunghezza, ETag e impronta dei primi 65.536 byte contro il manifest preesistente. I cinque FLC completi sono conservati su H: con SHA-256 integrale. L'esecuzione sulle copie d'archivio ha prodotto lo stesso JSON. [Acquisizione](acquisizione.json) · [Protocollo](protocollo.json)

La registrazione Gaia supera la soglia su tutti i dieci chip, con P90 di 0,336–0,437 pixel sui tasselli esclusi. Le componenti del bit di saturazione DQ 256 con estensione verticale di almeno cinque pixel sono 1.415. Di queste, 124 contengono solo i valori DQ 256 o 320. In 123 casi si ottiene un'associazione univoca con una sorgente Gaia entro tre pixel nelle coordinate registrate.

| Numero di pose con scia associata | Sorgenti Gaia |
| --- | ---: |
| 1 | 43 |
| 2 | 18 |
| 3 | 12 |
| 4 | 2 |
| 5 | 0 |

Il risultato identifica 32 sorgenti ricorrenti all'interno di una sola visita. La corrispondenza astrometrica e il flag del rivelatore documentano dove la scia si ripete. Il flusso recuperato resta da verificare con un secondo riferimento breve ammissibile. Nessuna prova PixInsight è stata avviata. [Riscontro per posa e sorgente](riscontro.json) · [Verifica delle pose brevi](../bkl046-ngc6496-riferimenti-fotometrici-v748/README.md)