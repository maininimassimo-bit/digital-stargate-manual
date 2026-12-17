# BKL-046 · Persistenza del firmatario v334 in laboratorio

Il collaudo usa emettitore e verificatore v334 con impronte fissate. In una directory temporanea locale il primo processo genera tre chiavi di prova distinte, firma i due verbali sintetici e crea l'emissione iniziale. La chiave privata del firmatario è protetta con DPAPI CurrentUser. Il secondo processo, nello stesso account della VM, riapre il blob, verifica la corrispondenza della chiave pubblica e firma il rinnovo. [Microsoft DPAPI](https://learn.microsoft.com/en-us/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata)

Il verificatore accetta il rinnovo, i byte dell'emissione iniziale restano intatti, il blob alterato è respinto e una chiave diversa non rinnova l'autorizzazione. Le due serie producono byte identici per il rapporto. Il materiale di prova è rimosso dopo l'esecuzione.

Per riprodurre, eseguire verifica.cjs con Node sulla VM e un nuovo percorso JSON. Restano da attestare l'emittente operativo, il suo ancoraggio e l'installazione protetta. Non sono state emesse autorizzazioni operative o modificate prenotazioni. [Ciclo di vita precedente](../mars-v334-ciclo-emittente-20261203/README.md)
