"""Embed the late home stylesheet in the generated root page only."""
import re
from pathlib import Path

LINK = re.compile(r'<p><link rel="stylesheet" href="\./styles/enterprise-home\.css(?:\?v=[\w.-]+)?"></p>')
IMAGE = 'url("../assets/images/osservatorio-hero.jpg")'


def embed(output, css):
    if len(LINK.findall(output)) != 1 or output.count('</head>') != 1:
        raise ValueError('Unexpected home stylesheet placement')
    # Moving CSS to the document changes the base URL. Review new dependencies first.
    if re.search(r'</style|@import|url\s*\(', css.replace(IMAGE, ''), re.I):
        raise ValueError('Review home CSS before embedding')
    css = css.replace(IMAGE, 'url("./assets/images/osservatorio-hero.jpg")')
    return LINK.sub('', output).replace('</head>', '<style data-dsg-home-css>' + css + '</style></head>')


def on_post_page(output, *, page, config, **kwargs):
    if page.file.src_uri != 'index.md':
        return output
    css = Path(config.docs_dir, 'styles', 'enterprise-home.css').read_text(encoding='utf-8')
    return embed(output, css)
