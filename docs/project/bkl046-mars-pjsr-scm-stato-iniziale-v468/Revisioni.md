# Revisioni indipendenti v468

ARB approva offline l'osservatore con SHA-256 b38a5c8a3f43115a5c1eac649c51b8f88dbc85017e874db137f8e39b5f955ef9. Dieci contrasti verificati in memoria, inclusi PID ignorati fuori da RUNNING e stato terminale con codici zero e uscita osservata.

RQ approva offline lo stesso osservatore. La replica con Python ha prodotto un riscontro identico byte per byte, SHA-256 4686e21034b2c13b391237d956abcdc01425b0fecb81c439eda619969de059f8. I due testimoni hanno verificato l'uscita reale zero e la reiezione di quella non zero.

Le approvazioni riguardano il delta offline. Occorre la revisione indipendente dell'esecutore di ripresa e della sua custodia prima del collaudo SCM.
