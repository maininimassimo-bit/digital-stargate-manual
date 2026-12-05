# M42 — correlazioni dei coefficienti Gaia DR4 XP

Dagli stessi oggetti Parquet e con gli stessi ETag verificati sono state rilette le colonne delle correlazioni. Per tutte le 44 stelle i campi già archiviati riproducono esattamente i valori della prima proiezione. Sono stati controllati lunghezza attesa, valori finiti e intervallo da −1 a +1 per 56.100 termini BP e 65.340 termini RP.

L'estrazione con correlazioni ha usato 1,15 GB di intervalli dati. Il rapporto conserva l'impronta SHA-256 dei record completi archiviati. GaiaXPy 3.0.0 è stato recuperato e verificato rispetto all'impronta della distribuzione ufficiale. La calibrazione dei coefficienti in spettri campionati e la propagazione degli errori alla risposta del sensore sono ancora da verificare.

Dati ESA Gaia elaborati dal Data Processing and Analysis Consortium. [Schema XP DR4](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/sec_dm_spectroscopy/ssec_dm_xp_continuous_mean_spectrum.html) · [GaiaXPy 3.0.0](https://pypi.org/project/GaiaXPy/3.0.0/)
