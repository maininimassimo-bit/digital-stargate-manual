# Confronto tra dome flat grezzi DECam S12

L'archivio pubblico ha restituito 11 dome flat r in ciascuna delle tre finestre del 2021. Il primo e l'ultimo prodotto di ogni finestra sono stati fissati prima di leggere i pixel. I sei estratti S12 hanno superato DATASUM e CHECKSUM dell'HDU immagine. Le pose sono distinte e hanno tutte durata 12 s. Non è stato stabilito se appartengano ai master applicati alle pose scientifiche.

Dopo la sottrazione dell'overscan per riga e la normalizzazione centrale separata per amplificatore, il confronto fra medie notturne dà un P95 dello 0,084–0,089% al centro e dello 0,086–0,097% nella fascia 64–128 pixel, entrambe con copertura integrale. I tre confronti entro notte danno 0,117–0,119% al centro. La fascia 0–64 pixel conserva 2.244 blocchi validi su 3.008, pari al 74,6%, sotto il minimo dell'80%. La prima esecuzione ha anche rilevato che non tutti i blocchi individuali avevano copertura. Il protocollo finale conserva i blocchi falliti come mancanti e non produce un percentile nella fascia esterna. Due esecuzioni del protocollo finale hanno restituito lo stesso JSON.

Il risultato misura la stabilità relativa delle acquisizioni in cupola. Illuminazione, bias residuo ed elettronica restano nel confronto. L'attribuzione al guadagno fisico e l'associazione ai residui InstCal restano aperte.

[Guida NOIRLab per la calibrazione DECam](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=22)
