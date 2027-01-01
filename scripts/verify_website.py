#!/usr/bin/env python3
"""Check static-site local links, assets, fragments and basic document structure."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import sys

ROOT = Path(__file__).resolve().parents[1]

class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.refs, self.ids, self.headings = [], set(), []
        self.title = False
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag == 'title':
            self.title = True
        if tag in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            self.headings.append(int(tag[1]))
        for attr in ['href', 'src']:
            if attr in attrs:
                self.refs.append(attrs[attr])

def main():
    docs = {p: Document(p.read_text()) for p in ROOT.rglob('*.html') if '.git' not in p.parts}
    errors, external, checked = [], set(), 0
    for path, doc in docs.items():
        if not doc.title or 1 not in doc.headings:
            errors.append(f'{path.relative_to(ROOT)}: missing title or H1')
        for prev, curr in zip(doc.headings, doc.headings[1:]):
            if curr > prev + 1:
                errors.append(f'{path.relative_to(ROOT)}: skipped heading level {prev} to {curr}')
        for ref in doc.refs:
            url = urlsplit(ref)
            if url.scheme or url.netloc:
                if url.scheme in ['http', 'https']:
                    external.add(ref)
                continue
            dest = (ROOT / unquote(url.path).lstrip('/') if url.path.startswith('/')
                    else path.parent / unquote(url.path)) if url.path else path
            if dest.is_dir():
                dest /= 'index.html'
            dest = dest.resolve()
            checked += 1
            if not dest.is_file():
                errors.append(f'{path.relative_to(ROOT)}: missing {ref}')
            elif url.fragment and dest.suffix == '.html':
                target = docs.get(dest)
                if target is not None and unquote(url.fragment) not in target.ids:
                    errors.append(f'{path.relative_to(ROOT)}: missing fragment {ref}')
    print(f'{len(docs)} HTML documents; {checked} internal references; {len(external)} unique external URLs')
    for err in errors:
        print('FAIL:', err)
    print('PASS' if not errors else f'{len(errors)} failures')
    return bool(errors)

if __name__ == '__main__':
    sys.exit(main())
