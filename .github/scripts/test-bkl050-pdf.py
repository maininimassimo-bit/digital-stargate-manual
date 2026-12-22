"""Verify the generated session report catalog and representative content."""
import json
import runpy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from pypdf import PdfReader
from reportlab.pdfbase.pdfmetrics import stringWidth


audit = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-pdf-equivalence.py')))


class PublishedCopiesTest(unittest.TestCase):
    def test_incomplete_http_response_cannot_match_local_file(self):
        from http.client import HTTPResponse
        from io import BytesIO
        from unittest.mock import Mock

        module = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-pdf.py')))
        data = b'%PDF-1.7 synthetic'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'sample.pdf'
            path.write_bytes(data)
            for framing, body, expected in [
                (b'Content-Length: 19', data, 'length_mismatch'),
                (b'Content-Length: 18', data, 'ok'),
                (b'', data, 'ok'),
                (b'Content-Length: invalid', data, 'invalid_length'),
                (b'Content-Length: 18\r\nContent-Length: 19', data, 'invalid_length'),
                (b'Transfer-Encoding: chunked\r\nContent-Length: 18', data, 'invalid_length'),
                (b'Transfer-Encoding: chunked', b'12\r\n'+data+b'\r\n0\r\n\r\n', 'ok'),
                (b'Transfer-Encoding: chunked', b'12\r\n'+data, 'read_error'),
            ]:
                with self.subTest(framing=framing, expected=expected):
                    headers = b'HTTP/1.1 200 OK\r\nContent-Type: application/pdf\r\n'
                    if framing:
                        headers += framing+b'\r\n'
                    sock = Mock()
                    sock.makefile.return_value = BytesIO(headers+b'\r\n'+body)
                    response = HTTPResponse(sock)
                    response.begin()
                    opener = Mock()
                    opener.open.return_value = response
                    row = module['published_copy'](path, root, opener)
                    self.assertEqual(row['matched'], expected == 'ok')
                    self.assertEqual(row['outcome'], expected)

    def test_exact_pdf_required(self):
        from io import BytesIO
        from email.message import Message
        from unittest.mock import Mock
        from urllib.error import HTTPError

        module = runpy.run_path(str(Path(__file__).with_name('audit-bkl050-pdf.py')))
        opener = Mock()
        data = b'%PDF-1.7 synthetic'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / 'test file.pdf'
            path.write_bytes(data)
            for status, mime, body, outcome in [
                (200, 'application/pdf', data, 'ok'),
                (200, 'text/html', data, 'wrong_mime'),
                (206, 'application/pdf', data, 'http_status'),
                (200, 'application/pdf', data[:-1], 'different_copy'),
                (200, 'application/pdf', data+b'x', 'oversized'),
                (200, 'application/pdf', data[:-1]+b'x', 'different_copy'),
                (200, 'application/pdf', b'html', 'invalid_pdf'),
            ]:
                response = BytesIO(body)
                response.status = status
                response.headers = Message()
                response.headers['Content-Type'] = mime
                opener.open.return_value = response
                row = module['published_copy'](path, root, opener)
                self.assertEqual(row['matched'], outcome == 'ok')
                self.assertEqual(row['outcome'], outcome)
                self.assertEqual('received_sha256' in row, outcome in ('ok', 'different_copy'))
                self.assertTrue(opener.open.call_args.args[0].full_url.endswith('/test%20file.pdf'))
            for error in [HTTPError('test', 503, 'unavailable', {}, None), TimeoutError()]:
                opener.open.side_effect = error
                row = module['published_copy'](path, root, opener)
                self.assertFalse(row['matched'])
                self.assertEqual(row['error_type'], type(error).__name__)
                self.assertEqual(row['outcome'], 'http_status' if isinstance(error, HTTPError) else 'request_error')


