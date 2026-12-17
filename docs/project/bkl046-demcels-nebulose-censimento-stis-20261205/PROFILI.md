# Profili STIS e confronto con DeMCELS per SMP18, SMP19 e SMP30

Le pose STIS lunghe e brevi sono state riproiettate lungo l'asse trasversale. Il riferimento del centro e della direzione viene dalla WCS dell'immagine diretta. Si usano la maschera comune DQ=0, tre finestre spettrali nominali e fondi stimati ai lati spaziali. La scala di dispersione del FITS resta quella nominale. La misura riguarda profili monodimensionali.

| Oggetto | Larghezza osservata STIS (arcsec) | Confronto DeMCELS |
|---|---:|---|
| SMP18 | 0,30–0,34 | Ottimi a 1,48–1,50″ sulla tessera LMC_c32_T15. Sulla LMC_c36_T05 raggiungono il limite della griglia. |
| SMP19 | 0,46–0,47 | Tutti gli ottimi raggiungono un limite di ricerca. Due combinazioni sulla LMC_c38_T04 non hanno fit positivo. |
| SMP30 | 1,15–1,17 | Ottimi a 1,21–1,22″ sulla stessa tessera usata per SMP27, LMC_c35_T16. |

Per SMP30 sono stati usati lo stesso modello differenziale, la stessa griglia e gli stessi anelli di fondo della prova SMP27. Il kernel di SMP27, fissato a 1,08″ con traslazione, scala e fondo liberi, aumenta l'errore nel nucleo e nelle ali tenute fuori dal fit in 8 confronti su 8. L'RMS relativo nelle ali passa da 0,41–1,36% con il kernel locale a 4,01–5,38% con quello trasferito. I due oggetti hanno profili e angoli di proiezione diversi. Il fallimento del trasferimento riguarda il kernel monodimensionale in queste condizioni. Non attribuisce la differenza a una variazione della sola PSF.

Due esecuzioni hanno prodotto lo stesso risultato. Le larghezze ai limiti della griglia e i rifiuti rimangono nel rapporto. Servono i FITS e le impronte del [censimento](README.md) e i verificatori STIS/DeMCELS di SMP27 nelle cartelle di archivio indicate in confronta-profili.py.

    python -B misura-stis.py DIRECTORY_CENSIMENTO nuovo-profili.json
    python -B confronta-profili.py RADICE_ARCHIVIO nuovo-confronto.json
