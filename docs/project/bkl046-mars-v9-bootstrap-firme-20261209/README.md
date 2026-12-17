# BKL-046 MARS v9, verifica delle firme prima di SCM

Il bootstrap aggiornato usa il Node protetto e il bridge del pacchetto da 59 file. Mantiene aperti gli handle dei due file durante il controllo delle impronte e del protocollo configure/shutdown. Il bridge effettivo verifica fiducia, soggetto, entrambe le revisioni, iscrizione e mandato limitato a un orientamento. Il bootstrap consegna il controllo al dispatcher soltanto dopo questo preflight.

Su DSG-Shared quattro chiavi Ed25519 effimere hanno firmato i pacchetti di prova. Il caso valido ha raggiunto il confine del dispatcher. Firma operatore alterata, iscrizione scaduta, directory di consumo non corrispondente e impronta errata del bridge si sono fermate prima. La directory di consumo della replica è rimasta vuota.

Il dispatcher non è stato chiamato nel collaudo. Il fascicolo non costituisce un'autorizzazione di produzione. Restano necessari i byte definitivi del piano, il collegamento al coordinatore canonico e la verifica sotto effettivo token del servizio.
