# Sensibilità al peso relativo delle pose ACS di N11B

Riprodurre integralmente il controllo dei pesi ERR. Conservare
gli otto FLC, il DQ, il supporto ERR, la geometria e tutte
le 96 configurazioni prima del controllo di copertura.

Su ciascuna visita moltiplicare il peso della prima posa per
0,5, 0,75, 1, 4/3 e 2, lasciando invariata la seconda posa.
Applicare lo stesso braccio sia ai pesi uguali sia ai pesi ERR.
Combinare indipendentemente i fattori delle due visite. Fissare
l'intersezione dei pixel coperti da entrambe le pose in ogni
visita e da entrambi i pesi originali. Verificare che ogni
coadd perturbato conservi il supporto e i bit di contesto attesi.

Misurare la concentrazione 0,10″/0,25″ e il contrasto fra
visite sulla stessa apertura. Riportare gli intervalli, i
cambi di segno e i rifiuti. Separare le combinazioni in cui
i due fattori coincidono da quelle in cui possono differire.
Il fattore uno per entrambe le visite deve riprodurre il
riscontro base. I fattori sono una sensibilità a pesi
ipotetici, non una stima delle incertezze reali dell'ERR.
