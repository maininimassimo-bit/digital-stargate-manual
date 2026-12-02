# BKL-046 · NGC 1850 · copertura MUSE nelle singole visite v686

Quattro prodotti MUSE con finestre temporali disgiunte sono stati verificati per individuare una visita con copertura comune. Le date sono le date medie di osservazione dai metadati ESO.

| Data UTC | Corrispondenze Gaia prima → dopo sul controllo | Residuo mediano | Sorgenti coperte e associate |
| --- | ---: | ---: | --- |
| 2019-01-14 | 4 → 70 | 0,091″ | 1488 |
| 2019-03-14 | 4 → 70 | 0,099″ | nessuna |
| 2020-11-21 | 2 → 89 | 0,103″ | 1488 |
| 2021-02-06 | 6 → 96 | 0,105″ | 7952, 1488 |

Gli identificativi abbreviati corrispondono a Gaia DR3 4661271072268077952 e 4661271076597871488. Tutte le registrazioni superano la verifica sulle stelle Gaia escluse dal fit. Per ciascun bersaglio si richiedono 25 pixel finiti nei 5 × 5 centrali e un picco entro 0,20″. Il riferimento 4661271076629345152 ha zero pixel finiti nei 5 × 5 centrali in tutte e quattro le visite. La seconda query TAP centrata sul riferimento ha restituito gli stessi 20 identificativi della query v682, quindi non ha individuato nuovi candidati nel perimetro di quella interrogazione.

La visita 2021-02-06 consente una nuova estrazione della coppia da una singola osservazione; le altre due visite con copertura consentono un controllo temporale della sola sorgente 1488. Il confronto con il cubo combinato v683 va interpretato considerando la possibile condivisione di esposizioni. Questa prova misura astrometria e copertura del continuo a 517–519 nm, mentre la qualificazione dei singoli filtri e la misura dei rapporti spettrofotometrici restano da eseguire.

## Riproduzione

Usare verifica-epoche.py con la radice dell'archivio BKL-046, la directory v686 contenente i quattro ritagli di campo, il percorso delle dipendenze Python e un indice da 1 a 4. Per il campo si usa ESO SODA, CIRCLE 77.1675 -68.7608 0.008 e BAND 5.17e-7 5.19e-7 in metri. Tutte le impronte delle quattro acquisizioni sono nello script. Due esecuzioni per visita hanno prodotto gli stessi risultati. I ritagli spettrali utili sono elencati con query e impronte in ritagli.json.

[Accesso SODA dell'archivio ESO](https://www.eso.org/cms/eso-data/programmatic-access.html)
