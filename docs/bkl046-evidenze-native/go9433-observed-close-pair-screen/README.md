# BKL-046 — Filtro delle coppie osservate GO-9433 sotto troncamento controllato

Le 11 coppie selezionate hanno due massimi distinti e nucleo senza flag in entrambe le esposizioni corte. Il filtro v761 viene centrato sul componente col picco maggiore in ciascuna visita. Usa le matrici SCI, DQ ed ERR osservate e un’impronta fissa di raggio 10 pixel. Si conta una segnalazione soltanto quando coincide col pixel del massimo secondario già verificato.

| Condizione | Segnalazioni esatte | Coppie segnalate in entrambe le visite |
| --- | ---: | ---: |
| Immagini originali | 22/22 | 11/11 |
| Troncamento all’85% del picco primario | 22/22 | 11/11 |
| Troncamento al 55% del picco primario | 20/22 | 10/11 |

Il troncamento è relativo al fondo locale e riutilizza le incertezze osservate. Ciascuna condizione produce anche sei picchi non associati alle coppie selezionate. Il catalogo è selezionato su coppie già risolte in entrambe le esposizioni, quindi il tasso sui controlli positivi non misura la completezza. Il troncamento digitale non ricrea il comportamento fisico di saturazione. La verifica in PixInsight resta aperta.

Per riprodurre, eseguire screen-observed.py con la directory FITS v756, report.json di observed-close-pairs e flux-crowding.py v761.
