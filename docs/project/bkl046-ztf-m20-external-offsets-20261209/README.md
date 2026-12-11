# BKL-046 | M20 con correzioni fotometriche stimate in altri campi

Le correzioni già stimate nel Cigno e in Orione sono applicate separatamente alle immagini M20. Si mantiene lo zero nominale M20, stimato dalle stelle isolate già fissate, e si confrontano le larghezze predefinite 0,90 e 1,10 con la PSF nominale 1,00. Si riproduce integralmente il rapporto originale delle coppie prima di calcolare gli scarti. Il fitter verifica le PSF centrali IRSA con le impronte e i log originali. I fattori e le correzioni esterne sono già fissati quando iniziano i fit M20.

Delle 29 coppie di partenza, 23 hanno entrambe le componenti misurabili a tutte e tre le larghezze in tutte e dieci le visite. Per le fasce 2–3″, 3–4,5″ e 4,5–6″ restano rispettivamente **5, 5 e 13 coppie**. Il campione supera le soglie di 12 coppie totali e tre per fascia.

| Donatore della correzione | Larghezza | Coppie con minore scarto rispetto alla PSF nominale | Delta mediano rispetto alla PSF nominale | Delta mediano nella fascia 2–3″ |
| --- | ---: | ---: | ---: | ---: |
| Cigno | 0,90 | 13/23 | −0,00171 mag | −0,00368 mag |
| Orione | 0,90 | 14/23 | −0,00949 mag | −0,02532 mag |
| Cigno | 1,10 | 10/23 | +0,00572 mag | +0,03947 mag |
| Orione | 1,10 | 9/23 | +0,01577 mag | +0,04952 mag |

I valori sono mediane per coppia dei delta fra gli scarti assoluti della magnitudine totale, dopo aggregazione delle dieci visite per coppia. A 0,90 migliorano quattro coppie su cinque nella fascia stretta per ciascun donatore, a 1,10 una su cinque. Nella fascia più ampia il segno a 0,90 cambia secondo il donatore. Il campo M20 è distinto dai campi donatori e i suoi dati erano già stati usati in precedenti confronti fotometrici. Il risultato è descrittivo e lascia aperte la conferma prospettica, l'accuratezza assoluta e la verifica nativa.

Per riprodurre usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B` con `misura.py`, passando in ordine M20-Coppie-PS1-Osservate, M20-Coppie-PS1-PSF-Donatori, il riscontro M20-Coppie-PS1-Contrasto-Fotometrico, il riscontro Scambio-Zero-Campi, M20-Censimento-Regione-Ampia, M20-PSF-Stelle-Reali/fonti, M20-Recupero-IRSA-Alternativo e un nuovo output. Due esecuzioni hanno prodotto lo stesso JSON. [Correzioni congelate dei donatori](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/d14e4fb095c9a3f8dcbc938491cd73ab877e8117) · [Misure M20 originali](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b17cc2ffc8b2965b749bf9b63c2a189cc65afd35)
