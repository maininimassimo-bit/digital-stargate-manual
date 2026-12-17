# BKL-046 — Campo DECam fuori campione NGC7793

Le coordinate di sei campi sono state fissate prima della ricerca su NOIRLab. Il protocollo esclude quattro programmi già usati e richiede prodotti g/r pubblici con SCI/DQ, tempi uguali, stessa notte e puntamenti compatibili. Il filtro dei metadati ha restituito una sola coppia idonea. È NGC7793, programma 2022B-297190, con due pose da 50 s separate da 78,92 s. Le identità sono c4d_221017_050723 in g e c4d_221017_050842 in r. [Coordinate dei campi](https://asd.gsfc.nasa.gov/archive/galex/surveys/NGS.html)

Sono stati acquisiti e riletti quattro FITS con i soli CCD N4, N12, S4 e S12. Le identità e le dimensioni SCI/DQ coincidono. Le intersezioni delle scatole WCS interne coprono dal 99,45% al 99,47% della scatola minore sui quattro CCD, oltre la soglia del 50%. Le quattro repliche dei rapporti sono identiche. Questa soglia è un controllo preliminare. L'accettazione delle stelle richiede ancora la proiezione WCS effettiva nelle due immagini e la verifica di indipendenza degli identificativi Gaia.

La coppia è stata fissata prima di qualsiasi valutazione dei pixel. Il prossimo passaggio applica la fotometria congelata e la stima g con CCD escluso. Sono ancora aperte la verifica fotometrica fuori campione e la prova nativa PixInsight.
