# BKL-046 — Supporto FITS per NGC1365 v404

L'archivio NOIRLab ha fornito i sei estratti g selezionati in v403, per 63.541.440 byte. Il riscontro registra le impronte dei singoli estratti nel percorso su H: dalla VM. Sono stati riletti anche i sei estratti r esistenti, con impronte e identità concordi con la ricevuta fissata. Le identità SCI/DQ concordano in tutte le pose. I 48 HDU dei CCD non riportano CHECKSUM e DATASUM. Il riscontro conserva gli SHA-256 dei file effettivi.

Le griglie 4×4 sono proiettate a partire dalle tre esposizioni r, sui quattro CCD. Tutte le 192 posizioni diagnostiche ricadono nell'area interna del medesimo CCD di tutte le sei esposizioni. Per 125 posizioni la finestra 43×43 ha valori SCI finiti e DQ zero in tutte le esposizioni. Le griglie ripetute possono campionare quasi la stessa area. I conteggi misurano il supporto alle aperture e non una resa di stelle utilizzabili.

Gli header SCI riportano V5.5 e PHOTREF Gaia-3 per tutte le pose. Per il confronto prospettico occorre stimare i residui su stelle SkyMapper selezionate con criteri fissati, tenendo conto dei 55 s di esposizione rispetto ai 90 s dell'analisi precedente. Nessuna correzione è stata applicata. La replica dalla cache riproduce byte per byte il riscontro. Zero chiusure scientifiche.

[Manuale DECam e ricerca in archivio](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=20)
