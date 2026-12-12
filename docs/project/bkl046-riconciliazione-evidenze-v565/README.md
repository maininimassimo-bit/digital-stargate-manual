# Matrice BKL-046, aggiornamento delle evidenze v565

La matrice collega 23 dossier, da v542 a v564, ai criteri BKL-046 vigenti. I 98 file pubblicati coincidono byte per byte con le copie sullo storage fisico secondo dimensioni e identificativi dei blob nell’albero Git del commit `e26973d96f0057f0614fbac6fdd17c8cfb352d20`. Ogni riga riporta anche lo SHA-256 locale. La verifica della matrice è stata ripetuta due volte con output identico.

| Asse | Evidenza verificata | Condizione aperta |
| --- | --- | --- |
| NOISE_FLUX/1 | Sei visite e 256 sorgenti di verifica per raggio. Sul fondo, fra programmi, 8/12 con covarianza e 11/12 con fattore diretto. Sulle sorgenti, 0/6 con kernel applicato al fondo e 2/6 con fattore scalare applicato al fondo. Sulle sorgenti ricampionate, 0/6 con propagazione della covarianza indotta. | Incertezza fotometrica validata su osservazioni indipendenti e prova PixInsight ammessa da R4. |
| SATURATION_BLEND/3 | I 28.396 pixel DQ 3 raggiungono la soglia del grezzo prima dell’overscan e scendono sotto quella del prodotto calibrato. Nelle verifiche delle pose di riferimento il P95 della calibrazione spaziale è tra 9,19% e 60,23%. | Riferimenti di flusso con calibrazione verificata e prova del recupero con incertezza nel dominio congelato. |
| Riproducibilità e consegna | Il caso v519 è stato riprodotto due volte da GitHub, 12 ingressi NOIRLab e sei wheel PyPI verificati. | Trasferimento integrale su GitHub e perimetro di ridistribuzione della conoscenza storica. |

Restano aperti 25 assi, sette famiglie e 19 criteri finali Owner, con zero chiusure scientifiche. La matrice preserva gli stati v514 e v541. I totali di 4.920 requisiti e 14.521 criteri di tracciamento sono ereditati. L’aggiornamento verifica i nuovi dossier nel perimetro indicato e lascia in vigore i criteri originari dell’intero studio.

Per ripetere la verifica si usano le copie elencate in `indice.txt`, le matrici v514 e v541 archiviate e l’albero Git ricorsivo `040632df1f1b158915747be9e720ec168a6c3822`, salvato localmente come `albero.json`. Il programma `riconcilia.py` verifica le impronte e genera la matrice. SHA-256 di `matrice-v565.json` `cb36d6bb86de8faf3785937ed01e17965ba081100d48aed8e112b22a10230986`.
