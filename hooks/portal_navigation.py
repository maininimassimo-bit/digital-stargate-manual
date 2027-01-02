"""Build-time discoverability index; no copies of scientific data or runtime fetches."""
import re

_navigation = None


def on_nav(nav, **kwargs):
    global _navigation
    _navigation = nav
    return nav


# Collapse indentation in the primary navigation only. Keep one separator
# so adjacent inline elements and accessible labels retain their boundaries.
_NAV_PADDING = re.compile(r'(?<=>)[ \t\r\n]*\n[ \t\r\n]*(?=<)')
_SENSITIVE = re.compile(r'<(?:pre|textarea|script|style|code|svg|math)\b|white-space\s*:', re.I)


# Only plain, inactive Material leaves. Preserve a space at each end of
# the label itself and keep separators between adjacent list items.
_LEAF = re.compile(
    r'(<li class="md-nav__item">) (<a href="[^"<>]*" class="md-nav__link">) '
    r'(<span class="md-ellipsis">)[ \t\r\n]*\n[ \t\r\n]*'
    r'([^<>\s](?:[^<>\r\n]*[^<>\s])?)'
    r'[ \t\r\n]*\n[ \t\r\n]*</span> </a> </li>'
)


def compact_primary_navigation(markup):
    start = markup.find('<div class="md-sidebar md-sidebar--primary"')
    if start < 0:
        return markup
    end = markup.find('<div class="md-sidebar md-sidebar--secondary"', start)
    if end < 0:
        return markup
    primary = markup[start:end]
    if _SENSITIVE.search(primary):
        return markup
    primary = _NAV_PADDING.sub(' ', primary)
    if '<!--' not in primary:
        primary = _LEAF.sub(r'\1\2\3 \4 </span></a></li>', primary)
    return markup[:start] + primary + markup[end:]


def on_env(env, *, config, files):
    env.filters['dsg_compact_primary_nav'] = compact_primary_navigation
    listed = {p.file.src_uri for p in _navigation.pages}
    names = {
        'architecture': 'Architettura — documenti complementari',
        'project': 'Governance — registri e documenti complementari',
        'session-reports': 'Sessioni — report individuali',
        'chapters': 'Manuale tecnico — approfondimenti',
        'ui': 'Interfaccia e navigazione',
        'developer': 'Sviluppo e pubblicazione',
        'releases': 'Note di rilascio',
    }
    groups = {}
    for file in files.documentation_pages():
        if file.src_uri in listed or not file.page:
            continue
        folder = file.src_uri.split('/')[0]
        title = names.get(folder, folder.replace('-', ' ').capitalize())
        groups.setdefault(title, []).append({'title': file.page.title, 'url': file.url})
    config.extra['dsg_directory_extras'] = [
        {'title': title, 'links': sorted(links, key=lambda x: x['title'].casefold())}
        for title, links in sorted(groups.items())
    ]
    config.extra['dsg_directory_count'] = len(list(files.documentation_pages()))
    return env


# Material omits the skip link when there is no Markdown table of contents.
_EMPTY_SKIP = re.compile(r'(<div data-md-component="skip">)\s*(</div>)')


def _complete_skip(output, target):
    # WebKit may skip links unless their position in the tab order is explicit.
    if not _EMPTY_SKIP.search(output):
        return output.replace('class="md-skip">', 'class="md-skip" tabindex="0">', 1)
    if output.count(target) != 1 or 'id="dsg-main-content"' in output:
        raise ValueError('Missing or ambiguous skip destination')
    output = output.replace(target, target + ' id="dsg-main-content" tabindex="-1"', 1)
    link = '<a href="#dsg-main-content" class="md-skip" tabindex="0">Vai al contenuto principale</a>'
    return _EMPTY_SKIP.sub(r'\g<1>' + link + r'\g<2>', output, count=1)


# Keep the entire dependency group on pages with a scientific tool. Only the
# landing page and the explicitly listed sections qualify with full navigation.
_SCIENCE_SCRIPTS = (
    'bkl049-workflow-contract.js',
    'bkl049-gallery-workflows.js',
    'photo-file-hash.js',
    'scientific-photo-api.js',
    'scientific-photo-upload.js',
    'scientific-photo-gallery.js',
    'pixinsight-pilot-check.js',
    'pixinsight-pilot-p6-check.js',
    'pixinsight-pilot.js',
    'scientific-transients-portal.js',
    'scientific-test-plan.js',
    'scientific-test-plan-review.js',
    'scientific-input-lineage.js',
    'scientific-derived-preparation.js',
    'scientific-calibration-context.js',
    'scientific-dark-dispersion.js',
    'scientific-astrometry-context.js',
    'scientific-covariance.js',
    'scientific-multi-epoch.js',
    'scientific-motion-hypotheses.js',
    'scientific-case-dossier.js',
    'scientific-controlled-recovery.js',
    'scientific-case-workspace.js',
)
_SCIENCE_ROOT = re.compile(
    r'\bdata-(?:bkl049-|piai-|photo-|session-photo-|dsg-(?:transients|test-plan|plan-review|'
    r'input-lineage|derived-preparation|calibration-context|dark-dispersion|astrometry-context|'
    r'covariance|multi-epoch|motion|case-|controlled-recovery))', re.I
)
_SCIENCE_BLOCK = re.compile(r'\s+'.join(
    re.escape(f'<script src="javascripts/{name}"></script>') for name in _SCIENCE_SCRIPTS
))


