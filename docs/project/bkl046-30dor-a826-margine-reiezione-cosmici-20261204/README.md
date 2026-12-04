# BKL-046 · 30 Dor A826 · Margine del drizzle con reiezione dei cosmici

Il log A826 registra una soglia di 10 per la reiezione dei cosmici basata sulla mediana. Nel sorgente MUSE 1.6.2 il calcolo usa anche le celle adiacenti ai campioni che partecipano al drizzle. Con il passo A826 di 1,25 Å, la dipendenza spettrale totale arriva a (1 + 1 + 0,5) passi, cioè **3,125 Å per lato** dai centri dei piani estremi. Il margine di 1,875 Å verificato in precedenza riguarda il solo kernel di ricampionamento. [Distribuzioni ESO MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/) · [Verifica del solo kernel](../bkl046-30dor-a826-margine-drizzle-spettrale-20261204/README.md)

Il controllo applica una trasposizione Python della statistica mediana e MAD, seguita dal kernel drizzle tridimensionale, su 22.708 campioni del test AIP e una griglia fissa di 23.730 voxel. Usa la griglia spettrale A826 e una griglia spaziale cartesiana del campione di riferimento. Sono state provate le tre selezioni spaziali dei vicini previste dal sorgente. Con 3,125 Å tutti i casi coincidono con il riferimento da 8 Å su flusso, varianza, maschera e flag dei cosmici. Con 1,875 Å il caso X cambia 14 flag, 22 valori di flusso e 24 di varianza. Lo stesso margine torna sufficiente nel controllo con reiezione disattivata. [Dati di test AIP](https://data.aip.de/projects/musepipeline.html)

La prova verifica la dipendenza della finestra con griglia fissa. Il test non esegue CPL e usa un campione di riferimento, quindi la qualificazione resta da fare con le tabelle A826 rigenerate, la geometria celeste e la ricetta ESO. Le due repliche archiviate su H: hanno SHA-256 7179d1dcd5b76bfa7555a25b51359352204607be1ae10a9469c10965c16da84d.

[Script](verifica.py) · [Riscontro](riscontro.json)
