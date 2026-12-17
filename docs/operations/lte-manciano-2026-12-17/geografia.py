import csv, math, json, re, time, requests
from pathlib import Path
from geographiclib.geodesic import Geodesic
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import folium
from xml.etree import ElementTree as ET

ROOT=Path(__file__).parent
OBS=(42.48016726767645, 11.563335303045305)
DECL=3.97836
FREQS=[800,900,1800,2100,2600,700]
EXTRA_BANDS={"B28":700,"B8":900,"B1":2100,"B7":2600}
CANDIDATES=[
('Str. della Macchia',42.34449,11.60975,'candidato LTEItaly'),
('Via Aurelia',42.34252,11.61552,'candidato LTEItaly'),
('Torre Acquedotto',42.34539,11.61909,'Vodafone'),
('Campeggio Riva dei Tarquini',42.29538,11.63406,'candidato LTEItaly'),
('Str. Murelle Montalto',42.31646,11.63707,'candidato LTEItaly'),
('eNodeB 320080 (stima OpenCellID cella settore 0)',42.3449,11.6229,'Iliad - 1 campione, range 1 km'),
('eNodeB 320310 (stima OpenCellID cella settore 0)',42.3011,11.6327,'Iliad - 1 campione, range 1 km'),
('eNodeB 67444 (stima OpenCellID cella settore 31)',42.3595,11.6447,'Vodafone 222/10 - 1 campione, range 1 km'),
('Poggio Greppone (Manciano)',42.50968,11.45890,'candidato'),
('Le Memorie (Montalto di Castro)',42.39611,11.53823,'candidato'),
('Via dei Glicini (Pescia Romana)',42.39559,11.49558,'candidato'),
('Via Aurelia (Capalbio)',42.41274,11.45833,'candidato'),
('Poggio alla Penna (Manciano)',42.55381,11.42693,'candidato'),
('SP159 (Manciano)',42.60033,11.51807,'candidato'),
('Campo Sportivo (Farnese)',42.54624,11.73093,'candidato'),
('Poggio Greppone (Vodafone)',42.50969,11.45899,'Vodafone'),
('Ristorante Il Tortello (Pescia Fiorentina)',42.43929,11.47969,'Vodafone'),
('Vepre (Ischia di Castro)',42.50776,11.68825,'Vodafone'),
('Montalto di Castro (Vodafone)',42.39693,11.53469,'Vodafone'),
]
# Le coordinate di cella sono stimate. I siti LTE Italy sono candidati senza associazione certa agli eNodeB osservati.
g=Geodesic.WGS84
CACHE={p['name']:p for p in json.loads((ROOT/'Profili-DEM-Fresnel.json').read_text(encoding='utf-8'))} if (ROOT/'Profili-DEM-Fresnel.json').exists() else {}
def elevation(points):
    r=requests.get('https://api.opentopodata.org/v1/srtm30m',params={'locations':'|'.join(f'{a:.6f},{b:.6f}' for a,b in points)},timeout=40)
    r.raise_for_status()
    return [p['elevation'] for p in r.json()['results']]
def profile(a,b):
    line=g.InverseLine(*a,*b)
    count=81
    distances=[line.s13*i/(count-1) for i in range(count)]
    points=[(p['lat2'],p['lon2']) for p in (line.Position(s) for s in distances)]
    h=elevation(points)
    return distances,h
def fspl(f,d):
    return 32.44+20*math.log10(f)+20*math.log10(d/1000)
m=folium.Map(location=OBS,zoom_start=11,tiles='OpenStreetMap')
folium.Marker(OBS,tooltip='Cupola - WGS84',popup='Quota terreno DEM circa 152-153 m',icon=folium.Icon(color='green',icon='home')).add_to(m)
ns='http://www.opengis.net/kml/2.2'
ET.register_namespace('',ns)
kml=ET.Element('{'+ns+'}kml')
doc=ET.SubElement(kml,'{'+ns+'}Document')
def child(p,n,v=None):
    e=ET.SubElement(p,'{'+ns+'}'+n)
    e.text=v
    return e