_SECTION_SCRIPTS = (
    'observatory-status.js?v=status-summary-20261222', 'bkl-036-health-score.js?v=archive-20261222',
    'roadmap.js?v=projection-utf8-20261222', 'status-instruments.js',
    'status-dome-view.js', 'dome-camera-live.js', 'pegasus-indoor.js',
)
_SECTION_MARKERS = (
    'data-observatory-status', 'data-eagle-health', 'data-latest-scientific',
    'data-bkl036-score', 'data-status-pause', 'data-observatory-domains',
    'data-instruments-mode', 'data-dsg-dome-sync', 'data-dsg-dome-camera',
    'data-dsg-indoor', 'dsg-roadmap-app', 'data-roadmap-waves',
    'data-dsg-page="status/index.md"',
)


def _without_section_scripts(output):
    tags = [f'<script src="javascripts/{name}"></script>' for name in _SECTION_SCRIPTS]
    positions = [output.find(tag) for tag in tags]
    if (positions != sorted(positions) or any(output.count(tag) != 1 for tag in tags)
            or any(output.count('javascripts/' + name.split('?')[0]) != 1 for name in _SECTION_SCRIPTS)):
        return output
    for tag in tags:
        output = output.replace(tag, '', 1)
    return output


_SECTION_STYLES = {
    'analytics': ('dsg-analytics', 'dsg-chart', 'dsg-dashboard'),
    'roadmap': ('dsg-roadmap',),
    'bkl-034-image-gallery': ('dsg-image', 'dsg-workflow'),
    'status-instruments': ('dsg-instrument',),
}


def slim_home(output, source, features):
    if (source != 'index.md' or 'data-dsg-home-snapshot' not in output
            or 'navigation.instant' in features or _SCIENCE_ROOT.search(output)
            or any(marker in output for marker in _SECTION_MARKERS)):
        return output
    # Unknown or reordered script markup keeps all dependencies intact.
    if any(output.count('javascripts/' + name) != 1 for name in _SCIENCE_SCRIPTS):
        return output
    if not _SCIENCE_BLOCK.search(output):
        return output
    for name, markers in _SECTION_STYLES.items():
        link = f'<link rel="stylesheet" href="styles/{name}.css">'
        if output.count(link) == 1 and not any(marker in output for marker in markers):
            output = output.replace(link, '', 1)
    return _without_section_scripts(_SCIENCE_BLOCK.sub('', output, count=1))


_SCRIPT = re.compile(
    r'<script src="((?:\.\./)?(?:assets/)?javascripts/[A-Za-z0-9_.-]+\.js'
    r'(?:\?v=[A-Za-z0-9_.-]+)?)"></script>'
)


_SECTION_ROOTS = {
    'status/index.md': 'data-observatory-status',
    'analytics/index.md': 'id="digital-stargate-analytics"',
    'roadmap/index.md': 'data-roadmap-waves',
    'allsky/index.md': 'data-dsg-allsky-live',
    'observation-planner/index.md': 'data-observation-planner-f9',
    'portal-map/index.md': 'id="mappa-del-portale"',
}


def slim_section(output, source, features):
    if (source not in _SECTION_ROOTS or 'navigation.instant' in features
            or f'data-dsg-page="{source}"' not in output
            or _SECTION_ROOTS[source] not in output or _SCIENCE_ROOT.search(output)
            or 'as="script"' in output):
        return output
    tags = list(_SCRIPT.finditer(output))
    if (len(tags) != 39 or output.count('<script src=') != len(tags)
            or any(output.count('javascripts/' + name) != 1 for name in _SCIENCE_SCRIPTS)):
        return output
    block = re.compile(r'\s+'.join(
        re.escape(f'<script src="../javascripts/{name}"></script>') for name in _SCIENCE_SCRIPTS
    ))
    if not block.search(output):
        return output
    candidate = block.sub('', output, count=1)
    # Keep the original markup if the remaining scripts cannot be preloaded in order.
    return candidate if preload_section_scripts(candidate, source) != candidate else output


def preload_section_scripts(output, source):
    if source not in ('index.md', 'status/index.md', 'analytics/index.md', 'roadmap/index.md',
                      'allsky/index.md', 'observation-planner/index.md', 'portal-map/index.md'):
        return output
    tags = list(_SCRIPT.finditer(output))
    home = source == 'index.md'
    prefix = '' if home else '../'
    if (not tags or not tags[0][1].startswith(prefix + 'assets/javascripts/bundle.')
            or any(not tag[1].startswith(prefix + 'javascripts/') for tag in tags[1:])
            or (home and (len(tags) != 9 or tags[-1][1].split('?')[0] != 'javascripts/allsky-live-preview.js'))
            or (not home and tags[-1][1] != '../javascripts/pegasus-indoor.js')
            or len(tags) != output.count('<script src=')
            or len(set(tag[1] for tag in tags)) != len(tags)
            or any(output[a.end():b.start()].strip() for a, b in zip(tags, tags[1:]))
            or 'as="script"' in output):
        return output
    # Discover local dependencies together, preserving synchronous execution order.
    hints = ''.join(f'<link rel="preload" as="script" href="{tag[1]}">' for tag in tags)
    start = tags[0].start()
    return output[:start] + hints + output[start:]


def on_post_page(output, *, page, config, **kwargs):
    output = slim_home(output, page.file.src_uri, config.theme.get('features', []))
    output = slim_section(output, page.file.src_uri, config.theme.get('features', []))
    output = preload_section_scripts(output, page.file.src_uri)
    # The wrapper is fixed by the page template. Mark its presence once instead
    # of matching against the entire body on every style recalculation.
    wrapper = '<div class="dsg-immersive-page"'
    if wrapper in output:
        output = output.replace('<body ', '<body data-dsg-immersive-layout ', 1)
    return _complete_skip(output, wrapper)


def on_post_template(output, *, template_name, **kwargs):
    if template_name == '404.html':
        return _complete_skip(output, '<article class="md-content__inner md-typeset"')
    return output
