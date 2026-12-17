"""Verify the generated session report catalog and representative content."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pypdf import PdfReader


class ReportAccessibilityTest(unittest.TestCase):
    def test_synthetic_report_language_and_content(self):
        metrics = {
            'session_id': 'SYNTHETIC-DEMO', 'severity': 'TEST',
            'nina': dict(light_started=2, light_completed=2, light_failed_explicit=0,
                         integration_seconds=120, autofocus_started=1, dither_requests=1),
            'phd2': dict(guide_segments=1, guide_samples_valid=20, rms_ra_arcsec=.4,
                         rms_dec_arcsec=.3, rms_total_arcsec=.5, lost_star_events=0,
                         pulse_guide_failures=0),
            'weather': dict(weather_rows_total=10, weather_rows_unsafe_full_window=0),
        }
        generator = Path(__file__).resolve().parents[2] / 'dsg-analytics/reporter/generate_pdf_report.py'
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'metrics.json'
            output = Path(directory) / 'report.pdf'
            source.write_text(json.dumps(metrics), encoding='utf-8')
            subprocess.run([sys.executable, str(generator), '--metrics', str(source),
                            '--output', str(output)], check=True)
            report = PdfReader(output)
            self.assertEqual(report.trailer['/Root'].get('/Lang'), 'it-IT')
            self.assertEqual(report.metadata.title, 'Digital StarGate - Sessione SYNTHETIC-DEMO')
            content = '\n'.join(page.extract_text() for page in report.pages)
            for expected in ('Report automatico sessione SYNTHETIC-DEMO', 'Pose LIGHT completate',
                             'RMS totale', '0.5 arcsec', 'Anomalie e osservazioni'):
                self.assertIn(expected, content)


if __name__ == '__main__':
    unittest.main()
