# BKL-046 · Swap del guest Linux per A826

Il collaudo ha usato un guest Debian 12 con 768 MiB assegnati su DSG-Shared e un'immagine di swap da 3 GiB su H: fisico. Il guest ha attivato il solo dispositivo dedicato e ha scritto e riletto marcatori deterministici in tutte le pagine di un'allocazione da 1,125 GiB, oltre i 738.552 KiB di RAM utilizzabile. Un verificatore separato ha ricostruito la sequenza e il suo SHA-256.

In 83,272 secondi, il guest ha registrato 297.342 pagine rilette dallo swap, 454.444 pagine trasferite verso lo swap e zero terminazioni per memoria esaurita. Ha disattivato lo swap e si è spento normalmente. La firma SWAPSPACE2 è stata riletta nell'immagine conservata su H:. Il collaudo riguarda la capacità di leggere e scrivere lo swap nel guest. Il picco e i tempi di muse_create_sky restano da misurare sugli ingressi integrali.

Per la prova del cielo sono stati preparati il comando ordinario della ricetta, il supporto per un'immagine di swap dedicata da 48 GiB e il riporto dei contatori di memoria e dei prodotti. Il confezionamento ha respinto il lotto parziale senza creare file. La prova completa resta subordinata al manifesto verificato dei 24 IFU. Le impostazioni di paging di Windows non sono state modificate.

[Ingresso della ricetta del cielo](../bkl046-30dor-a826-sof-cielo-20261205/README.md)
