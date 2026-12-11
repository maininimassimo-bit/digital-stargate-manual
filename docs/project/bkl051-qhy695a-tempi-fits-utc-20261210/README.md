# BKL-051 F06 — timestamp FITS del pilota QHY695A

Sia il pilota sia il lettore photon transfer accettano DATE-OBS senza offset quando lo stesso header contiene esattamente un TIMESYS=UTC. Restano compatibili i timestamp gia accompagnati da Z o da un offset numerico valido. Una dichiarazione TIMESYS difforme da UTC, duplicata o incoerente con la politica di acquisizione viene respinta. I timestamp del manifesto richiedono ancora un offset esplicito. La precisione supportata arriva ai microsecondi e i secondi intercalari sono respinti esplicitamente dal lettore.

La specifica FITS descrive TIMESYS come scala temporale dell'header. Il pilota richiede una dichiarazione esplicita per i timestamp senza offset per distinguere i file qualificabili da quelli storici dalla provenienza temporale incerta. [FITS 4.0, sezione 9](https://fits.gsfc.nasa.gov/standard40/fits_standard40aa.pdf#page=43)

Il collaudo ha usato 24 FITS sintetici alle dimensioni della QHY695A. Ha prodotto le 12 esposizioni previste sia sul campo intero sia sulla regione centrale. Ha anche respinto un timestamp privo di riferimento UTC, TIMESYS duplicato o non UTC e una cattura fuori intervallo. Restano da verificare un FITS reale di Eagle, la sincronizzazione dell'orologio e la stabilita del pannello.
