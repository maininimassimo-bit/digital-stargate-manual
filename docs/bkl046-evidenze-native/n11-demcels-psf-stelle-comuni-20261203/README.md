# BKL-046 · Nuclei stellari nelle bande DeMCELS di N11

Il fit gaussiano circolare già usato a 30 Doradus è stato riapplicato ai 36 ritagli N11 con impronte verificate. Dalle quattro regioni Gaia sono state selezionate dieci stelle tra G 16 e 19,5 con il vicino Gaia più prossimo ad almeno 3″. Le sovrapposizioni delle tessere danno 18 combinazioni stella–tessera. N11C non fornisce stelle che rispettino questa selezione.

Otto combinazioni, riferite a cinque stelle distinte, superano i controlli in N662. Le stesse otto passano anche in entrambe le immagini r e in entrambe N673. In tutte le coppie, i nuclei in r e N673 risultano più larghi che in N662. N662 misura da 0,88″ a 1,03″.

| Prodotto | Differenza di FWHM rispetto a N662 nelle otto coppie |
| --- | ---: |
| r 8 s | da +0,06″ a +0,33″ |
| r 60 s | da +0,12″ a +0,30″ |
| N673 60 s | da +0,14″ a +0,41″ |
| N673 800 s | da +0,14″ a +0,32″ |

Nel prodotto con continuo sottratto, nessuna delle 18 combinazioni fornisce un nucleo accettato, né per un picco positivo né invertendo il segno per cercare un residuo negativo. Le differenze misurate delimitano una futura prova di sensibilità alle larghezze delle bande. La PSF del prodotto finale resta da qualificare. Il fit misura solo il nucleo circolare, con posizioni Gaia all'epoca di riferimento e tessere che condividono stelle. PixInsight è rimasto chiuso.

Per riprodurre usare `verifica.py` con cartella di uscita, runtime con NumPy e Astropy, cartella contenente SciPy e radice dell'archivio coordinatore. Il verificatore controlla i manifest, i FITS, la risposta Gaia e la funzione di fit usata a 30 Doradus.
