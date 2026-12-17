# BKL-046 · Identificativi Git dei residui v571

Dopo la verifica degli alberi Git, 22 dei 23 membri residui sono
stati interrogati direttamente per identificativo di blob in ciascuno
dei due repository esaminati. I due controlli positivi hanno
confermato la lettura dei repository. Tutte le 22 richieste per
repository hanno restituito HTTP 404. Il membro di 1.153.824.341
byte eccede il limite documentato di 100 MB della lettura REST dei
blob Git e rimane da verificare tramite un contenitore o altro
canale autorizzato.

Due esecuzioni hanno prodotto SHA-256
5c7da23157081f936870cf70df93bd8fe497ea8cce933bf94f704965c7904fdf.
Restano nove membri verificati e 23 privi di riscontro diretto.
Il riscontro non riguarda copie non indicizzate o conservate
altrove. Nessuna pubblicazione della capsula è stata eseguita.

[GitHub REST · Lettura di un blob Git](https://docs.github.com/en/rest/git/blobs#get-a-blob)
