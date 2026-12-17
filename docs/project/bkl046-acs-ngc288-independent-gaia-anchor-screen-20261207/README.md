# BKL-046 — Qualifica delle ancore astrometriche indipendenti in NGC288

La ricomposizione richiede una trasformazione dalla posa da 130 s a ciascuna guida da 10 s. Il banco tenta di ricavarla dalla WCS e da un fit affine Gaia sui chip delle pose brevi, con le otto sorgenti scientifiche escluse. Le pose lunghe hanno già superato il controllo sulle ancore indipendenti nelle verifiche precedenti. Per le brevi si mantengono le soglie originali di almeno 24 ancore di fit, 16 di verifica e P90 dei residui di verifica non superiore a 0,75 px. Rimangono fissi anche gli altri criteri del selettore.

| Posa breve e chip | Fascia G 17–19,5 | Fascia G 14,5–17 |
| --- | --- | --- |
| j9l9abyoq, CCD1 | P90 5,68 px, respinto | 1 ancora di fit e 2 di verifica |
| j9l9abyoq, CCD2 | P90 4,76 px, respinto | 1 ancora di fit e 1 di verifica |
| j9l9ada9q, CCD1 | 20 ancore di fit e 26 di verifica, insufficienti | 2 ancore di fit e 4 di verifica |
| j9l9ada9q, CCD2 | P90 4,90 px, respinto | 1 ancora di fit e 1 di verifica |

Nessuno dei quattro fit delle pose brevi rientra nelle soglie con le due fasce testate. Le 23 coppie sorgente–posa già escluse restano escluse e le altre 41 rimangono senza una trasformazione indipendente qualificata. Il banco non assegna loro un errore fotometrico o un esito di ricomposizione. La prova verifica il limite del selettore congelato sui due FLT brevi. Non esclude un metodo diverso di registrazione con un proprio insieme di ancore di verifica.

Eseguire `python -I -S -B misura.py <output>` oppure aggiungere `--bright` per la fascia più luminosa. I rapporti dei due esperimenti sono riproducibili byte per byte. Nessuna esecuzione PixInsight o chiusura scientifica.

- [Trasferimento della ricomposizione a NGC288](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/5fd19dc37fcb06be1e02ff0c1546909e414d4b98/docs/project/bkl046-acs-ngc288-real-saturation-recomposition-20261207)
- [Sensibilità alla griglia di traslazione](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/38e622c7654e643ba87893f0085c72e9a765431c/docs/project/bkl046-acs-ngc288-fixed-support-alignment-20261207)
