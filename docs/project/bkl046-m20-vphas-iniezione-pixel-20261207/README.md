# BKL-046 · Iniezione sui campioni nativi VPHAS+

Il test estende l'iniezione grossolana del campo M20. Rilegge i FITS e verifica i valori di partenza alle coordinate native di 23.416 pixel per banda. Valuta il segnale ai centri dei pixel OmegaCAM effettivamente campionati, prima delle due aggregazioni. Usa una PSF gaussiana per CCD, con FWHM derivata dal valore SEEING e dalla scala WCS. Conserva la stessa maschera di confidenza, lo stesso supporto fra bande e le quattro posizioni del test precedente. La linea nota di riferimento è la mediana del segnale iniettato separatamente sugli stessi campioni. I FITS originali restano intatti.

Il protocollo include le scale 48 e 96 pixel ZTF, le tre forme originali, due ampiezze, due scenari del continuo e tre livelli di segnale di riga nella banda r. Dei 288 casi previsti, 204 sono misurabili e 84 hanno meno di 12 pixel grossolani. A scala 96 tutti i 144 casi sono misurabili.

La sola aggregazione con le mediane dà un errore L2 del 6,8–17,7% alla scala 48 e del 5,7–10,5% alla scala 96. La risposta appaiata calcolata sui dati più il segnale differisce dalla mediana del solo segnale, anche a maschera fissa. Con il termine r e i coefficienti ristimati, l'errore dei casi con riga in r è 11,2–22,4% a scala 48 e 10,9–32,9% a scala 96. Nessuno dei 204 casi misurabili rientra nella tolleranza diagnostica del 5% su tutte e tre le misure nei modelli valutati.

Il test applica il segnale prima dell'aggregazione ai pixel campionati e non produce immagini FITS sintetiche complete. La PSF resta un'approssimazione gaussiana e le maschere sono tenute fisse per isolare questo effetto. L'esito lascia aperto il criterio scientifico. Due replay hanno prodotto risultati identici.

Per riprodurre usare `python -I -S -B inietta.py <radice-fonti-BKL046> <scratch> <cartella-FITS-VPHAS> <riscontro-nuovo.json>`.

- [Iniezione sulla griglia grossolana](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b22a339f7a0168f329f1ffdb24c4826e34bdbe9f)
