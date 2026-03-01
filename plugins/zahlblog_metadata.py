# -*- coding: utf-8 -*-

from nikola.plugin_categories import MetadataExtractor
from nikola.metadata_extractors import MetaSource, MetaPriority
import re


class _tag_accumulator:
    tag_re = re.compile(r'<.*?>')


    def __init__(self):
        self._title, self._formatted_title, self._date = '', '', None
        self._category, self._tags = None, []


    def _add_tag(self, tag):
        self._tags.append(tag)


    def _set_category(self, category):
        if self._category is not None:
            raise ValueError("May only mark one category.")
        self._category = category


    def _set_date(self, date):
        if self._date is not None:
            raise ValueError("May only mark one post date.")
        self._date = date


    def _handle_tag(self, marking):
        k, v = marking[0], marking[1:]
        {'@': self._set_category, '#': self._add_tag, '?': self._set_date}[k](v)


    def _formatted_line(self, line):
        return f'<br><small>{line}</small>' if self._formatted_title else line


    def _plain_line(self, line):
        line = self.tag_re.sub('', line)
        return f' - {line}' if self._title else line


    def add(self, title, markings):
        self._formatted_title += self._formatted_line(title)
        self._title += self._plain_line(title)
        for marking in markings.split():
            self._handle_tag(marking)


    def result(self):
        result = {
            'title': self._title, 'formatted_title': self._formatted_title,
            'tags': self._tags
        }
        if self._category is not None:
            result['category'] = self._category
        if self._date is not None:
            result['date'] = self._date
        return result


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


class ZahlblogMetadata(MetadataExtractor):
    """A metadata extractor that looks for Markdown h1 formatting
    (a line starting with `#`) and creates `title` and `html_title` metadata.
    """
    name = 'zahlblog_metadata'
    source = MetaSource.text
    priority = MetaPriority.specialized
    supports_write = False
    split_metadata_re = re.compile('\n\n')
    h1_re = re.compile(r'^# (.*?)((?:\s+[#@?][0-9a-zA-Z-]+)*)$')


    # We want the plugin system to `split_metadata_from_text` for the purpose
    # of stripping the initial H1 section from the page compilation data,
    # but still process the entire file to look for metadata (for the TOC).
    # To do this, we put the logic that would normally be in
    # `_extract_metadata_from_text` directly into `extract_text`, skipping
    # the usual `split_metadata_from_text` step.
    def extract_text(self, source_text):
        """Extract metadata from text."""
        a = _tag_accumulator()
        for line in source_text.split('\n'):
            match = self.h1_re.match(line)
            if match:
                a.add(*match.groups())
        result = a.result()
        result['toc'] = ''.join(_md_toc(source_text.splitlines()))
        return result
