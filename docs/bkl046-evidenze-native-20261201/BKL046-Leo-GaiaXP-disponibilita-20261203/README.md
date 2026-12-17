# BKL-046 · Disponibilità Gaia XP e controllo BP−RP nel Tripletto

L'archivio ESA restituisce esattamente i 53 identificativi richiesti. Per 19 sono disponibili sia lo spettro continuo sia quello campionato. Sono gli stessi 19 restituiti da GAVO. Gli altri 34 hanno entrambi gli indicatori XP a falso. Il riscontro riguarda Gaia DR3 e gli identificativi della coorte, non la disponibilità in altri cataloghi. [Definizione degli indicatori Gaia DR3](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html)

Come controllo con un riferimento comune a più stelle, si stima un modello lineare fra Gaia BP−RP e colore strumentale nella prima posa di M51, usando le 29 stelle di stima già fissate. I coefficienti sono applicati alle 29 stelle di verifica M51 e alle 50 stelle del Tripletto misurate in tutte le pose. Il secondo gruppo comprende 19 stelle con XP e 31 senza XP.

| Campione del Tripletto | P90 bilineare, pose 1 / 2 / 3 (mag) | Scarto mediano bilineare, pose 1 / 2 / 3 (mag) |
| --- | ---: | ---: |
| Tutte le 50 stelle | 0,101 / 0,133 / 0,105 | +0,034 / +0,024 / +0,029 |
| 19 con XP | 0,121 / 0,108 / 0,134 | +0,046 / +0,033 / +0,049 |
| 31 senza XP | 0,087 / 0,132 / 0,087 | +0,021 / +0,022 / +0,022 |

Lo scarto mediano positivo si osserva anche fra le stelle senza XP. Il confronto usa un indice a banda larga e non qualifica una calibrazione spettrofotometrica. Quattro stelle del Tripletto sono fuori dall'intervallo BP−RP di stima. Le pose M51 e Tripletto provengono dalla stessa notte. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages` e un nuovo `--output` e verifica i VOTable e i rapporti di ingresso mediante SHA-256.
