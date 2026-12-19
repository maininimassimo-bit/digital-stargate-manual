#!/usr/bin/env python3
import argparse,json
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle

class SectionHeading(Paragraph):
    def draw(self):
        # The canvas is translated to this paragraph's lower-left corner.
        key = "section-" + str(self.canv.getPageNumber()) + "-" + self.getPlainText()
        self.canv.bookmarkHorizontal(key, 0, self.height)
        self.canv.addOutlineEntry(self.getPlainText(), key, level=0)
        super().draw()


def profile_cell(profiles):
    text = ", ".join(profiles or []) or "n/d"
    # Preserve the existing single-line layout when the value fits between the paddings.
    if stringWidth(text, "Helvetica", 10) <= 136:
        return text
    style = ParagraphStyle("ProfileValue", fontName="Helvetica", fontSize=10,
                           leading=12, splitLongWords=True)
    return Paragraph(escape(text), style)


def fmt_rms(v): return 'n/d' if v is None else f'{v} arcsec'

def fmt_sqm(v): return 'n/d' if v is None else f'{v:.4f} mag/arcsec2'
def main():
 p=argparse.ArgumentParser();p.add_argument('--metrics',required=True);p.add_argument('--output',required=True);a=p.parse_args()
 m=json.loads(Path(a.metrics).read_text(encoding='utf-8'));n,pd,w=m['nina'],m['phd2'],m['weather'];sqm=m.get('sqm') or {};out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
 styles=getSampleStyleSheet();title=ParagraphStyle('DSGTitle',parent=styles['Title'],alignment=TA_CENTER,fontSize=22,leading=26)
 doc=SimpleDocTemplate(str(out),pagesize=A4,rightMargin=38,leftMargin=38,topMargin=42,bottomMargin=42,lang="it-IT",title=f"Digital StarGate - Sessione {m['session_id']}")
 story=[Paragraph('Digital StarGate',title),SectionHeading(f"Report automatico sessione {escape(str(m['session_id']))}",styles['Heading2']),Spacer(1,16),SectionHeading(f"Stato: <b>{escape(str(m['severity']))}</b>",styles['Heading2']),Spacer(1,12)]
 data=[['KPI','Valore'],['Pose LIGHT avviate',str(n['light_started'])],['Pose LIGHT completate',str(n['light_completed'])],['Pose LIGHT fallite esplicitamente',str(n['light_failed_explicit'])],['Integrazione LIGHT',f"{n['integration_seconds']/3600:.2f} h"],['Autofocus avviati',str(n['autofocus_started'])],['Dither',str(n['dither_requests'])],['Segmenti guida PHD2',str(pd['guide_segments'])],['Profili PHD2',profile_cell(pd.get('equipment_profiles'))],['Campioni guida validi',str(pd['guide_samples_valid'])],['Campioni saturi inclusi',str(pd.get('guide_samples_saturated','n/d'))],['Campioni rifiutati',str(pd.get('guide_samples_rejected','n/d'))],['Settling falliti',('n/d' if pd.get('settling_failures') is None else str(pd['settling_failures']))],['RMS AR',fmt_rms(pd['rms_ra_arcsec'])],['RMS DEC',fmt_rms(pd['rms_dec_arcsec'])],['RMS totale',fmt_rms(pd['rms_total_arcsec'])],['Lost Star',str(pd['lost_star_events'])],['PulseGuide failures',('n/d' if pd['pulse_guide_failures'] is None else str(pd['pulse_guide_failures']))],['SQM minimo',fmt_sqm(sqm.get('min_mag_arcsec2'))],['SQM medio',fmt_sqm(sqm.get('mean_mag_arcsec2'))],['SQM massimo',fmt_sqm(sqm.get('max_mag_arcsec2'))],['Campioni meteo',str(w['weather_rows_total'])],['Meteo Unsafe - finestra completa',str(w['weather_rows_unsafe_full_window'])]]
 t=Table(data,colWidths=[310,150],repeatRows=1,splitInRow=1);t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#243447')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('GRID',(0,0),(-1,-1),0.5,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f2f4f7')]),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]))
 story += [t,Spacer(1,18),SectionHeading('Anomalie e osservazioni',styles['Heading2'])]
 for x in m.get('severity_reasons',[]):story.append(Paragraph(f"• {escape(str(x))}",styles['BodyText']))
 story += [Spacer(1,12),Paragraph('Nota: l RMS PHD2 usa gli scarti grezzi RA/DEC convertiti con la scala pixel del segmento; il settling e escluso e STAR_SATURATED (ErrorCode 1) e incluso ma tracciato separatamente.',styles['BodyText']),Spacer(1,8),Paragraph('Nota: i valori SQM provengono dalla proiezione canonica della sessione; n/d indica telemetria SQM non disponibile. La telemetria SQM e scientifica e non costituisce Safety Authority.',styles['BodyText']),Spacer(1,8),Paragraph('Nota: lo stato meteo Unsafe dell intera finestra e informativo fino alla correlazione con sequenza attiva e cupola aperta.',styles['BodyText'])]
 scope=n.get('acquisition_scope')
 if pd.get('event_attribution',{}).get('state')=='PARTIAL':story.append(Paragraph('Alcuni eventi PHD2 non sono attribuibili con certezza alla finestra: il contatore n/d indica incertezza, non zero. Riferimenti nel normalizzato sorgente.',styles['BodyText']))
 if scope:
  story += [Spacer(1,12),SectionHeading('Attribuzione temporale',styles['Heading2']),Paragraph(escape(f"Metodo {scope['method_version']}. Finestra manifest: {scope['start_local']} - {scope['end_local']} ({scope['timezone_id']}). Avvio incluso, fine esclusa; completamento della stessa posa ammesso oltre la fine. Avvii LIGHT esterni esclusi: {scope['excluded_light_starts']}. RAW conservati."),styles['BodyText'])]
  if n['light_started']==0 and n['light_completed']==0:story.append(Paragraph('Pacchetto tecnico senza nuove acquisizioni LIGHT.',styles['BodyText']))
 doc.build(story)
if __name__=='__main__':main()
