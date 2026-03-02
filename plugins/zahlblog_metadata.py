# -*- coding: utf-8 -*-

from nikola.plugin_categories import MetadataExtractor
from nikola.metadata_extractors import MetaSource, MetaPriority
import re


# "Modes" for updateing metadata.
def _append_text(metadata, key, value, template='{}'):
    if key in metadata:
        metadata[key] += template.format(value)
    else:
        metadata[key] = value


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
    _append_text(metadata, 'formatted_title', title, '<br><small>{}</small>')
    _append_text(metadata, 'title', tag_re.sub('', title), ' — {}')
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
def _toc_next_section(metadata, section, level):
    change = level - len(section)
    # Should probably give some kind of warning if change > 1...
    if change > 0:
        _append_text(metadata, 'toc', '<ol>' * change)
        section.extend([1] * change)
    else:
        _append_text(metadata, 'toc', '</ol>' * -change)
        del section[level:]
        section[-1] += 1


def _toc_add_metadata(metadata, section, level, text):
    _toc_next_section(metadata, section, level)
    anchor = '.'.join(map(str, section))
    text = f'<li><a href="#{anchor}">{text.strip()}</a></li>'
    _append_text(metadata, 'toc', text)


def _toc_parse_line(metadata, section, line):
    stripped = line.lstrip('#')
    # We need at least two #s to detect a heading, which would be level 1.
    level = len(line) - len(stripped) - 1
    if level >= 1:
        _toc_add_metadata(metadata, section, level, stripped)
        anchor = '.'.join(map(str, section))
        hashes, text = line.split(maxsplit=1)
        line = f'{hashes} <a name="{anchor}">{text}</a>'
    return line


def _toc_main(metadata, lines):
    section = []
    _toc_add_metadata(metadata, section, 1, 'Intro')
    for line in lines:
        line = _toc_parse_line(metadata, section, line)
        yield line
    # Close any open list tags.
    _append_text(metadata, 'toc', '</ol>' * len(section))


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
