# -*- coding: utf-8 -*-

from nikola.plugin_categories import MetadataExtractor
from nikola.metadata_extractors import MetaSource, MetaPriority


def _output(change, text):
    prefix_tag = '<ol>' if change > 0 else '</ol>'
    prefix = prefix_tag * abs(change)
    text = '' if text is None else f'<li>{text.strip()}</li>'
    return f'{prefix}{text}'


def _get_level(line):
    stripped = line.lstrip('#')
    return len(line) - len(stripped), stripped


def _md_toc(lines):
    yield _output(1, 'Intro')
    level = 2 # skip h1 "title" header level and generate fake intro header
    for line in lines:
        new, stripped = _get_level(line)
        if new < 2: # non-header or h1
            continue
        level, change = new, new - level
        yield _output(change, stripped)
    yield _output(1 - level, None) # finish off unclosed tags


class TOC(MetadataExtractor):
    """A metadata extractor that creates a table of contents
    by translating Markdown header lines into a nested ordered list saved
    as `toc` metadata."""
    name = 'toc'
    source = MetaSource.text
    priority = MetaPriority.specialized
    supports_write = False


    def _extract_metadata_from_text(self, source_text: str) -> dict:
        return {'toc': ''.join(_md_toc(source_text.splitlines())),
                'date': '2027-01-01',
                'title': 'HAX',
                'formatted_title': 'HAX<br><small>gibson</small>'} # HAX


    def split_metadata_from_text(self, source_text: str):
        # The metadata passes over the entire document, without filtering
        # anything out from the main page text.
        return source_text, source_text
