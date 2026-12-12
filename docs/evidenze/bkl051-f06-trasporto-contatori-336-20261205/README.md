# BKL-051 F06 · Trasporto dei contatori della lista da 336 pose

Con il runtime Node v24.22.3 verificato per SHA-256, l'inoltro
dei byte conserva tutti i 336 eventi di ciascuna prova. La
conversione tramite JSON.parse e JSON.stringify arrotonda invece
672 estremi dei fronti, 14 estremi QPC e 12 ancore del monitor
nel campione sopra 2^53. Vicino al limite a 64 bit, arrotonda
rispettivamente 1.342, 28 e 14 valori.

Il verificatore respinge un export rielaborato con l'impronta
originale, un export rielaborato con una nuova impronta e una
modifica al solo fronte della prima posa del nuovo quartetto
con ancore immutate e impronta ricalcolata. La prova impiega
record sintetici legati alla lista per revisione da 336 pose.
Due esecuzioni hanno SHA-256 identico
07cfbfa03e328e0fdcbfed35e34fc3ec825465fae8e0dca1e85882dd5de0593d.
Restano da verificare i byte prodotti dal monitor fisico e
l'associazione alla camera sulla sessione ammessa.
