#!/usr/bin/env python3
"""
Dump the first and last few bytes of a binary file.
"""

import argparse
import os
import signal
import sys
from pathlib import Path
from typing import List

from file_mod import FileStat


class Options:
    """
    Options class
    """

    def __init__(self) -> None:
        self._args: argparse.Namespace = None
        self.parse(sys.argv)

    def get_all_flag(self) -> bool:
        """
        Return all flag.
        """
        return self._args.all_flag

    def get_ascii_flag(self) -> bool:
        """
        Return ascii flag.
        """
        return self._args.ascii_flag

    def get_files(self) -> List[str]:
        """
        Return list of files.
        """
        return [os.path.expandvars(x) for x in self._args.files]

    def _parse_args(self, args: List[str]) -> None:
        parser = argparse.ArgumentParser(
            description="Dump the first and last few bytes of a binary file.",
        )

        parser.add_argument(
            '-a',
            dest='all_flag',
            action='store_true',
            help="Show contents of the whole file.",
        )
        parser.add_argument(
            '-c',
            dest='ascii_flag',
            action='store_true',
            help="Show contents as ASCII characters.",
        )
        parser.add_argument(
            'files',
            nargs='+',
            metavar='file',
            help="File to view.",
        )

        self._args = parser.parse_args(args)

    def parse(self, args: List[str]) -> None:
        """
        Parse arguments
        """
        self._parse_args(args[1:])


class Main:
    """
    Main class
    """

    def __init__(self) -> None:
        try:
            self.config()
            sys.exit(self.run())
        except (EOFError, KeyboardInterrupt):
            sys.exit(114)
        except SystemExit as exception:
            sys.exit(exception)  # type: ignore

    @staticmethod
    def config() -> None:
        """
        Configure program
        """
        if hasattr(signal, 'SIGPIPE'):
            signal.signal(signal.SIGPIPE, signal.SIG_DFL)
        if os.linesep != '\n':
            def _open(file, *args, **kwargs):  # type: ignore
                if 'newline' not in kwargs and args and 'b' not in args[0]:
                    kwargs['newline'] = '\n'
                return open(str(file), *args, **kwargs)
            Path.open = _open  # type: ignore

    @staticmethod
    def _format(options: Options, data: bytes) -> str:
        buf = bytearray(b' ')
        if options.get_ascii_flag():
            for byte in data:
                if 31 < byte < 127:
                    buf.extend(b'   ')
                    buf.append(byte)
                elif byte == 10:
                    buf.extend(b'  \\n')
                elif byte == 13:
                    buf.extend(b'  \\r')
                else:
                    buf.extend(f' {byte:03d}'.encode('ascii'))
        else:
            for byte in data:
                buf.extend(f' {byte:3d}'.encode('ascii'))
        return buf.decode(errors='replace')

    def run(self) -> int:
        """
        Start program
        """
        options = Options()

        for path in [Path(x) for x in options.get_files()]:
            try:
                with path.open('rb') as ifile:
                    print(f"\nFile: {path}")
                    file_stat = FileStat(path)
                    if options.get_all_flag() or file_stat.get_size() < 128:
                        for position in range(1, file_stat.get_size() + 1, 16):
                            print(
                                f"{position:07d}"
                                f"{self._format(options, ifile.read(16))}",
                            )
                    else:
                        for position in range(1, 65, 16):
                            print(
                                f"{position:07d}"
                                f"{self._format(options, ifile.read(16))}",
                            )
                        print("...")
                        ifile.seek(file_stat.get_size() - 64)
                        for position in range(
                                file_stat.get_size() - 63,
                                file_stat.get_size() + 1,
                                16
                        ):
                            print(
                                f"{position:07d}"
                                f"{self._format(options, ifile.read(16))}",
                            )
            except OSError as exception:
                raise SystemExit(
                    f'{sys.argv[0]}: Cannot read "{path}" file.',
                ) from exception

        return 0


if __name__ == '__main__':
    if '--pydoc' in sys.argv:
        help(__name__)
    else:
        Main()
