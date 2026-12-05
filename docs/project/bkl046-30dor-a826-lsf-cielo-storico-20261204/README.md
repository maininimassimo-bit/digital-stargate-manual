# 30 Dor A826 — ricerca del profilo LSF della posa cielo

La riduzione ESO 1.6.1 della posa cielo usa MU_GLSP_141201A_lsf_profile_slow_wfm-e.fits. Il CalSelector di quella posa restituisce invece il file di archivio M.MUSE.2023-07-03T08:26:04.283, il cui nome originale è quello del profilo 140901A delle pose scientifiche. La verifica distingue questi due ingressi.

Nei kit ufficiali ESO 1.0, 1.0.1 e 1.0.4 il membro lsf_profile_slow_wfm-e.fits ha lo stesso SHA-256 de485d67f8b4ea4c7aca650854b3f819513b049ed93f166f8db1a3e364e57b11. L’header registra il modo WFM-NOAO-E, 24 IFU, prodotto LSF_PROFILE, data grezza 2014-12-01T10:43:29.102 e data di creazione 2014-12-04T09:42:17. Il primo arco è MUSE.2014-12-01T10:43:29.102.fits, con attività MUSE_wfm_cal_wave e pipeline muse/0.99.3. La data del grezzo e il modo sono coerenti con 141201A. Il membro distribuito non conserva ORIGFILE, quindi resta un candidato storico e l’identità con il file dell’archivio di produzione va verificata. I checksum POSIX dei tre kit coincidono con quelli ESO. [Distribuzioni ESO MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/)

I kit 1.6 e 1.6.2 hanno invece un profilo identico fra loro, in forma di cubi, osservato il 20 luglio 2015. Non è stato applicato alcun profilo sostitutivo. Il rapporto conserva i riferimenti e i risultati per 24 IFU. Due esecuzioni hanno prodotto rapporti byte-identici. I kit e i membri FITS restano su H:.

[Inventario dei file originali A826](../bkl046-30dor-a826-tabelle-effettive-eso-20261204/README.md)
