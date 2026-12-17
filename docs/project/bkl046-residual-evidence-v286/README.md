# BKL-046 — Rendiconto residuo v286

Sette evidenze M20 sono state rilette dai commit immutabili e confrontate byte per byte con le copie locali. L'addendum collega ai criteri BKL-046 le misure di fondo, la profondità stimata dalla pipeline ZTF, le quote di recupero delle sorgenti Pan-STARRS, la qualità delle misure Zubercal e le prove d'iniezione mirate e alla cieca. Le evidenze a partire dal campione 2019 sono misure sulla stessa coorte di cinque coppie. La coincidenza dei risultati non costituisce una replica su altre notti o altri campi.

Il rendiconto conserva 4.920 requisiti e 14.521 criteri di tracciabilità. Rimangono aperti 25 assi in sette famiglie e 19 criteri Owner. Le prove sono circoscritte alla regione, banda e condizioni descritte. Restano da verificare la separazione fra effetti atmosferici e strumentali, la completezza in regioni affollate, l'equivalenza con PixInsight e la consegna integrale del file di conoscenza. Nessuno stato scientifico è stato promosso.

Per rigenerare il rendiconto e l'addendum, eseguire `python -I -S -B consolida-v286.py fonti.json fonti NUOVA_DIRECTORY`. L'archivio contiene le nove fonti complete. Due esecuzioni hanno generato risultati identici byte per byte.

