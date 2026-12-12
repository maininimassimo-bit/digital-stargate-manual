# A826 · Dimensione delle tabelle di cielo e memoria

Il confronto degli header dei 24 FITS originali con quelli del TAR consegnato al guest conferma 334.142.792 righe e sette array a 32 bit per riga. Il loro contenuto utile occupa 8,71 GiB. Applicando il modello già usato per il cubo della dimensione ESO storica, il subtotale di tabelle, cubo e una griglia d'indici è 14,30 GiB con indici a 32 bit e 15,69 GiB con indici a 64 bit. Il conteggio esatto delle righe sostituisce la precedente estrapolazione da due IFU. Il modello non misura il picco di memoria e non tiene conto di array temporanei o strutture accessorie. Le due letture del modello coincidono byte per byte.

Il processo TCG attivo riceve 5 GiB di RAM guest. I contatori del processo sono confrontati sull'identità originale. Misurano trasferimenti aggregati e lavoro CPU, mentre la quota di swap del guest e la durata residua richiedono dati distinti. I risultati della ricetta non sono ancora disponibili.
