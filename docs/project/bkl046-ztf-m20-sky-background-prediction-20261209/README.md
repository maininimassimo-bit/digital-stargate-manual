# BKL-046 — Previsione del fondo celeste e risposta diffusa in M20

Il test usa le 154 celle del riscontro sul cielo, confermate negli stessi quattro settori con 42, 31, 34 e 47 celle. Le quattro visite ZTF del 2018 restano in due coppie cronologiche disgiunte. Ogni cella contiene la mediana delle differenze fra pixel proiettati sulla stessa porzione di cielo, con lo stesso supporto finito e DQ zero. Il calcolo conserva il risultato in DN originali e dopo il riallineamento allo zero point MAGZP della prima visita.

Il modello costante, il piano affine e il polinomio di secondo grado sono stimati sugli altri tre settori. Il piano riduce il P90 dell’errore fuori campione rispetto alla costante in sei confronti su otto, sia prima sia dopo il riallineamento fotometrico. Il quadratico migliora rispetto al piano in cinque confronti su otto. Il vantaggio cambia da settore a settore.

Per la prova di conservazione si inietta un segnale diffuso ellittico da 4 DN prima della mediana dei pixel. Si confrontano la mediana prima e dopo l’iniezione e la risposta residua dopo la stima del fondo. La misura del flusso è relativa alla somma delle risposte delle celle entro due sigma. L’apertura centrale include 28 celle, quella spostata 15.

| Modello | Risposta centrale conservata, due coppie | Risposta spostata conservata, due coppie |
| --- | ---: | ---: |
| Costante | 81,77–81,87% | 99,80–99,81% |
| Affine | 72,13–72,26% | 99,46–99,49% |
| Quadratico | 60,30–60,51% | 98,28–98,31% |

Nessun modello rispetta la tolleranza del 10% sull’iniezione centrale. Tutti la rispettano nella posizione spostata. Una previsione più precisa del fondo fuori campione può quindi coincidere con una risposta più attenuata al segnale esteso. Il test valuta il fondo a parità di porzione di cielo e la recuperabilità di una forma sintetica. Restano aperti il collaudo nativo, la calibrazione astrofisica assoluta e il criterio sul guadagno del rivelatore.

Per riprodurre, eseguire `misura.py` passando la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec e del controllo DQ in coordinate celesti, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `e7f141e437d1330706d7b95ea548b0b8500ea6ab4a0e8c222436da1edc8f28bb`.
