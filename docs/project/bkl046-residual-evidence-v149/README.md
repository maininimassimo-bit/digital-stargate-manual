# BKL-046 — Replica astrometrica LMC con controllo della provenienza

Il protocollo, fissato prima dell'esecuzione, esamina tutti e nove i FLC aggiuntivi delle due visite già acquisite. Per ogni estensione SCI richiede un unico HDRLET Gaia EDR3 con gli stessi HDRNAME, WCSNAME e numero di corrispondenze. Verifica inoltre che lo scostamento massimo su 63 punti, con le distorsioni incluse, sia al più 0,001 pixel. Questa tolleranza verifica l'identità numerica delle soluzioni.

| Visita | SCI esaminati | Ammessi al confronto | Esclusi |
| --- | ---: | ---: | ---: |
| GO-11444, 2009 | 10 | 5 | 5 |
| GO-17905, 2026 | 8 | 0 | 8 |

Nelle cinque esposizioni del 2009 la prima estensione SCI coincide entro la precisione numerica. Nelle seconde estensioni lo scarto massimo è 15,65–15,75 pixel nonostante i conteggi concordi. Nelle otto estensioni del 2026 i conteggi differiscono e lo scarto massimo è 0,012–0,054 pixel. Il criterio applicato richiede entrambe le condizioni. Le esposizioni del 2026 restano da qualificare con una provenienza distinta. [Controllo precedente v148](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/8d17352a0de1029d65ff36592ca38f8e7a376812)

In tutte e cinque le estensioni qualificate Gaia 2016 dà il P90 inferiore dopo il fit affine, sia per il centroide 3×3 sia per la finestra 7×7. Per la finestra 7×7 il P90 varia da 0,110 a 0,119 pixel con Gaia 2016 e da 0,549 a 0,598 pixel con il catalogo trasportato all'epoca della visita. Il confronto usa 992 occorrenze di verifica per metodo, con ID che possono ricorrere nelle esposizioni della stessa visita. Questa è una replica entro GO-11444. Gli assi PSF/pixel restano aperti e la risposta storica del servizio non è stata recuperata.

Il replay usa le impronte nei manifest delle due acquisizioni, le tre risposte v146 e i metodi v147 e v148, con Astropy 7.2.0 e NumPy 2.3.5.
