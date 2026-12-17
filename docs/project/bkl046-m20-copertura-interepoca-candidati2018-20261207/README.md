# BKL-046 · Due nuovi pixel M20 interepoca da un'esposizione del 31 luglio 2018

La ricerca pubblica IRSA sul campo 282, CCD 08 Q1, restituisce 312 esposizioni del 2018 con i filtri fissati, 303 assenti dal campione. Una sola è di una notte prima esclusa, l'8 maggio. La misura del ritaglio e della maschera non aggiunge pixel interepoca. La visita ha una larghezza stellare equivalente mediana di circa 3,192″.

La migliore esposizione per seeing di archivio tra quelle ancora non usate di notti già rappresentate è 20180731245995. Il suo ritaglio e la maschera completa corrispondono in identità e WCS. La PSF empirica equivalente è 2,366″ in mediana. Con lo stesso kernel a 4″ e la stessa regola di maschera l'esposizione recupera due pixel SHASSA, (792,119) e (805,114), distinti da quello aggiunto dalla visita 20190828201470. Il limite inferiore dell'unione è quindi 250 pixel, con almeno un'osservazione per campione per ciascun anno. Il 31 luglio resta la stessa notte del campione precedente.

Le due valutazioni di ogni candidata restituiscono lo stesso SHA-256. Si tratta di una verifica mirata dei pixel del deficit. Il supporto completo va ricostruito sulle visite aggiornate e la fotometria appaiata va poi eseguita sul supporto risultante. Nessuna prova nativa o chiusura scientifica.

Riproduzione su DSG-Shared con `misura.py O:\ <cartella-visite>` e `misura-luglio.py O:\ <cartella-visite>`. Gli archivi H/K includono entrambi i nuovi ritagli, le maschere e la risposta IRSA dei metadati.

- [API IRSA ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html)