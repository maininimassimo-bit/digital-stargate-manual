# BKL-046 — Ripetibilità del colore nelle pose singole del Tripletto del Leone

Tre RAW distinti e stelle disgiunte da M51 permettono di replicare gli stessi indicatori nelle pose singole. I due campi sono stati osservati nella stessa notte con la stessa configurazione nominale. La ripetizione della fotometria sui CR2 ha prodotto un riscontro identico a quello archiviato. Delle 53 stelle astrometriche riservate, 50 sono misurabili con entrambi i metodi in tutte le pose. Il controllo riporta separatamente le 19 stelle della precedente analisi Gaia XP e le altre 31.

| Coppia | Bilineare meno CFA, P90 centrato su 50 stelle | Bilineare meno CFA, P90 dei contrasti |
| --- | ---: | ---: |
| 1–2 | −0,00295 mag | −0,03426 mag |
| 1–3 | −0,07930 mag | −0,06382 mag |
| 2–3 | −0,05568 mag | −0,06288 mag |

Sul campione completo e sul gruppo di 31 stelle, il bilineare mantiene entrambi i P90 inferiori dopo ciascuna rimozione di una stella o di un quadrante. Nel sottocampione Gaia XP il P90 centrato della prima coppia favorisce invece il CFA diretto di 0,01544 mag, mentre il P90 dei contrasti favorisce il bilineare. Gli indicatori si annullano rispetto a uno zero comune di posa e a un riferimento stellare costante. Stelle e pose sono condivise tra diversi confronti.

Il risultato riguarda due campi e una sola notte. Resta aperto il trasferimento a un'altra notte e il confronto nativo. Il codice richiede il riscontro della fotometria ricalcolata come replica-fotometria.json nella directory del protocollo. Si ottiene dal banco fisico BKL046-Leo-trasferimento-cromatico-20261203 con verifica.py, usando le opzioni --sources, --packages, --vc e --output. Il successivo misura.py richiede la radice dei banchi fisici, la directory dei pacchetti e un nuovo percorso di uscita.