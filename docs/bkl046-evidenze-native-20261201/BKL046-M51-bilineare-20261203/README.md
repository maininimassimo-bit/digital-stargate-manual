# BKL-046 · Ripetibilità del colore dopo interpolazione bilineare su M51

Il confronto usa le 58 stelle comuni delle tre pose Canon EOS 6D, con gli stessi centroidi e la stessa apertura di 6 pixel e lo stesso anello di fondo di 9–13 pixel. Il programma riproduce byte per byte il rapporto delle misure dirette. Interpola separatamente rosso e blu sulla griglia nativa in ciascuna posa, senza registrazione o combinazione tra pose. I controlli sintetici verificano l'esattezza su un campo affine per entrambe le parità, la sottrazione di un fondo costante e il rifiuto di un campione saturo con peso positivo.

| Coppia | P90 diretto (mag) | P90 bilineare (mag) | P05–P95 dello scarto bilineare meno diretto (mag) |
| --- | ---: | ---: | ---: |
| 1–2 | 0,1510 | 0,1161 | −0,0672 a −0,0064 |
| 1–3 | 0,1246 | 0,0847 | −0,0610 a −0,0050 |
| 2–3 | 0,1298 | 0,1177 | −0,0344 a +0,0210 |

Gli intervalli derivano da 4.096 ricampionamenti appaiati per stella, condizionati alle tre pose. Il P90 diminuisce in tutte le coppie osservate. Per la coppia 2–3 l'intervallo comprende zero e diminuisce l'errore assoluto in 29 stelle su 58. L'esito riguarda la ripetibilità del colore strumentale nella serie M51. Restano aperti l'accuratezza rispetto a Gaia XP e il confronto tra ricostruzioni da più pose su una griglia comune. Zero avvii di PixInsight e zero chiusure scientifiche.

Per ripetere, fornire a `verifica.py` le directory dei dati, dei pacchetti Python e delle DLL Visual C++ con `--sources`, `--packages` e `--vc`, e indicare un nuovo `--output`. Il programma usa il wheel e i risultati del confronto diretto già archiviati, con impronte fissate.
