# BKL-046 — Controllo spettrale fuori campione su NGC7793

Sono stati interrogati tutti i 69 identificativi Gaia della fotometria v438. Il servizio ARI ha restituito 19 spettri continui, tutti validi per le due sintesi DECam. Gli scarti g stimati da SkyMapper in v438 sono rimasti fissi. Le magnitudini sintetiche Gaia sono usate per il solo confronto sui CCD esclusi dalla stima. [Catalogo Gaia XP](https://gaia.aip.de/metadata/gaiadr3/xp_continuous_mean_spectrum/) · [Servizio TAP ARI](https://gaia.ari.uni-heidelberg.de/help.html)

| CCD | Spettri | RMS g iniziale → corretto (mag) | RMS g−r iniziale → corretto (mag) |
| --- | ---: | ---: | ---: |
| N4 | 5 | 1,154 → 0,262 | 1,258 → 0,365 |
| N12 | 13 | 1,139 → 0,244 | 1,251 → 0,355 |
| S4 | 1 | Supporto insufficiente | Supporto insufficiente |
| S12 | 0 | Supporto insufficiente | Supporto insufficiente |

I valori riportati usano la risposta media di riferimento. La variante senza atmosfera di riferimento conferma lo stesso esito. Su entrambi i CCD valutabili r rimane invariata. Il massimo limite superiore della deviazione standard g−r da soli coefficienti Gaia è 0,037 mag. Restano scarti residui compatibili con più effetti non isolati, fra cui calibrazione, apertura e passband effettivi. Le intestazioni riportano Gaia-3 e le stelle sono state selezionate con SkyMapper; la verifica riguarda una singola coppia, con supporto solo in due CCD.

La replica è identica sui byte acquisiti. Gli spettri sono archiviati su H:. Nessuna prova nativa o chiusura scientifica.
