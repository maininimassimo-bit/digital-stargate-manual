# Protocollo per confrontare colonne quasi collineari

Usare il FITS DECam r di Orione e le due forme di residuo osservato
gia' fissate nel controllo MGC. Per ogni forma additiva A a RMS 100 ADU
costruire la mappa moltiplicativa A*(I+p)/10000, con I scena osservata e
p pari a 0, 10000 o 50000 ADU. Aggiungere un controllo a scena uniforme
di 10000 ADU, dove le due forme sono esattamente uguali. Il piedistallo
e' un livello di illuminazione simulato, senza modifica ai dati pilota.

Calcolare il condizionamento dopo centratura e normalizzazione RMS
delle colonne. Confrontare una sola intensita' e due livelli noti,
nelle coppie 0.99/1.01, 0.90/1.10 e 0.75/1.25. Il controllo uniforme
deve perdere il rango a un livello e recuperarlo con due.

Misurare anche la ricostruzione delle mappe senza imporre a priori
le loro forme, usando la differenza dei contrasti e l'intercetta.
Iniettare un residuo noto di RMS 1 ADU con segno opposto nei due
contrasti, usando l'altra forma osservata. Registrare errori e
amplificazione su ciascun termine, oltre alla soluzione esatta
senza perturbazione. I residui sono deterministici e il caso
a segno opposto misura la sensibilita' a un errore differenziale,
non una distribuzione statistica di errori osservati.
