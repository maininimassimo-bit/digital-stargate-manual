# Effetto di un piano locale sul rumore nelle pose da 340 s

Riprodurre integralmente il tentativo a 850 px di v489. La registrazione,
gli ingressi, la maschera A8, i campioni DQ e i pesi di ricampionamento
rimangono congelati.

Su ogni regione da 64 × 64 dividere i blocchi da 8 × 8 in due gruppi
a scacchiera. Alternare il gruppo di stima e quello di verifica. Per
ogni blocco di stima usare la mediana dei residui con almeno 32 pixel
validi e associare la posizione mediana dei pixel validi. Richiedere
almeno otto blocchi e rango tre per stimare ai minimi quadrati un piano
in coordinate centrate. Dallo stesso campione stimare un fondo costante
pari alla media delle mediane. Nessuna stima usa i pixel del gruppo
di verifica.

Sui soli blocchi completi 4 × 4 e 8 × 8 del gruppo di verifica calcolare
la somma dei residui corretti e normalizzarla con ERR includendo il
riuso dei pixel. Confrontare la MAD gaussiana per il fondo costante e
quella per il fondo piano sul medesimo campione. Conservare il numero di
blocchi, i due risultati aggregati e i risultati per regione. Eseguire
sia con il vicino più prossimo sia con la bilineare. Annotare la
copertura dei blocchi e confrontare il riscontro base con v489.

Questa prova verifica l'effetto di una componente lineare nelle regioni
considerate. Non distingue strutture più piccole, errore astrometrico,
residui delle sorgenti e termini strumentali.
