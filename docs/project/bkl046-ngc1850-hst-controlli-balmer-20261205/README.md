# NGC 1850, controllo stellare delle bande Balmer di 617

Il piano seleziona i comparatori per colore e magnitudine Gaia e per qualita e isolamento astrometrico. Dei 3308 record Gaia DR3, 287 passano la preselezione estesa. L'impronta comune molto piu piccola delle pose UVIS2, le maschere, il controllo dei centri e il rapporto segnale/rumore nelle bande di appoggio riducono il numero effettivamente misurabile. La soglia di rapporto segnale/rumore riguarda le bande di appoggio e non la banda Balmer. [Catalogo Gaia DR3 e definizioni dei campi](https://gea.esac.esa.int/archive/documentation/GDR3/Gaia_archive/chap_datamodel/sec_dm_main_source_catalogue/ssec_dm_gaia_source.html)

A raggio 5 pixel, tutti i nove controlli misurabili della selezione estesa danno contrasto F487N negativo. La mediana e -9,84%, contro -14,88% per 617. La selezione stretta comprende sei controlli, anch'essi tutti negativi, con mediana -9,17%. A raggio 8 pixel restano tre controlli nella selezione estesa e uno nella stretta. Il valore di 617 (-10,78%) si colloca all'interno dell'intervallo osservato dei tre controlli, da -12,97% a -3,00%.

Per F656N a 5 pixel la selezione estesa ha otto controlli e un'ampia dispersione. Il contrasto di 617 e -16,50% e uno degli otto valori e piu basso. Il campione non assume che le stelle prive di dati DQ o fuori dall'impronta abbiano un comportamento simile. I ranghi sono descrittivi e la selezione per colore non determina tipo spettrale o assorbimento. Non si stima un profilo fotosferico o un flusso di riga.

Le quattro aperture di 617 riproducono il precedente calcolo corretto a meno di 1e-10 sul contrasto. Due esecuzioni del rapporto hanno lo stesso SHA-256 7380c311a4e4895185656e4bc9d0193016dac36f7ac4a8bdbb0cd9b994c838d9. Sono rimasti nel rapporto i candidati che non hanno contribuito al confronto. [Correzioni d'area e apertura](../bkl046-ngc1850-hst-correzioni-balmer-20261205/README.md)

    python -B controlli.py DIRECTORY_CONTROLLI DIRECTORY_FITS DIRECTORY_CORREZIONI nuovo-riscontro.json