def placemark(name,coordinates,line=False):
    p=child(doc,'Placemark')
    child(p,'name',name)
    t=child(p,'LineString' if line else 'Point')
    if line: child(t,'tessellate','1')
    child(t,'coordinates',' '.join(f'{lon},{lat},0' for lat,lon in coordinates))
placemark('Cupola', [OBS])
fields=['Nome sito','Latitudine','Longitudine','Affiliazione riportata','Identità eNodeB','Distanza km','Azimut vero °','Azimut magnetico °','Quota terreno cupola m','Quota terreno sito m','Dislivello terreno m','Elevazione geometrica con antenna 4 m / BTS 25 m °','LOS simulato k=4/3','Minimo margine LOS m','Minimo margine 60% F1 B3 m','Minimo margine 60% F1 B20 m','Fonte DEM']+[f'FSPL {f} MHz dB' for f in FREQS]
fields += ['LOS geometrica k=1','Margine minimo ottico k=1 m','Distanza punto critico ottico km']
fields += [f'Minimo margine 60% F1 {band} m' for band in EXTRA_BANDS]
rows=[]
profiles=[]
for name,lat,lon,who in CANDIDATES:
    z=g.Inverse(*OBS,lat,lon)
    d=z['s12']; az=z['azi1']%360
    row=[name,lat,lon,who,('stima cella, sito fisico non verificato' if name.startswith('eNodeB') else 'non associato agli eNodeB osservati'),round(d/1000,3),round(az,2),round((az-DECL)%360,2)]
    additional=[]
    try:
        if name in CACHE:
            s,h=CACHE[name]['distance'],CACHE[name]['dem']
            source=CACHE[name].get('source','Copernicus GLO-90 / Open-Meteo')
        else:
            s,h=profile(OBS,(lat,lon))
            source='SRTM 30m / OpenTopodata'
            time.sleep(1.1)
        # Ipotesi illustrative, misure antenne non disponibili.
        curvature=[x*(d-x)/(2*(4/3)*6371008.8) for x in s]
        obstacle=[hh+c for hh,c in zip(h,curvature)]
        los=[h[0]+4+(h[-1]+25-h[0]-4)*x/d for x in s]
        fresnel={f:[math.sqrt(max(0,(299792458/(f*1e6))*x*(d-x)/d)) for x in s] for f in ([1800,800,2100] if name.startswith('eNodeB 67444') else [1800,800])}
        gap=[a-b for a,b in zip(los,obstacle)]
        margins={f:[g-0.6*r for g,r in zip(gap,rr)] for f,rr in fresnel.items()}
        row += [h[0],h[-1],round(h[-1]-h[0],1),round(math.degrees(math.atan2(h[-1]+25-h[0]-4,d)),3),'sì' if min(gap)>0 else 'no',round(min(gap),1),round(min(margins[1800]),1),round(min(margins[800]),1),source]
        optical_gap=[a-b-x*(d-x)/(2*6371000) for x,a,b in zip(s,los,h)]
        critical=min(range(len(optical_gap)),key=lambda i: optical_gap[i])
        optical_min=optical_gap[critical]
        additional=['sì' if optical_min>0 else ('limite' if abs(optical_min)<1e-6 else 'no'),round(optical_min,1),round(s[critical]/1000,3)]
        for f in EXTRA_BANDS.values():
            radius=[math.sqrt(max(0,(299792458/(f*1e6))*x*(d-x)/d)) for x in s]
            additional.append(round(min(gap0-0.6*r for gap0,r in zip(gap,radius)),1))
        profiles.append({'name':name,'source':source,'distance':s,'dem':h,'curved':obstacle,'los':los,'fresnel':fresnel})
    except Exception as e:
        print(name,repr(e),flush=True)
        row += ['']*9
        additional=['']*(3+len(EXTRA_BANDS))
    row += [round(fspl(f,d),2) for f in FREQS]
    row += additional
    rows.append(row)
    txt=f'{name} | {d/1000:.2f} km | vero {az:.1f}° | magnetico {(az-DECL)%360:.1f}° | ubicazione provvisoria'
    color='orange' if name.startswith('eNodeB') else ('red' if who=='Vodafone' else 'blue')
    folium.Marker([lat,lon],tooltip=txt,popup=txt,icon=folium.Icon(color=color)).add_to(m)
    folium.PolyLine([OBS,(lat,lon)],color=color,weight=2,opacity=0.6,tooltip=txt).add_to(m)
    placemark(txt,[(lat,lon)])
    placemark('Direttrice: '+txt,[OBS,(lat,lon)],True)
    print(txt,flush=True)
