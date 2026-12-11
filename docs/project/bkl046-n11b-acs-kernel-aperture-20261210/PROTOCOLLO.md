# Protocollo per la risposta fotometrica del kernel PSF N11B

Rileggere i tre ritagli ACS gia' congelati, le maschere di esposizioni
valide, i due allineamenti, le due bande e i pesi gia' stimati sulle
due stelle di addestramento. La terza stella resta esclusa dal fit.
Riprodurre entrambi i residui L2 originali a 3 px prima di misurare
qualsiasi apertura. Non rifittare i pesi su nuovi criteri.

Misurare la somma del profilo della visita 02 prima e dopo convoluzione
e confrontarla con la visita 01 nelle aperture di raggio 2, 3, 4 e 5 px.
Rileggere la stessa sottrazione di fondo e normalizzare il profilo
non convoluto al flusso di ciascuna visita entro 5 px, come in origine.
Non rinormalizzare il profilo convoluto. Verificare che ogni apertura
abbia copertura valida anche su tutti i pixel di supporto del kernel.
Riportare gli scarti con segno e il confronto tra l'errore assoluto
fotometrico e il miglioramento del residuo L2 congelato.

Il controllo misura come cambia il flusso frazionario in un'apertura
fissa sulle stesse stelle. Non prova la trasferibilita' del kernel a
nuove stelle, la conservazione del flusso fisico calibrato o il colore
del nebuloso. Nessuna prova PixInsight.
