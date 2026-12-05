# Filtri dei compositi WFPC2

La ricerca precedente lasciava sei prodotti marcati come detection senza informazioni sulla banda. Per ciascuno, MAST ha restituito un intervallo HTTP 206 da cui è stato isolato l'header FITS primario completo. Le parole chiave DnnnDATA identificano gli ingressi drizzle e conservano l'etichetta del filtro. Sono state rilette 22 radici distinte di esposizione, con l'elenco dei chip conservato.

| Composito | Filtri degli ingressi |
|---|---|
| 8059 / he | F300W, F450W, F606W, F814W |
| 8090 / kc | F606W |
| 8090 / mf | F606W |
| 8702 / 03 | F547M |
| 8702 / 04 | F547M |
| 9319 / iu | F300W, F606W |

Nessuno dei sei compositi include una delle bande strette rosse cercate. Sono stati letti gli header, senza valutare l'impronta o la morfologia dei pixel. Il risultato risolve l'ambiguità dei sei compositi nel censimento MAST. La qualifica bidimensionale resta aperta.

Gli header completi sono conservati su H. Due letture hanno prodotto lo stesso SHA-256 b0eee92d95c15e4ae68adce5d588f337167718885c5ba98a72bc1e7c6bc36e7f.

    python -B verifica-compositi.py DIRECTORY_CENSIMENTO nuovo-riscontro.json acquire

[Documentazione HLA sui prodotti combinati e sulla provenienza drizzle](https://hla.stsci.edu/hla_faq.html)
