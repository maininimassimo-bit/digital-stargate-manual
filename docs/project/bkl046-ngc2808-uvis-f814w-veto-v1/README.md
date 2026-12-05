# BKL-046 · Diagnosi per pixel del supporto UVIS F814W

La verifica ripete il risultato pubblicato su NGC 2808 per tutti i 124 casi, con identità esatta del JSON. Il riscontro separa i tre controlli di supporto previsti dal confronto fotometrico.

| Vincoli falliti insieme | Casi |
| --- | ---: |
| Almeno 428 pixel, nucleo integro e traccia integra | 61 |
| Nucleo e traccia, con almeno 428 pixel | 1 |

Il caso Gaia DR3 5248758109433843072 sulla posa lunga ib4605gnq conserva 429 pixel su 441, da 432 con DQ d'archivio. Otto pixel mancanti ricadono nel nucleo, cinque dei quali appartengono anche alla traccia satura. Per tutti e otto il rifiuto proviene dalla posa lunga sul chip 1, con il bit 4096 attivo. Sei ricevono quel bit nel nuovo replay e due lo avevano già. Nei restanti quattro pixel esclusi dall'apertura compare la flag 16.

L'incrocio per sorgente e posa lungo tutti i 124 record mostra che dieci casi passano da centro breve non verificato a supporto insufficiente e 114 conservano il loro esito. La presenza di 4096 identifica il rifiuto operato dalla maschera. La natura fisica dei pixel resta da verificare con riferimenti indipendenti.

L'esito riguarda GO‑11665 visita 05. Resta aperta la qualifica scientifica e il collaudo nativo. I file JSON descrivono le impronte, i pixel e gli esiti senza alterare i FITS originali.
