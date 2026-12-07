# BKL-046 — Supporto comune con kernel derivati dalle larghezze stellari a 30 Doradus

Il primo protocollo richiedeva larghezze archiviate su entrambi i gruppi WFC3. Le misure disponibili coprivano solo le quattro pose riservate. Il protocollo v2 aggiunge la misura sulle quattro pose di scoperta, con lo stesso fit nei pixel nativi, lo stesso catalogo e gli stessi criteri DQ e di segnale. Le quattro pose forniscono rispettivamente 31, 31, 28 e 34 fit accettati.

| Scenario | FWHM bersaglio | WFC3 e DeMCELS, casi ammessi | Con WFPC2, casi ammessi |
| --- | ---: | ---: | ---: |
| Senza convoluzione | — | 120/192 | 22/192 |
| Mediane dei nuclei | 1,301″ | 23/192 | 0/192 |
| P90 dei nuclei | 1,380″ | 20/192 | 0/192 |

Si mantengono il 75% della massa del kernel e il 50% di supporto comune sia in apertura sia in anello. Nei confronti WFC3/DeMCELS con supporto sufficiente, nessuna misura cambia segno rispetto al contrasto senza convoluzione sui medesimi punti. Sono rappresentati due centri, (160,224) e (160,288). Con WFPC2, nei due scenari filtrati il massimo supporto minimo scende a 41,34% e 40,85%.

Per DeMCELS, i nuclei N662 sono un'approssimazione della larghezza nel prodotto con continuo sottratto. Per WFPC2 si usa lo scenario di larghezza iniziale nulla. Restano da misurare la PSF del prodotto finale e la copertura adatta per confrontare tutti e tre gli strumenti. Il test replica integralmente il rapporto precedente e produce due JSON identici. Nessuna prova nativa o chiusura scientifica.