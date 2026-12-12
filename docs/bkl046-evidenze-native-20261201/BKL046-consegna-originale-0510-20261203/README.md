# BKL-046 · Originale storico 0510 del confronto fra aperture e CSV SPCC

L'originale conserva 151 confronti numerici fra flussi misurati in un'apertura fissa su immagini sintetiche e rapporti registrati nel CSV nativo SPCC. I riferimenti di ingresso rimandano alla radice storica già presente nel protocollo pubblicato. Il verificatore controlla i quattro riferimenti e la struttura numerica delle righe, quindi estrae il file dalla capsula dei 708 originali senza modificarne i byte. [Protocollo storico già pubblicato](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/d776d7fef91d295a1c284c6478f5781d376c4fee/docs/project/bkl046-conoscenza-spcc-banda-stretta-v726/originali/0644-Protocollo-forward-narrowband-quadratura-v1.json)

La prova è un confronto a posteriori su immagini sintetiche. Restano aperti la verifica su immagini reali, il modello della PSF e la validazione del flusso assoluto. Credit per i dati di riferimento Gaia DR3, ESA e Gaia DPAC. [Istruzioni Gaia per crediti e citazioni](https://gea.esac.esa.int/archive/documentation/GDR3/Miscellaneous/sec_credit_and_citation_instructions/)

Il replay richiede `--capsule` e una directory `--output` già creata e priva dei due file prodotti. La rilettura GitHub va verificata per dimensione, SHA-256 e identità del blob.
