# DECam S12 · ricerca e controllo di una rampa di esposizione

Interrogare l'archivio NOIRLab per dome flat r grezzi. Fissare i
due programmi di calibrazione del 13 e 15 luglio 2014 con la stessa
sigla 2013A-9999 e le due pose disponibili a 1, 4, 8, 12 e 24 s per
notte. Salvare la selezione prima di leggere i pixel. Estrarre
soltanto l'header primario e il CCD S12.

Applicare la stessa sottrazione dell'overscan per riga del controllo
v521. Per ciascun amplificatore, usare i blocchi centrali da 16 × 16
pixel, distanti almeno 256 px dal bordo del CCD. Accettare un blocco
con almeno 231 pixel positivi e con segnale grezzo sotto 30.000 ADU.
Richiedere almeno l'80% di copertura su entrambi gli amplificatori e
in entrambe le pose di una coppia. Conservare tutti i rifiuti.

Riportare il livello mediano dei blocchi, la copertura e la differenza
relativa fra le due letture della stessa durata. Per ogni notte e
amplificatore stimare il numero di condizionamento del disegno
`[1, livello misurato / livello medio]` sulle sole coppie accettate.
Riportare la copertura d'intersezione sulle stesse pose. Queste
misure qualificano la rampa come ingresso per un successivo confronto
di modelli. La dipendenza della durata dall'ora e l'eventuale deriva
della sorgente di cupola restano da controllare.
