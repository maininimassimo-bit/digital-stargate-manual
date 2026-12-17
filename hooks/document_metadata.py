"""Build descriptive metadata from visible document headings, never body text."""
import html
import re

FOLDERS = ('architecture/', 'project/')
LIMIT = 170
SKIP = {'purpose', 'scope', 'objective', 'scopo', 'obiettivo', 'status', 'stato',
        'introduction', 'introduzione', 'summary', 'indice', 'overview', 'sintesi'}
UNSUITABLE = re.compile(
    r'[«»<>@"{}\\|]|://|www\.|(?:^|\s)/(?!\s)|\b[0-9a-f]{12,}\b|'
    r'\b(?:\d{1,3}\.){3}\d{1,3}\b|[\x00-\x1f\u202a-\u202e\u2066-\u2069]', re.I)


def clean(text, *, numbered=False):
    # TOC titles may contain inline markup. Reject it instead of copying HTML.
    text = html.unescape(text)
    if UNSUITABLE.search(text):
        return ''
    if numbered:
        text = re.sub(r'^\s*\d{1,2}(?:\.\d+)*[.)]\s+', '', text)
    return ' '.join(text.split()).strip(' .:')


def summary(title, topics):
    quoted = [f'«{topic}»' for topic in topics]
    sections = ', '.join(quoted[:-1]) + ' e ' + quoted[-1] if len(quoted) > 1 else quoted[0]
    return f'{title}. Il documento include {sections}.'


def description(toc):
    roots = list(toc)
    if len(roots) != 1 or roots[0].level != 1:
        return None
    title = clean(roots[0].title)
    if not 10 <= len(title) <= 115:
        return None
    topics = []
    for item in roots[0].children:
        if item.level != 2:
            continue
        topic = clean(item.title, numbered=True)
        if not 5 <= len(topic) <= 70 or topic.casefold() in SKIP:
            continue
        if topic.casefold() in title.casefold() or topic in topics:
            continue
        candidate = summary(title, topics + [topic])
        if len(candidate) <= LIMIT:
            topics.append(topic)
        if len(topics) == 3:
            break
    if len(topics) < 2:
        return None
    return summary(title, topics)


def on_page_content(html, *, page, **kwargs):
    if page.file.src_uri.startswith(FOLDERS) and 'description' not in page.meta:
        text = description(page.toc)
        if text:
            page.meta['description'] = text
    return html
