# BKL-046 — Correzione differenziale congiunta del fondo celeste M20

Il test mantiene le 154 celle del protocollo in coordinate celesti, il supporto DQ zero, le quattro visite normalizzate tramite MAGZP e i quattro settori esclusi a turno. Confronta le sei differenze tra visite senza correzione, con sei piani affini separati e con un piano per visita stimato congiuntamente sulle sei differenze. L’ultimo metodo impone somma zero ai coefficienti tra visite, preservando la media delle pose e lasciando indeterminato il fondo comune assoluto.

Il piano congiunto riduce il P90 dell’errore fuori campione in 24 confronti su 24 rispetto alle differenze non corrette e in 15 su 24 rispetto ai piani separati. Il residuo di chiusura dei cicli, circa 0,10–0,12 DN nelle previsioni separate, scende sotto 3×10⁻¹⁴ DN nel modello congiunto. La chiusura deriva dal vincolo del modello. I confronti riusano le stesse visite e i settori non sono repliche indipendenti.

Con il segnale sintetico identico in tutte le visite normalizzate, la misura prima e dopo la correzione coincide per ogni visita entro 10⁻⁹ DN-cella. La prova verifica questa proprietà per entrambe le posizioni fissate. Se il segnale è presente solo nella seconda visita, vi resta il 79,18% nella posizione centrale e il 99,61% nella posizione spostata. Nella posizione centrale le altre tre visite ricevono ciascuna un contributo spurio di circa il 6,9–7,0% della risposta iniettata. La media resta conservata in entrambi i casi, quindi la media da sola non rileva questa redistribuzione.

La prova copre l’allineamento differenziale e il rischio per segnali variabili. Restano aperti la calibrazione del fondo assoluto, la risposta a differenze reali di PSF o di calibrazione tra visite e il collaudo PixInsight.

Riproduzione. `misura.py` riceve la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti e del precedente modello sul cielo, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `2d77ab848dd586d14c549d65344980170ff2e94d8b8420985360a194e72e5db9`.
