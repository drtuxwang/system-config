#!/usr/bin/env python3
"""
Python configuration module (uses "config_mod.yaml")

Supports BSON, multi-JSON, XML, multi-YAML files.

Copyright GPL v2: 2017-2026 By Dr Colin Kong
"""

import json
import mimetypes
import os
import re
import sys
import xml
import xml.dom.minidom
import xml.parsers.expat
from pathlib import Path
from typing import Any, Generator, List, Tuple, Union

import bson  # type: ignore
import dicttoxml  # type: ignore
import xmltodict  # type: ignore
import yaml  # type: ignore

RELEASE = '3.1.2'
VERSION = 20261223


class Config:
    """
    This class deals with "config_mod.yaml" configuration file.
    """
    def __init__(self) -> None:
        path = Path(__file__).with_name('config_mod.yaml')
        mappings = next(Data(path).get())
        self._apps = mappings.get('apps', {})
        self._mimeapps = mappings.get('mimeapps', {})
        self._parameters = mappings.get('parameters', {})

    def get(self, parameter: str) -> str:
        """
        Return parameter or None
        """
        return self._parameters.get(parameter)

    def get_app(
        self,
        mimeapp: str,
    ) -> Tuple[List[str], bool]:
        """
        Return (cmdline, daemon_flag) or None
        """
        command = self._apps.get(mimeapp.lower())
        if not command:
            raise ConfigError(
                f'Undefined "{mimeapp.lower()}" app in configuration.'
            )

        cmdline = command.split()
        daemon = cmdline[-1] == '&'
        if daemon:
            cmdline = cmdline[:-1]
        return cmdline, daemon

    def get_mimeapp(
        self,
        name: str,
        view: bool = False,
    ) -> Tuple[List[str], bool]:
        """
        Return (cmdline, daemon_flag) or None
        """
        if name:
            for x in (
                name,
                '.'.join(name.split('.')[:3]),
                '.'.join(name.split('.')[:2]),
                f"{name.split('/', 1)[0]}/",
            ):
                mimeapp = self._mimeapps.get(x)
                if mimeapp:
                    if view:
                        return self.get_app(mimeapp.split()[-1])
                    return self.get_app(mimeapp.split()[0])
        return None


