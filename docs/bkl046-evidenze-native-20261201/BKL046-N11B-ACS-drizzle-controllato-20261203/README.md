# BKL-046 · Drizzle controllato di N11B sugli stessi FLC

Per l'unica sorgente Gaia con due esposizioni accettate per visita in F658N e F660N, il controllo usa gli stessi otto FLC, le stesse maschere DQ e pesi uguali per ogni pixel valido. Usa il kernel Square, due scale comuni (0,025″ e 0,05″), due valori di pixfrac (0,7 e 1,0), due fasi del reticolo e due centraggi. La conversione da conteggi a tasso riproduce il valore atteso su un campo sintetico uniforme.

Tutte le 16 configurazioni per banda hanno copertura sufficiente in entrambe le visite. La frazione del flusso entro 0,10″ rispetto al riferimento di 0,25″ aumenta nella visita 02 in tutte le configurazioni.

| Banda | Intervallo della differenza visita 02 meno 01 |
|---|---:|
| F658N | da +5,54 a +7,41 punti percentuali |
| F660N | da +5,32 a +7,40 punti percentuali |

Il controllo varia il ricampionamento mantenendo fissi gli ingressi. I mosaici HLA originali usano altre versioni di calibrazione e pesi, e il confronto non riproduce integralmente la loro pipeline. Il campione resta limitato a una sorgente e non qualifica un kernel PSF empirico.

Per riprodurre, usare verifica.py con una directory nuova, i runtime Astropy/NumPy e drizzle per Windows e la radice dell'archivio. I componenti eseguibili e gli FLC vengono riletti per impronta. [Documentazione del motore drizzle](https://spacetelescope-drizzle.readthedocs.io/en/latest/api/drizzle.resample.Drizzle.html).