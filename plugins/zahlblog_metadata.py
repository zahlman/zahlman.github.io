# -*- coding: utf-8 -*-

from nikola.plugin_categories import MetadataExtractor
from nikola.metadata_extractors import MetaSource, MetaPriority
import re


# "Modes" for updateing metadata.
def _append(template):
    def _appender(metadata, key, value):
        if key in metadata:
            metadata[key] += template.format(value)
        else:
            metadata[key] = value
    return _appender
_append_plain = _append('{}')
_append_small = _append('<br><small>{}</small>')
_append_title = _append(' — {}')


def _append_tuple(metadata, key, value):
    metadata[key] = metadata.get(key, ()) + (value,)


def _replace(metadata, key, value):
    metadata[key] = value


def _set(metadata, key, value):
    if key in metadata:
        raise ValueError(f"May only set {key} metadata once.")
    metadata[key] = value


# Generator handling H1 tag/date metadata.
def _h1_tags_marking(metadata, marking):
    key, mode = {
        '@': ('category', _set),
        '#': ('tags', _append_tuple),
        '?': ('date', _set)
    }[marking[0]]
    mode(metadata, key, marking[1:])


tag_re = re.compile(r'<.*?>')
def _h1_tags_add(metadata, title, markings):
    _append_small(metadata, 'formatted_title', title)
    _append_title(metadata, 'title', tag_re.sub('', title))
    for marking in markings.split():
        _h1_tags_marking(metadata, marking)


_h1_re = re.compile(r'^# (.*?)((?:\s+[#@?][0-9a-zA-Z-]+)*)$')
def _h1_tags_main(metadata, lines):
    # Use an explicit iterator to avoid resetting iteration state.
    remaining_lines = iter(lines)
    for line in remaining_lines:
        m = _h1_re.match(line)
        if m is None:
            break
        _h1_tags_add(metadata, *m.groups())
    yield from remaining_lines


# Generator producing TOC metadata.
def _toc_add_metadata(metadata, change, text):
    prefix_tag = '<ol>' if change > 0 else '</ol>'
    prefix = prefix_tag * abs(change)
    # TODO: add <a href> tag
    text = '' if text is None else f'<li>{text.strip()}</li>'
    _append_plain(metadata, 'toc', f'{prefix}{text}')


def _toc_parse_line(metadata, line, old_level):
    stripped = line.lstrip('#')
    new_level = len(line) - len(stripped)
    if new_level < 2: # not a TOC line.
        return line, old_level
    _toc_add_metadata(metadata, new_level - old_level, stripped)
    # TODO: fix line to include <a name>
    return line, new_level


def _toc_main(metadata, lines):
    _toc_add_metadata(metadata, 1, 'Intro')
    level = 2 # skip h1 "title" header level and generate fake intro header
    for line in lines:
        line, level = _toc_parse_line(metadata, line, level)
        yield line
    _toc_add_metadata(metadata, 1 - level, None) # finish unclosed tags


class ZahlblogMetadata(MetadataExtractor):
    """A metadata extractor that looks for Markdown h1 formatting
    (a line starting with `#`) and creates `title` and `html_title` metadata.
    """
    name = 'zahlblog_metadata'
    source = MetaSource.text
    priority = MetaPriority.specialized
    supports_write = False


    def _process(self, source_text):
        metadata = {}
        lines = source_text.split('\n')
        lines = _toc_main(metadata, _h1_tags_main(metadata, lines))
        return metadata, '\n'.join(lines)


    def split_metadata_from_text(self, source_text):
        # should "split into metadata and content (both strings)"
        # with the idea that `extract_text` can call it before
        # calling `_extract_data_from_text`.
        # PageCompiler code uses this to get the page data,
        # which we can effectively preprocess instead of just stripping
        # a metadata section.
        parsed_metadata, data = self._process(source_text)
        return '', data


    def extract_text(self, source_text):
        # This "splits the file and returns metadata and content"
        # but really it only returns the parsed metadata in practice.
        parsed_metadata, data = self._process(source_text)
        return parsed_metadata