class Data:
    """
    This class contains de-serialized BSON/JSON/YAML data.
    """
    TYPES = {
        '.bson': 'BSON',
        '.htm': 'XML',
        '.html': 'XML',
        '.json': 'JSON',
        '.wsdl': 'XML',
        '.xhtml': 'XML',
        '.xml': 'XML',
        '.yaml': 'YAML',
        '.yml': 'YAML',
    }

    def __init__(self, file: Union[str, Path] = None) -> None:
        self._blocks: List[dict] = [{}]
        if file:
            self.read(file)

    def get(self) -> Generator[dict, None, None]:
        """
        Yield de-serialized data blocks.
        """
        yield from self._blocks

    def set(self, blocks: List[dict]) -> None:
        """
        Set de-serialized data blocks.
        """
        self._blocks = blocks

    def add(self, block: dict) -> None:
        """
        Add de-serialized data block.
        """
        self._blocks.append(block)

    @staticmethod
    def _unjinja(data: str) -> str:
        """
        Replace Jinja directives.
        """
        lines = []
        for line in data.split('\n'):
            if line.startswith('{{') and line.endswith('}}'):
                if ' toYaml ' in line and ' indent ' in line:
                    indent = int(line.split(' indent ')[1].split()[0])
                    lines.append(f"{' '*(indent-2)}- {line}")
                else:
                    lines.append('')
                continue
            lines.append(re.sub(':.*{{.*:.*}}.*', ': 0', line))
        data_new = '\n'.join(lines)
        data_new = re.sub(': ([Nn]one|null)', ': "protect_None"', data_new)
        data_new = re.sub('{{[^}]*}}: *{{[^}]*}}', '_: 0', data_new)
        data_new = re.sub(':  *{{[^}]*}}', ': 0', data_new)
        data_new = re.sub('\n{{[^}]*}}', ' jinja_string', data_new)
        data_new = re.sub('{{[^-}]*}}', 'jinja_string', data_new)
        data_new = re.sub('{{[^}]*}}', lambda m: ' '*len(m.group()), data_new)
        data_new = re.sub('{%[^}]*}', '', data_new)
        data_new = re.sub(r': .*\*/.*', ': slash_string', data_new)
        return data_new

    @staticmethod
    def _split_jsons(text: str) -> List[str]:
        """
        Split multiple JSONs in string and return list of JSONs.
        """
        return re.sub('}[ \\n]*{', '}}{{', text).split('}{')

    @classmethod
    def _decode_json(cls, data: str, check: bool = False) -> List[dict]:
        if check:
            data = cls._unjinja(data)
        try:
            blocks = [json.loads(block) for block in cls._split_jsons(data)]
        except json.decoder.JSONDecodeError as exception:
            raise ReadConfigError(exception) from exception
        return blocks

    @staticmethod
    def _split_yamls(text: str) -> List[str]:
        """
        Split multiple YAMLs in string and return list of YAMLs.
        """
        return re.split('\n--', text)

    @classmethod
    def _decode_yaml(cls, data: str, check: bool = False) -> List[dict]:
        if check:
            data = cls._unjinja(data)
        try:
            blocks = [
                yaml.safe_load(block) for block in cls._split_yamls(data)
            ]
        except (
                yaml.parser.ParserError,
                yaml.scanner.ScannerError,
        ) as exception:
            raise ReadConfigError(exception) from exception
        return blocks

    @classmethod
    def _parse_xml(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        mytype = data.get('@type')
        if data.get('#text'):
            match mytype:
                case 'float':
                    item = float(data.get('#text'))
                case 'int':
                    item = int(data.get('#text'))
                case 'bool':
                    item = bool(data.get('#text'))
                case _:
                    item = data.get('#text')
            return item
        if mytype == 'list':
            items = [y for x, y in data.items() if x != '@type'][0]
            if isinstance(items, list):
                return [cls._parse_xml(x) for x in items]
            return [cls._parse_xml(items)]
        if mytype == 'dict':
            data.update({
                x.pop('@name', 'key'): cls._parse_xml(x)
                for x in data.pop('key', [])
            })
        return {k: cls._parse_xml(v) for k, v in data.items() if k != '@type'}

    @classmethod
    def _decode_xml(cls, data: str) -> List[dict]:
        try:
            block = xmltodict.parse(data, dict_constructor=dict)
        except xml.parsers.expat.ExpatError as exception:
            raise ReadConfigError(exception) from exception
        block = (
            cls._parse_xml(block['root'])
            if block.get('root')
            else cls._parse_xml(block)
        )
        return [block]

    @staticmethod
    def _decode_bson(bdata: bytes) -> List[dict]:
        try:
            # pylint: disable=no-member, c-extension-no-member
            blocks = [bson.decode(bdata)]
            # pylint: enable=no-member, c-extension-no-member
        except IndexError as exception:
            raise ReadConfigError(exception) from exception
        return blocks

    def decode(
        self,
        config: str,
        data: bytes,
        check: bool = False,
    ) -> List[dict]:
        """
        Decode data and return dict.
        """
        match config:
            case 'BSON':
                blocks = self._decode_bson(data)
            case 'JSON':
                blocks = self._decode_json(
                    data.decode(errors='replace'),
                    check,
                )
            case 'XML':
                blocks = self._decode_xml(data.decode(errors='replace'))
            case 'YAML':
                blocks = self._decode_yaml(
                    data.decode(errors='replace'),
                    check,
                )
            case _:
                raise ConfigError(
                     f'Cannot handle decoding "{config}" format.',
                )
        return blocks

    @classmethod
    def _check(cls, prefix: str, data: Any) -> List[str]:
        warnings = []
        if isinstance(data, dict):
            for key, value in sorted(data.items()):
                warnings.extend(cls._check(f"{prefix}['{key}']", value))
        elif isinstance(data, list):
            for key, value in enumerate(data):
                warnings.extend(cls._check(f"{prefix}['{key}']", value))
        elif data is None:
            warnings.append(f"{prefix} = None")

        return warnings

    def read(
        self,
        file: Union[str, Path],
        config: str = None,
        check: bool = False,
    ) -> List[str]:
        """
        Read or check configuration file.
        """
        path = Path(file)
        if not config:
            config = self.TYPES.get(path.suffix)
        if not config:
            raise ReadConfigError(f'Cannot handle reading "{path}" file.')

        try:
            data = Path(file).read_bytes()
        except OSError as exception:
            raise ReadConfigError(
                f'Cannot read "{path}" {config} file.',
            ) from exception
        blocks = self.decode(config, data, check=check)

        warnings = []
        if check:
            if config in ('BSON', 'JSON', 'YAML'):
                for n, block in enumerate(blocks):
                    warnings.extend(self._check(f'[{n}]', block))
        else:
            self._blocks = blocks
        return warnings

    @staticmethod
    def _encode_json(blocks: List[dict], compact: bool) -> bytes:
        indent = None if compact else 4
        data = '\n'.join([
            json.dumps(x, ensure_ascii=False, indent=indent, sort_keys=True)
            for x in blocks
        ])
        return data.encode()

    @staticmethod
    def _reformat_yaml(text: str) -> str:
        lines = []
        block = ''
        indent = 0
        for line in text.split('\n'):
            if not block:
                if line.endswith('\\') and ': "' in line:
                    block = line.strip('\\')
                    indent = len(block) - len(block.lstrip()) + 2
                    continue
            elif line.startswith(indent*' '):
                block += line[indent:].strip('\\')
                continue
            else:
                lines.append(block.split(': "', 1)[0] + ': |')
                block = block.split(': "')[1].rstrip('"').replace('\\"', '"')
                if block.endswith('\\n'):
                    block = block[:-2]
                lines.extend([f"{indent*' '}{i}" for i in block.split('\\n')])
                block = ''

            lines.append(line)
        return '\n'.join(lines)

    @classmethod
    def _encode_yaml(cls, blocks: List[dict]) -> bytes:
        data = '--\n'.join([
            cls._reformat_yaml(yaml.dump(x, allow_unicode=True, indent=2))
            for x in blocks
        ])
        return data.encode()

    @staticmethod
    def _encode_xml(block: dict, compact: bool) -> bytes:
        root = len(block) > 1
        data = dicttoxml.dicttoxml(block, root=root)
        if not compact:
            xml_doc = xml.dom.minidom.parseString(data)
            data = xml_doc.toprettyxml(
                indent='  ',
                newl='\n',
                encoding='utf-8',
            )
        return data

    @staticmethod
    def _encode_bson(block: dict) -> bytes:
        # pylint: disable=no-member, c-extension-no-member
        data = bson.encode(block)
        # pylint: enable=no-member, c-extension-no-member
        return data

    def encode(
        self,
        config: str,
        blocks: List[dict] = None,
        compact: bool = False,
    ) -> bytes:
        """
        Encode data blocks and return str.
        """
        if not blocks:
            blocks = self._blocks
        if config == 'JSON':
            data = self._encode_json(blocks, compact)
        elif config in 'YAML':
            data = self._encode_yaml(blocks)
        elif len(blocks) > 1:
            raise WriteConfigError(
                f'Cannot handle multi-encoded {config} data.',
            )
        elif config == 'XML':
            data = self._encode_xml(blocks[0], compact)
        elif config == 'BSON':
            data = self._encode_bson(blocks[0])
        else:
            raise ConfigError(f'Cannot handle encoding "{config}" data.')
        return data

    def write(
        self,
        file: Union[str, Path],
        compact: bool = False,
        config: str = None,
    ) -> None:
        """
        Write configuration file
        """
        path = Path(file)
        tmp_path = Path(f'{path}.part{os.getpid()}')

        if not config:
            config = self.TYPES.get(path.suffix)
        if not config:
            raise WriteConfigError(f'Cannot handle writing "{path}" file.')

        data = self.encode(config, self._blocks, compact)
        try:
            tmp_path.write_bytes(data)
        except OSError as exception:
            raise WriteConfigError(
                f'Cannot create "{tmp_path}" {config} file.',
            ) from exception

        tmp_path.replace(path)


class Mime:
    """
    This class deals with file MIME types.
    """

    @staticmethod
    def get(path: Path) -> str:
        """
        Return mimetype of URI/file.
        """
        info = mimetypes.guess_type(path)[0]
        if info:
            return info
        return ''

    @classmethod
    def list(cls, path: Path, mimetype: Union[str, tuple] = '',) -> List[Path]:
        """
        Return list of files in directory matching mimetype.
        """
        paths = [
            x
            for x in path.iterdir()
            if x.is_file() and cls.get(x).startswith(mimetype)
        ]
        return paths

    @classmethod
    def match(
        cls,
        paths: List[Path],
        mimetype: Union[str, tuple] = '',
    ) -> List[Path]:
        """
        Return files matching mimetype.
        """
        return [
            x
            for x in paths
            if x.is_file() and cls.get(x).startswith(mimetype)
        ]

    @classmethod
    def match_all(
        cls,
        paths: List[Path],
        mimetype: Union[str, tuple] = '',
    ) -> bool:
        """
        Return True if all matching mimetype.
        """
        return not [
            x
            for x in paths
            if x.is_file() and not cls.get(x).startswith(mimetype)
        ]


class ConfigError(Exception):
    """
    Config module error.
    """


class ReadConfigError(ConfigError):
    """
    Read config file error.
    """


class WriteConfigError(ConfigError):
    """
    Write config file error.
    """


if __name__ == '__main__':
    if sys.argv[-1] in ('-v', '-V', '-version', '--version'):
        print(f"Python configuration module {RELEASE} ({VERSION})")
    else:
        help(__name__)
