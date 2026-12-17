# BKL-046 · Prerequisiti canonici G191B2B su DSG-Shared

Verifica.ps1 legge CURRENT.json, il manifest e le ricevute comuni ARB/RQ. Ricalcola le impronte del coordinatore, dei runtime, del binario PixInsight e del dossier G191B2B. I metadati del binario riportano 1.9.6 e l'impronta corrisponde al pin della build prevista. L'osservazione è stata effettuata nella sessione 2 al boot 24. [Dossier della replica](../g191b2b-dossier-finestra-20261203/README.md)

La lettura sotto blocco esclusivo conferma che la prenotazione MARS è ancora presente. I byte di acquisizione coincidono con active, il record originale esiste, la ricevuta di rilascio è assente e il PID registrato del custode non compare. Il soggetto G191B2B conserva gli indicatori di revisione non approvata. Il controllo non cerca un ancoraggio di produzione esterno e non lo attesta.

Lo script usa accesso in lettura al registro, senza richiedere ammissione, avviare PixInsight o modificare i file. Due letture hanno prodotto lo stesso esito. Le evidenze comuni ARB/RQ riguardano il coordinatore e il suo manifest.
