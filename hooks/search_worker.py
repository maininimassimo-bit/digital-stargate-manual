"""Build a separate search worker only for the reviewed Material bundle."""
import hashlib
import re

from mkdocs.structure.files import File

ROOT = 'assets/javascripts/workers/'
SOURCES = {
    ROOT + 'search.2c215733.min.js': 'cfb35333fafd6d2eb148eba21452849fb7fbde32fdfbf986836573f963106188',
    ROOT + 'search.a7633da7.min.js': 'da1b3df5e5f00cc73083c9e21ff0ec28bde85cd247057bdd05b7a167e5903bd4',
}
CONFIG = re.compile(r'(<script id="__config" type="application/json">[^<]*?"search": "(?:[^"<]*/)?)'
                    + '(' + '|'.join(map(re.escape, SOURCES)) + ')(?=")')
_variants = {}


def optimize(path, source):
    if hashlib.sha256(source).hexdigest() != SOURCES.get(path):
        return None
    # Lunr Builder.add converts the same Token to a property key repeatedly.
    # Convert once per occurrence, retaining the Token itself for position metadata.
    start = source.index(b'var x=f[m];if(l[x]==null')
    end = source.index(b't.Builder.prototype.calculateAverageFieldLengths=', start)
    loop = source[start:end].replace(b'[x]', b'[termKey]')
    loop = loop.replace(b'var x=f[m];', b'var x=f[m],termKey=String(x);')
    # The upstream source map only applies to the untouched original.
    variant = (source[:start] + loop + source[end:]).split(b'//# sourceMappingURL=')[0]
    if path == ROOT + 'search.a7633da7.min.js':
        # Lunr minimizes its trie by keying each node on its sorted edges.
        # Each edge is one character followed by a decimal child ID. Without
        # an end marker, 0 -> 123 collides with 0 -> 1 followed by 2 -> 3.
        # Keep the final bit and the edge order.
        key = b'e=e+s+o.id'
        if variant.count(key) != 1:
            raise ValueError('Unexpected TokenSet key builder')
        variant = variant.replace(key, key + b'+":"')
    return variant


def on_files(files, *, config, **kwargs):
    _variants.clear()
    for path in SOURCES:
        original = files.get_file_from_path(path)
        if original is None:
            continue
        content = optimize(path, original.content_bytes)
        if content is None:
            continue
        name = ROOT + 'dsg-search.' + hashlib.sha256(content).hexdigest()[:16] + '.js'
        if files.get_file_from_path(name) is not None:
            raise ValueError('Search worker path already occupied')
        files.append(File.generated(config, name, content=content))
        _variants[path] = name


def on_post_page(output, **kwargs):
    if _variants and output.count('<script id="__config" type="application/json">') == 1:
        return CONFIG.sub(lambda m: m[1] + _variants.get(m[2], m[2]), output, count=1)
    return output


def on_post_template(output, *, template_name, **kwargs):
    return on_post_page(output) if template_name == '404.html' else output
