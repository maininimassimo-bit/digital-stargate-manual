# BKL-046 — Fondo interpolato da altre pose di IC 1805

Su 72 coppie bersaglio-riferimento, 70 hanno una posa ammissibile prima e una dopo il bersaglio, distinte dal riferimento. Le altre due portano ad astensione. Offset e piano sono stimati sulle due pose vicine e interpolati secondo gli orari di acquisizione. Le misure del bersaglio entrano soltanto dopo, nel calcolo dei residui, con geometria e maschera comune fissate.

Il piano interpolato supera il criterio rispetto all'offset interpolato in 37 coppie su 70 sul campo intero. Richiedendo il miglioramento in entrambe le parità e su tutti e quattro i bordi, ne restano 4 su 70. La mediana dei residui mediani sul campo intero è 0,514 ADU per il piano e 0,626 ADU per l'offset. Il fit diretto supera il criterio su tutti e sei i gruppi in 20 coppie su 70, ma usa i valori del bersaglio nella stima e serve soltanto come diagnostica.

Le 980 verifiche di conservazione del segnale iniettato passano. Il modello è congelato prima dell'iniezione, quindi il test verifica che la sottrazione non riassorba il segnale aggiunto, entro la precisione numerica. Le pose vicine condividono la stessa scena, la stessa camera e la maschera geometrica fissata. La prova richiede anche una posa futura. Il fondo ottico assoluto e l'uso operativo in PixInsight restano da qualificare. Zero chiusure scientifiche.
