# Trasferimento reciproco del kernel fra SMP27 e SMP30

Sulla stessa tessera LMC_c35_T16 si applica a entrambe le nebulose lo stesso confronto. Per ciascuna posa STIS si estraggono Hα e [N II] con uguali finestre e maschere. Si ripete il fit con Hα sola e con la miscela pesata per lo scenario N662 a 250 km/s. Nel trasferimento si fissa soltanto la larghezza ottimizzata sull'altro oggetto e si riadattano scala, traslazione e livello di fondo. Le ali restano fuori dal fit.

| Destinazione | Profilo STIS | Kernel locale | RMS ali locale | RMS ali con kernel dell'altro oggetto |
|---|---|---:|---:|---:|
| SMP27 | Hα | 1,07–1,09″ | 2,12–3,37% | 2,67–4,73% |
| SMP27 | Miscela | 1,09″ | 3,09–4,00% | 1,96–3,23% |
| SMP30 | Hα | 1,23″ | 0,37–1,17% | 5,13–5,75% |
| SMP30 | Miscela | 1,11–1,13″ | 0,99–1,96% | 2,20–2,67% |

La miscela riduce il divario tra le larghezze e l'errore del trasferimento verso SMP30. Tuttavia, verso SMP30 il fit con larghezza trasferita peggiora ancora in tutti gli otto controlli delle ali. Nella direzione inversa, con la miscela le ali migliorano in tutti gli otto controlli mentre il nucleo peggiora. SMP27 ha un rapporto dei conteggi del doppietto a Hα di circa +0,03 nella posa lunga e −0,02 nella breve. Il contributo del doppietto non è confermato in entrambe le pose di SMP27. Il suo profilo misto va quindi letto come prova di sensibilità, senza attribuzione di flusso. Il confronto non dimostra l'equivalenza delle risposte dei due oggetti né una PSF assoluta.

Due esecuzioni hanno prodotto SHA-256 efc9f799292608ce3cfcde313f67c31ca7a3e74b5066a2102c1f7dbe4b02d545.

    python -B trasferisci-righe.py RADICE_ARCHIVIO nuovo-riscontro.json

[Risposte STIS e N662 utilizzate](RISPOSTA.md)
