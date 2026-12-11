# BKL-046 · Ingressi in sola lettura prima di prepare

Il lettore locale esatto della candidata R4 ha verificato i cinque sorgenti comuni con identità NTFS, handle e impronte. I controlli negativi respingono un'impronta difforme, l'accesso a host.lock e una richiesta active.json con limite diverso dal contratto. Il test esamina la sola identità della directory state e non apre alcuna prenotazione.

Le identità delle directory di lavoro e archivio coincidono con il contratto. Il contenitore esiste e le due destinazioni di operazione sono assenti. Entrambi i descrittori verificano l'impronta del piano. Le due letture producono lo stesso rapporto SHA-256 7424a60d7db7b2a7f0bcee6b976c44c027083affe359176fba8d49eacdfbd730.

Su DSG-Shared eseguire `verifica.py` con il Python del firmatario e `-I -S -B`. Il programma verifica i byte dei due descrittori e dei moduli locali prima di usarli. La prova non invia prepare al padre, non invia un'ammissione e non certifica l'effettivo binding della prenotazione.