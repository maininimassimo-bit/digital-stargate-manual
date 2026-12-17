# Protocollo per distinguere fondo additivo e guadagno spaziale

Usare il FITS pilota DECam r di Orione e le forme raster ricavate dai
residui 728257 e 819787 gia' fissate nel test di fondo osservato.
Per ciascuna forma A a RMS 100 ADU costruire un campo di guadagno
g=A/10000, pari a un RMS di 1%. La forma e' comune per misurare il caso
in cui i due termini sono difficili da distinguere.

Partendo dalla stessa scena I, verificare due livelli di segnale noti
s=0.75 e s=1.25. Per ciascun livello costruire quattro immagini Float32:
s*I, s*I+A, s*I+s*I*g, s*I+A+s*I*g. Per ogni forma e stimatore rilevare
la risposta a ciascuna iniezione sottraendo l'uscita ricavata dalla base
allo stesso livello. Per il caso congiunto ricostruire il termine
moltiplicativo al livello unitario dalla pendenza tra i due contrasti
e il termine additivo dall'intercetta. Misurare il residuo RMS spaziale
dopo centratura, la proiezione sui termini noti, la correlazione delle
due mappe e la mancata sovrapposizione delle risposte misurate separatamente.
Verificare gli stessi calcoli direttamente sulle iniezioni Float32, senza
passare per uno stimatore.

I quattro stimatori sono piano robusto, quadratica robusta e mediane
smussate con sigma 128 o 512 px. Le due intensita' e il campo di guadagno
sono simulati sulla stessa esposizione osservata. L'esperimento misura
identificabilita' e risposta del modello offline. Non calibra il guadagno
fisico del rivelatore e non modifica il piano MGC nativo.
