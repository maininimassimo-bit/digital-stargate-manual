# Ricerca di un riferimento bidimensionale indipendente

Le coordinate di SMP18, SMP19, SMP27 e SMP30 provengono dal censimento STIS. In MAST TAP sono state esaminate le immagini HST con centri entro ±0,25° in ascensione retta e ±0,085° in declinazione. Le 507 righe includono prodotti multipli e risultati duplicati fra le finestre. Nessuna osservazione con limiti spettrali disponibili ha una banda entro 200 Å che si sovrappone al complesso Hα + [N II] definito dalla ricerca.

Trentuno identificativi distinti erano privi di limiti spettrali. La seconda query MAST ha identificato 25 immagini STIS/MIRVIS e 6 rilevamenti compositi WFPC2/PC senza etichetta di un filtro stretto. Per i compositi non sono ricostruite tutte le esposizioni costituenti. La ricerca HST riguarda i centri e la metadatazione indicati, e non equivale a un controllo di tutte le impronte delle osservazioni circostanti.

ESO ObsCore non restituisce cubi che contengano le quattro coordinate e coprano 6560–6590 Å. Questi risultati lasciano aperta la validazione bidimensionale. I profili STIS lungo l'asse trasversale restano utilizzabili nello specifico confronto differenziale.

Le risposte MAST ed ESO complete sono su H. Due riletture hanno prodotto lo stesso rapporto.

    python -B cerca-riferimenti-2d.py DIRECTORY_CENSIMENTO nuovo-riscontro.json acquire

- [MAST TAP CAOM](https://mast.stsci.edu/vo-tap/api/v0.1/caom/examples)
- [ESO ObsCore e ricerca per impronta](https://archive.eso.org/programmatic/HOWTO/jupyter/how_to_query_for_reduced_data/ESO_How_to_query_for_reduced_data.html)
