# BKL-046 · Supporto residuo dopo la correzione WCS di Omega Centauri

Il controllo ripete per byte i tre rapporti fotometrici già verificati. Per i tre casi misurati con DQ d'archivio, il ricalcolo FPR con bit 256 conserva tutto il nucleo. Restano pixel esclusi lungo la traccia satura in tutte e tre le misure.

| Gaia DR3 | DQ d'archivio, pixel comuni | FPR con 0, pixel comuni | FPR con 256, pixel comuni | FPR con 256, pixel della traccia esclusi |
| --- | ---: | ---: | ---: | ---: |
| 6083701744641139456 | 430 | 377 | 427 | 1 |
| 6083701813360614528 | 431 | 383 | 429 | 1 |
| 6083702088238634880 | 431 | 388 | 425 | 4 |

Il caso con 429 pixel supera il minimo di 428 e viene respinto perché la traccia deve essere interamente contenuta nel supporto. Il caso che con DQ d'archivio rispettava il limite del 5% arriva a 425 pixel.

La seconda posa da 697 s offre un campione più vicino con DQ 0 e senza rifiuto della nuova maschera per tutte le 11 posizioni perse. La distanza dal centro più vicino arriva a 0,366 pixel. In sette posizioni risultano validi tutti e quattro i campioni vicini. Sei delle 11 posizioni perse appartengono alla traccia satura della prima posa.

Il riscontro delimita i pixel da studiare con la posa gemella. Il confronto delle flag lascia aperta la misura della carica sui pixel saturi. Le immagini originali sono rimaste intatte e PixInsight non è stato avviato.

[Ricalcolo con WCS FPR](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/57b4f8906d30cce67269083f2038ac8a05e8d7ed) · [Rendiconto v91](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/3cfe4ce2c86757fb05c3d67494ab05a0d30346c1)

