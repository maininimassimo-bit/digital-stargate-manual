"""Build-time discoverability index; no copies of scientific data or runtime fetches."""
import re

_navigation = None


def on_nav(nav, **kwargs):
    global _navigation
    _navigation = nav
    return nav


def on_env(env, *, config, files):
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


def on_post_page(output, **kwargs):
    return _complete_skip(output, '<div class="dsg-immersive-page"')


def on_post_template(output, *, template_name, **kwargs):
    if template_name == '404.html':
        return _complete_skip(output, '<article class="md-content__inner md-typeset"')
    return output
