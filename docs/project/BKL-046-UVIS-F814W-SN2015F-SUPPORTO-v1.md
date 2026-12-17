# BKL-046 · UVIS F814W, effetto della selezione delle aperture in SN 2015F

Il controllo riproduce esattamente i punteggi del [confronto appaiato](BKL-046-UVIS-F814W-SN2015F-VISITE-v1.md) e misura la copertura su tutte le aperture di verifica supportate nella griglia nativa di ciascuna visita. Il secondo insieme usa la propria griglia e quindi non costituisce il complemento dell'insieme riproiettato. I quattro FITS e i modelli esterni sono gli stessi. Nessun coefficiente è ricalibrato.

| Raggio | Visita 1 intera | Visita 1, fuori dal campione appaiato | Visita 2 intera |
| --- | ---: | ---: | ---: |
| 3 px | 249/259 | 164/171 | 242/250 |
| 5 px | 283/306 | 194/210 | 256/275 |
| 9 px | 296/310 | 194/200 | 255/269 |

Per il modello condizionato al gradiente calibrato su SN 2009ib, la copertura a 5 px resta sotto il 95% sulle griglie intere di entrambe le visite. La prima visita resta sotto il 95% anche sulle aperture escluse dall'appaiamento. Limitando il riepilogo a blocchi con almeno cinque aperture, i minimi osservati a 5 px sono 76,9% su 28 blocchi nella prima visita e 60,0% su 31 nella seconda. I blocchi sono descrittivi e appartengono allo stesso campo.

Il modello di NGC 2808 a 5 px copre 301/306 e 271/275, con semiampiezze mediane di 262 e 225 elettroni contro 183 e 155 del modello SN 2009ib. Il modello Omega copre tutte le aperture osservate con semiampiezze di 482 e 410 elettroni. La scelta del modello richiede una soglia di larghezza scientificamente motivata e verifica su campi esterni ulteriori. Il rapporto conserva i risultati dei quattro modelli. NOISE_FLUX/3 resta aperto. Zero prove native e zero chiusure scientifiche.

| Artefatto | SHA-256 |
| --- | --- |
| Fascicolo su H | dbdfe289c04507c1933449416da756455d8fcd7f56b2e7c165ff0915968297c8 |
| Rapporto, riprodotto byte per byte | b68127e43bac5afd50ffadc5978dd278505966e3c673cb581af1e3d6b46acc8f |
| Protocollo | e1fba7fc9d1f2278381898ca1f5db1c9d6a8ea0302c8d5380153bdd2ffb0f0e0 |
