# BKL-046 · Bilancio di rumore nelle aperture stellari RAW di M51

Il controllo usa le misure dirette red e blue sulle tre pose. Ricava il rumore del fondo dai valori già fissati per le aperture, include la varianza approssimata della mediana dell'anello con il minimo di 40 campioni ammessi e aggiunge il rumore fotonico della sorgente con il guadagno condizionale dei flat. Si assumono indipendenti i campioni RAW fra canali e pose. Gli scarti comuni fra pose si stimano su 29 stelle e si valutano sulle altre 29.

| Coppia | Deviazione standard prevista, mediana fondo / totale (mag) | P90 assoluto osservato (mag) | P90 dopo normalizzazione fondo / totale |
| --- | ---: | ---: | ---: |
| 1–2 | 0,0374 / 0,0502 | 0,1563 | 2,36 / 1,90 |
| 1–3 | 0,0384 / 0,0511 | 0,1065 | 3,06 / 2,07 |
| 2–3 | 0,0393 / 0,0524 | 0,1673 | 2,35 / 1,98 |

Il termine fotonico avvicina la scala prevista agli scarti. Nella distribuzione normale standard il P90 assoluto è 1,645. I P90 osservati sono più alti nella serie e restano tali con le estremità del guadagno ricavate dalle coppie flat. Le tre coppie condividono pose e stelle e ciascuna usa soltanto 29 misure di verifica. Il confronto non assegna la differenza residua a una causa specifica. Restano aperti campionamento per parità, risposta locale e propagazione nel prodotto nativo. Le pose brevi usate per il guadagno durano 0,2 s. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages` e un nuovo `--output` e verifica i tre rapporti di ingresso tramite SHA-256.
