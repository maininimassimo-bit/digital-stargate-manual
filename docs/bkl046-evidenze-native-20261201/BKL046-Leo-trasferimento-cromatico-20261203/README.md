# BKL-046 · Trasferimento dello zero cromatico da M51 al Tripletto del Leone

Dei 53 riferimenti Gaia comuni alle tre pose del Tripletto, 19 hanno uno spettro campionato nel catalogo GAVO consultato. Tutti e 19 superano i controlli RAW per misura diretta e bilineare. Gli identificativi sono disgiunti dal campione M51. Si applicano gli zeri fissati sulla prima posa M51 con il profilo di laboratorio EOS 6D, a pendenza unitaria. Tutte le stelle del Tripletto sono riservate alla verifica. I 19 spettri disponibili non raggiungono il minimo previsto per suddividere anche il campo del Tripletto in gruppi indipendenti di calibrazione e verifica. [Gaia XP di GAVO](https://dc.g-vo.org/tableinfo/gdr3spec.spectra)

| Posa | P90 diretto / bilineare (mag) | Intervallo appaiato P05–P95, bilineare meno diretto (mag) |
| --- | ---: | ---: |
| 1 | 0,1186 / 0,1157 | −0,0451 a +0,0255 |
| 2 | 0,1179 / 0,1189 | −0,0303 a +0,0054 |
| 3 | 0,1976 / 0,1232 | −0,1064 a −0,0060 |

Con lo zero trasferito, il residuo mediano è positivo in tutte le pose per entrambi i metodi, fra +0,040 e +0,060 mag. Il ricampionamento appaiato mostra un vantaggio del bilineare nella terza posa. Nelle altre due, gli intervalli comprendono zero. Le pose appartengono alla stessa notte e condividono le stelle. Restano da verificare la risposta ottica effettiva, l'origine dello scarto tra campi e il trasferimento su un'altra notte. Zero avvii di PixInsight e zero chiusure scientifiche.

Il VOTable è custodito con le copie su storage. Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output` e verifica i dati, il codice e i rapporti di riferimento mediante SHA-256.
