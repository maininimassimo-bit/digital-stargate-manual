# M42 — recupero selettivo dei coefficienti Gaia DR4 XP

Dopo le interruzioni DataLink, sono state individuate le quattro regioni della coorte usando gli identificativi DR4 e l'indice ufficiale dei file del CDN. I footer Parquet di 238 oggetti, pari a 4,75 MB letti, consentono di associare tutte le 44 stelle a 11 gruppi di righe in nove file. Gli oggetti completi candidati nell'indice occupano 35,9 GB.

Le richieste HTTP di intervallo hanno poi letto 119,85 MB di blocchi dati selezionati. Due riletture hanno restituito, byte per byte, gli stessi 44 record con coefficienti BP e RP, errori, identificativi delle basi e indicatori di processo. Il rapporto conserva l'impronta dei record archiviati, e l'indice conserva ETag e impronta dei footer. Le correlazioni dei coefficienti non sono state scaricate. I coefficienti non sono ancora convertiti in flussi calibrati per la risposta del sensore Canon.

Dati della missione Gaia ESA elaborati dal Data Processing and Analysis Consortium. [Indice pubblico ESA Gaia](https://cdn.gea.esac.esa.int/) · [Partizionamento dei Parquet](https://arxiv.org/html/2612.02808v1) · [Schema dei coefficienti XP](https://gea.esac.esa.int/archive/documentation/GDR4/Gaia_archive/chap_datamodel/sec_dm_spectroscopy/ssec_dm_xp_continuous_mean_spectrum.html)