m.get_root().html.add_child(folium.Element('<div style="position:fixed;bottom:22px;left:22px;background:white;padding:10px;z-index:9999;border:1px solid #444">Verde: cupola &nbsp; Blu: candidato &nbsp; Rosso: candidato Vodafone<br>Arancio: stime di cella OpenCellID, sito fisico da verificare.</div>'))
map_path=ROOT/'Mappa-BTS-Manciano.html'
m.save(str(map_path))
# Preserve the generated map behavior while conforming to the portal's no-inline-JavaScript gate.
html=map_path.read_text(encoding='utf-8')
html=html.replace('<html>','<html lang="it">',1).replace('<head>','<head>\n    <title>Mappa delle BTS candidate – Manciano</title>',1)
html=html.replace('initial-scale=1.0, maximum-scale=1.0, user-scalable=no','initial-scale=1.0')
script_names=iter(['Mappa-BTS-config.js','Mappa-BTS-markers.js'])
def external_script(match):
    name=next(script_names)
    (ROOT/name).write_text('\n'.join(line.rstrip() for line in match.group(1).strip().splitlines())+'\n',encoding='utf-8')
    return f'<script src="{name}"></script>'
html=re.sub(r'<script>\s*(.*?)\s*</script>',external_script,html,flags=re.DOTALL)
map_path.write_text('\n'.join(line.rstrip() for line in html.splitlines()).rstrip()+'\n',encoding='utf-8')
ET.ElementTree(kml).write(ROOT/'Mappa-BTS-Manciano.kml',encoding='utf-8',xml_declaration=True)
with (ROOT/'BTS-candidate.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';'); w.writerow(fields); w.writerows(rows)
if profiles:
    from matplotlib.backends.backend_pdf import PdfPages
    with PdfPages(ROOT/'Profili-DEM-Fresnel.pdf') as pdf:
        for p in profiles:
            x=[s/1000 for s in p['distance']]
            fig,ax=plt.subplots(figsize=(11,6))
            ax.plot(x,p['dem'],label='DEM '+p['source'],color='#6b7280',linestyle=':')
            ax.fill_between(x,p['curved'],min(p['dem'])-10,color='#9ca3af',alpha=.5,label='Terreno + curvatura k=4/3')
            ax.plot(x,p['los'],color='black',label='LOS antenna +4 / +25 m (ipotesi)')
            bands=[(800,'#2070a0'),(1800,'#e57517')]
            if 2100 in p['fresnel']:
                bands.append((2100,'#28834d'))
            for f,col in bands:
                r=p['fresnel'][f]
                ax.plot(x,[a-b for a,b in zip(p['los'],r)],color=col,label=f'Banda {f} MHz limite F1')
                ax.plot(x,[a-.6*b for a,b in zip(p['los'],r)],color=col,linestyle='--',label=f'Banda {f} MHz limite 60% F1')
            ax.set_title(p['name']+' — posizione provvisoria')
            ax.set_xlabel('Distanza dalla cupola (km)'); ax.set_ylabel('Quota (m)')
            ax.legend(loc='best',fontsize=8,ncol=2); ax.grid(alpha=.2)
            fig.text(.10,.025,'Modello illustrativo: DEM pubblico; quote antenne ipotetiche; vegetazione ed edifici non risolti',fontsize=9)
            fig.tight_layout(rect=(0,.06,1,1))
            pdf.savefig(fig); plt.close(fig)
    (ROOT/'Profili-DEM-Fresnel.json').write_text(json.dumps(profiles,ensure_ascii=False),encoding='utf-8')
