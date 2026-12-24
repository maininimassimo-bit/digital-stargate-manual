"""Provide a text alternative for the published Manciano map only."""
import csv
import html
import io

BTS_MAP = 'operations/lte-manciano-2026-12-17/Mappa-BTS-Manciano.html'
BTS_DATA = BTS_MAP.rsplit('/', 1)[0] + '/BTS-candidate.csv'
LABELS = b"""<script>
(() => {
  const container = document.querySelector('.folium-map');
  const map = container && window[container.id];
  if (!window.L || !map || typeof map.eachLayer !== 'function') return;
  map.eachLayer(layer => {
    if (!(layer instanceof L.Marker || layer instanceof L.Polyline)) return;
    const icon = layer.getElement();
    const tooltip = layer.getTooltip();
    if (!icon || !tooltip) return;
    const template = document.createElement('template');
    template.innerHTML = tooltip.getContent();
    const label = template.content.textContent.trim();
    if (layer instanceof L.Polyline) {
      icon.setAttribute('role', 'img');
      icon.setAttribute('aria-label', 'Direttrice verso ' + label);
      return;
    }
    const name = label.split(' | ')[0];
    if (name) icon.setAttribute('aria-label', name);
    icon.addEventListener('focus', () => {
      // Keep the focus ring outside the zoom controls and attribution strip.
      map.stop();
      map.panInside(layer.getLatLng(), {
        paddingTopLeft: [75, 110], paddingBottomRight: [75, 85], animate: false
      });
    });
    icon.addEventListener('keydown', event => {
      if (event.key === 'Escape' && layer.isPopupOpen()) {
        event.stopPropagation();
        layer.closePopup();
      }
      if (event.key === ' ') {
        event.preventDefault();
        event.stopPropagation();
        if (!event.repeat) layer.openPopup();
      }
    });
  });
})();
</script>"""


def map_access(data, raw):
    rows = list(csv.reader(io.StringIO(raw.decode('utf-8-sig')), delimiter=';'))
    if len(rows) != 20 or rows[0][:8] != ['Nome sito', 'Latitudine', 'Longitudine', 'Affiliazione riportata',
            'Identità eNodeB', 'Distanza km', 'Azimut vero °', 'Azimut magnetico °'] or any(len(r) != len(rows[0]) for r in rows):
        raise ValueError('Unexpected BTS inventory')
    fields = range(1, 8)
    entries = []
    for row in rows[1:]:
        terms = ''.join(f'<dt>{html.escape(rows[0][i])}</dt><dd>{html.escape(row[i])}</dd>' for i in fields)
        entries.append(f'<li><h2>{html.escape(row[0])}</h2><dl>{terms}</dl></li>')
    intro = """<style>
body .folium-map {max-width:100%}
.leaflet-marker-pane > [role=button]:focus-visible {
  z-index:10000!important;outline:3px solid #142554;box-shadow:0 0 0 6px white;border-radius:4px
}
.leaflet-overlay-pane path:focus-visible {stroke:#142554;stroke-width:6}
#bts-info {padding:1rem;color:#17233b;background:white;font:16px/1.5 system-ui,sans-serif;overflow-wrap:anywhere}
#bts-info h1 {font-size:1.4em;margin:0 0 .4em}
#bts-info h2 {font-size:1.15em}
#bts-info summary {cursor:pointer;font-weight:bold;padding:.5em 0;display:list-item}
#bts-info a {text-decoration:underline;color:#06458d}
#bts-info dt {font-weight:bold}
#bts-info dd {margin:0 0 .3em}
#bts-info :focus-visible {outline:3px solid #174b93;outline-offset:2px}
</style><header id="bts-info"><h1>Mappa delle BTS candidate a Manciano</h1>
<details><summary>Consulta i 19 collegamenti in formato testuale</summary>
<p>Le tre posizioni OpenCellID sono stime di cella. I siti fisici restano da verificare.
Dati derivati da OpenCellID, licenza <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</p>
<ol>"""+''.join(entries)+"""</ol></details>
<p><a href="BTS-candidate.csv">Scarica tutti i dati (CSV)</a> &middot; <a href="./">Dossier LTE di Manciano</a></p>
<p>La cartografia richiede risorse esterne. I dati testuali restano disponibili anche senza la mappa.</p>"""
    start = data.index(b'<div style="position:fixed;bottom:22px;')
    end = data.index(b'</div>',start)+6
    legend = data[start:end].split(b'>',1)[1][:-6]
    marker = b'<script src="Mappa-BTS-markers.js"></script>'
    if data.count(marker) != 1 or data.index(marker) < end:
        raise ValueError('Unexpected marker script')
    data = data.replace(marker, marker + LABELS)
    return data[:start]+intro.encode('utf8')+b'<p>'+legend+b'</p></header>'+data[end:]


def on_files(files, **kwargs):
    page = files.get_file_from_path(BTS_MAP)
    if page is not None:
        page.content_bytes = map_access(page.content_bytes, files.get_file_from_path(BTS_DATA).content_bytes)
    return files
