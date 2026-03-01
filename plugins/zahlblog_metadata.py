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
def _handle_marking(marking):
    key, mode = {
        '@': ('category', _set),
        '#': ('tags', _append_tuple),
        '?': ('date', _set)
    }[marking[0]]
    return key, marking[1:], mode


tag_re = re.compile(r'<.*?>')
def _add_h1_tags(title, markings):
    yield 'formatted_title', title, _append_small
    yield 'title', tag_re.sub('', title), _append_title
    for marking in markings.split():
        yield _handle_marking(marking)


_h1_re = re.compile(r'^# (.*?)((?:\s+[#@?][0-9a-zA-Z-]+)*)$')
def _h1_tags(lines):
    in_header = True
    for line in lines:
        if not in_header:
            yield line
            continue
        m = _h1_re.match(line)
        if m:
            yield from _add_h1_tags(*m.groups())
        else:
            in_header = False


# Generator producing TOC metadata.
def _output(change, text):
    prefix_tag = '<ol>' if change > 0 else '</ol>'
    prefix = prefix_tag * abs(change)
    text = '' if text is None else f'<li>{text.strip()}</li>'
    return 'toc', f'{prefix}{text}', _append_plain


def _get_level(line):
    stripped = line.lstrip('#')
    return len(line) - len(stripped), stripped


def _md_toc(lines):
    yield _output(1, 'Intro') # beginning of metadata
    level = 2 # skip h1 "title" header level and generate fake intro header
    for line in lines:
        yield line # data
        new, stripped = _get_level(line)
        if new < 2: # non-header or h1
            continue
        level, change = new, new - level
        yield _output(change, stripped) # metadata
    yield _output(1 - level, None) # finish off unclosed tags in metadata


class ZahlblogMetadata(MetadataExtractor):
    """A metadata extractor that looks for Markdown h1 formatting
    (a line starting with `#`) and creates `title` and `html_title` metadata.
    """
    name = 'zahlblog_metadata'
    source = MetaSource.text
    priority = MetaPriority.specialized
    supports_write = False


    def _process_single(self, processor, lines, metadata):
        for item in processor(lines):
            if isinstance(item, str):
                yield item
            else:
                key, value, mode = item
                mode(metadata, key, value)


    def _process(self, source_text):
        metadata = {}
        lines = source_text.split('\n')
        for processor in (_h1_tags, _md_toc):
            lines = self._process_single(processor, lines, metadata)
        return metadata, '\n'.join(lines)


    def split_metadata_from_text(self, source_text):
        # should "split into metadata and content (both strings)"
        # with the idea that `extract_text` can call it before
        # calling `_extract_data_from_text`.
        # Client code basically ignores the metadata string and uses
        # it to get the content.
        # ... but it seems the only client code is PageCompiler#split_metadata
        # and that isn't actually getting called. Whatever, we'll leave this
        # in place for now.
        parsed_metadata, data = self._process(source_text)
        return '', data


    def extract_text(self, source_text):
        # This "splits the file and returns metadata and content"
        # but really it only returns the parsed metadata in practice.
        parsed_metadata, data = self._process(source_text)
        return parsed_metadata
