# Somme e contrasti spaziali sulle pose da 340 s

Riprodurre integralmente v489 a 850 px. Usare le stesse due esposizioni,
la mediana sottratta per regione, i pesi di ricampionamento, la maschera
e i blocchi completi disgiunti da 4 × 4 e 8 × 8.

Su ogni blocco confrontare sei combinazioni a coefficienti di
modulo uno: somma uniforme, metà sinistra meno destra, metà superiore
meno inferiore, alternanza a scacchiera di pixel, alternanza di righe
e alternanza di colonne. Per ogni combinazione propagare sia ERR
diagonale sia ERR con i pesi firmati aggregati per pixel fisico
separatamente in ciascuna esposizione. Verificare che gli stessi
blocchi siano usati per ogni contrasto e che le somme riproducano
i valori di v489 nell'ordine originario.

Confrontare la MAD gaussiana normalizzata, il fattore mediano
fra le due deviazioni previste e i conteggi. Riportare i risultati
aggregati e per regione. Le combinazioni bassa e alta frequenza
sono sonde sulla stessa coppia e non una decomposizione completa
della varianza. L'interazione con il ricampionamento può ridurre
la varianza prevista dei contrasti alternati. Le misure non
identificano la causa fisica del residuo.