class ReportAccessibilityTest(unittest.TestCase):
    def metrics(self):
        metrics = {
            'session_id': 'SYNTHETIC-DEMO', 'severity': 'TEST',
            'nina': dict(light_started=2, light_completed=2, light_failed_explicit=0,
                         integration_seconds=120, autofocus_started=1, dither_requests=1),
            'phd2': dict(guide_segments=1, guide_samples_valid=20, rms_ra_arcsec=.4,
                         rms_dec_arcsec=.3, rms_total_arcsec=.5, lost_star_events=0,
                         pulse_guide_failures=0),
            'weather': dict(weather_rows_total=10, weather_rows_unsafe_full_window=0),
        }
        return metrics

    def render(self, metrics):
        generator = Path(__file__).resolve().parents[2] / 'dsg-analytics/reporter/generate_pdf_report.py'
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'metrics.json'
            output = Path(directory) / 'report.pdf'
            source.write_text(json.dumps(metrics), encoding='utf-8')
            subprocess.run([sys.executable, str(generator), '--metrics', str(source),
                            '--output', str(output)], check=True)
            return PdfReader(output)

    def test_synthetic_report_language_and_content(self):
        report = self.render(self.metrics())
        self.assertEqual(report.trailer['/Root'].get('/Lang'), 'it-IT')
        self.assertEqual(report.metadata.title, 'Digital StarGate - Sessione SYNTHETIC-DEMO')
        content = '\n'.join(page.extract_text() for page in report.pages)
        for expected in ('Report automatico sessione SYNTHETIC-DEMO', 'Pose LIGHT completate',
                         'RMS totale', '0.5 arcsec', 'Anomalie e osservazioni'):
            self.assertIn(expected, content)

    def test_table_continuation(self):
        metrics = self.metrics()
        metrics['phd2']['equipment_profiles'] = ['PROFILE' + 'Z' * 1800]
        report = self.render(metrics)
        pages = [page.extract_text() for page in report.pages]
        self.assertGreater(len(pages), 1)
        self.assertEqual(sum(text.count('Z') for text in pages), 1800)
        expected = metrics['phd2']['equipment_profiles'][0]
        self.assertEqual(audit['profile_value']('\f'.join(pages), expected), expected)
        for text in pages:
            if 'ZZ' in text or 'RMS totale' in text:
                self.assertIn('KPI', text)
                self.assertIn('Valore', text)

    def test_profile_width_and_bookmarks(self):
        metrics = self.metrics()
        profile = 'PROFILE_' + 'Z' * 84
        metrics['phd2']['equipment_profiles'] = [profile]
        metrics['severity_reasons'] = ['A < B & C > D'] + ['Testo di prova'] * 45
        metrics['nina']['acquisition_scope'] = dict(
            method_version='v1', start_local='2026-07-14', end_local='2026-07-15',
            timezone_id='Europe/Rome', excluded_light_starts=0)
        report = self.render(metrics)
        pages = [page.extract_text() for page in report.pages]
        self.assertEqual(audit['profile_value']('\f'.join(pages), profile), profile)
        self.assertTrue(audit['method_checks'](' '.join(pages), '')['pdf_method_notes'])
        lines = []
        def measure(text, cm, tm, font, size):
            if 'Z' in text or 'PROFILE_' in text:
                self.assertEqual(size, 10)
                lines.append(text.strip())
        for page in report.pages:
            page.extract_text(visitor_text=measure)
        self.assertEqual(''.join(lines), profile)
        self.assertTrue(all(stringWidth(line, 'Helvetica', 10) <= 136.01 for line in lines))
        self.assertIn('A < B & C > D', ' '.join(' '.join(pages).split()))
        self.assertGreater(len(pages), 1)
        self.assertEqual([item.title for item in report.outline],
                         ['Report automatico sessione SYNTHETIC-DEMO', 'Stato: TEST',
                          'Anomalie e osservazioni',
                          'Attribuzione temporale'])
        for item in report.outline:
            index = report.get_destination_page_number(item)
            self.assertGreaterEqual(index, 0)
            self.assertIn(item.title, pages[index])


if __name__ == '__main__':
    unittest.main()
