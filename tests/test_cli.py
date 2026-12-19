import os
import stat
import subprocess
import unittest
from unittest import mock

from xsd_duration_check import cli


LF = chr(10)
CR = chr(13)
NUL = chr(0)
USAGE = 'usage: xsd-duration-check <path>' + LF
HELP = ('xsd-duration-check <path>' + LF
        + 'Check one saved XML Schema duration against the XSD 1.1 lexical expression.' + LF)
CLEAN = 'P1Y2M3DT4H5M6.7S'


class Stream:
    def __init__(self):
        self.value = ''

    def write(self, text):
        self.value += text

    def flush(self):
        pass


class FileMode:
    def __init__(self, mode):
        self.st_mode = mode


class Tests(unittest.TestCase):
    def invoke(self, args):
        out, err = Stream(), Stream()
        with mock.patch.object(cli.sys, 'stdout', out), mock.patch.object(cli.sys, 'stderr', err):
            code = cli.main(args)
        return code, out.value, err.value

    def usage(self, args):
        with mock.patch.object(cli.os, 'lstat') as lstat, mock.patch.object(cli.os, 'open') as opened:
            self.assertEqual(self.invoke(args), (2, '', USAGE))
            lstat.assert_not_called()
            opened.assert_not_called()

    def file_result(self, data, expected):
        with mock.patch.object(cli.os, 'lstat', return_value=FileMode(stat.S_IFREG)), \
                mock.patch.object(cli.os, 'open', return_value=42) as opened, \
                mock.patch.object(cli.os, 'read', return_value=data) as read, \
                mock.patch.object(cli.os, 'close') as close:
            self.assertEqual(self.invoke(['file']), expected)
            opened.assert_called_once_with('file', os.O_RDONLY)
            read.assert_called_once_with(42, 257)
            close.assert_called_once_with(42)

    def test_no_args_usage(self): self.usage([])
    def test_two_paths_usage(self): self.usage(['a', 'b'])
    def test_unknown_flag_usage(self): self.usage(['--nope'])
    def test_newline_in_flag_usage(self): self.usage(['a', '--bad' + LF + 'marker'])
    def test_help_with_path_usage(self): self.usage(['-h', 'a'])
    def test_path_newline_usage(self): self.usage(['a' + LF])
    def test_path_cr_usage(self): self.usage(['a' + CR])
    def test_path_nul_usage(self): self.usage(['a' + NUL])

    def test_help_short(self):
        with mock.patch.object(cli.os, 'lstat') as lstat:
            self.assertEqual(self.invoke(['-h']), (0, HELP, ''))
            lstat.assert_not_called()

    def test_help_long(self): self.assertEqual(self.invoke(['--help']), (0, HELP, ''))

    def test_help_columns(self):
        for columns in ('20', '80'):
            result = subprocess.run(['python3', '-B', '-m', 'xsd_duration_check', '--help'],
                                    env={'COLUMNS': columns}, capture_output=True, text=True)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, HELP, ''))

    def test_dash_is_filename(self):
        with mock.patch.object(cli.os, 'lstat', side_effect=OSError) as lstat:
            self.assertEqual(self.invoke(['-']), (1, 'error unreadable' + LF, ''))
            lstat.assert_called_once_with('-')

    def test_missing_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', side_effect=OSError):
            self.assertEqual(self.invoke(['missing']), (1, 'error unreadable' + LF, ''))

    def test_symlink_not_opened(self):
        with mock.patch.object(cli.os, 'lstat', return_value=FileMode(stat.S_IFLNK)), \
                mock.patch.object(cli.os, 'open') as opened:
            self.assertEqual(self.invoke(['link']), (1, 'symlink: link' + LF, ''))
            opened.assert_not_called()

    def test_directory_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', return_value=FileMode(stat.S_IFDIR)), \
                mock.patch.object(cli.os, 'open') as opened:
            self.assertEqual(self.invoke(['dir']), (1, 'error unreadable' + LF, ''))
            opened.assert_not_called()

    def test_nonregular_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', return_value=FileMode(stat.S_IFIFO)), \
                mock.patch.object(cli.os, 'open') as opened:
            self.assertEqual(self.invoke(['fifo']), (1, 'error unreadable' + LF, ''))
            opened.assert_not_called()

    def test_open_oserror_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', return_value=FileMode(stat.S_IFREG)), \
                mock.patch.object(cli.os, 'open', side_effect=OSError):
            self.assertEqual(self.invoke(['file']), (1, 'error unreadable' + LF, ''))

    def test_read_oserror_unreadable(self):
        with mock.patch.object(cli.os, 'lstat', return_value=FileMode(stat.S_IFREG)), \
                mock.patch.object(cli.os, 'open', return_value=42), \
                mock.patch.object(cli.os, 'read', side_effect=IsADirectoryError), \
                mock.patch.object(cli.os, 'close') as close:
            self.assertEqual(self.invoke(['file']), (1, 'error unreadable' + LF, ''))
            close.assert_called_once_with(42)

    def test_too_large(self):
        with mock.patch.object(cli, 'EXPRESSION') as expression:
            self.file_result(b'P' * 257, (1, 'error too-large' + LF, ''))
            expression.fullmatch.assert_not_called()

    def test_256_valid(self):
        text = 'P' + '9' * 254 + 'Y'
        self.file_result(text.encode('ascii'), (0, 'duration ' + text + LF, ''))

    def test_256_bad_shape(self): self.file_result(b'P' * 256, (1, 'error bad-shape' + LF, ''))
    def test_clean_sample_bytes(self): self.assertEqual(self.invoke(['samples/clean.txt']), (0, 'duration ' + CLEAN + LF, ''))
    def test_fail_sample_bytes(self): self.assertEqual(self.invoke(['samples/failing.txt']), (1, 'error bad-shape' + LF, ''))

    def subprocess_case(self, module, path, expected):
        result = subprocess.run(['python3', '-B', '-m', module, path], capture_output=True, text=True)
        self.assertEqual((result.returncode, result.stdout, result.stderr), expected)

    def test_module_main_subprocess(self): self.subprocess_case('xsd_duration_check', 'samples/clean.txt', (0, 'duration ' + CLEAN + LF, ''))
    def test_module_cli_subprocess(self): self.subprocess_case('xsd_duration_check.cli', 'samples/clean.txt', (0, 'duration ' + CLEAN + LF, ''))
    def test_module_main_fail_subprocess(self): self.subprocess_case('xsd_duration_check', 'samples/failing.txt', (1, 'error bad-shape' + LF, ''))
    def test_module_cli_fail_subprocess(self): self.subprocess_case('xsd_duration_check.cli', 'samples/failing.txt', (1, 'error bad-shape' + LF, ''))


PASS = {
    'clean_no_lf': (CLEAN, False), 'one_lf_passes': (CLEAN, True),
    'page_p1m': ('P1M', True), 'page_p31d': ('P31D', True), 'page_p30d': ('P30D', True),
    'page_p2y': ('P2Y', True), 'page_p24m': ('P24M', True), 'minus_p1d': ('-P1D', True),
    'minus_pt05s': ('-PT0.5S', True), 'pt1h': ('PT1H', True), 'pt1h2m': ('PT1H2M', True),
    'pt1m': ('PT1M', True), 'pt0s': ('PT0S', True), 'pt15s': ('PT1.5S', True),
    'pt150s': ('PT1.50S', True), 'full_fields': (CLEAN, True), 'p0y': ('P0Y', True),
    'p01y': ('P01Y', True), 'minus_p0y': ('-P0Y', True), 'p1y2m': ('P1Y2M', True),
    'skip_month': ('P1Y2D', True), 'month_then_day': ('P1M2D', True),
    'year_then_hour': ('P1YT2H', True), 'day_then_hour': ('P1DT4H', True),
    'hms': ('PT1H2M3S', True), 'hour_then_second': ('PT1H2S', True),
    'zero_all_fields': ('P0DT0H0M0.0S', True),
}
FAIL = {
    'bare_p': 'P' + LF, 'bare_pt': 'PT' + LF, 'numeral_without_designator': 'P1' + LF,
    'missing_p': 'T1H' + LF, 'bare_1y': '1Y' + LF, 'plus_sign': '+P1D' + LF,
    'double_plus': '++P1D' + LF, 'double_minus': '--P1D' + LF,
    't_last_month': 'P1MT' + LF, 't_last_day': 'P1DT' + LF, 't_last_full': 'P1Y2M3DT' + LF,
    'month_before_year': 'P1M2Y' + LF, 'day_before_month': 'P1D2M' + LF,
    'second_before_hour': 'PT1S2H' + LF, 'minute_before_hour': 'PT1M2H' + LF,
    'second_without_t': 'P1S' + LF, 'hour_without_t': 'P1H' + LF,
    'decimal_hour': 'P1.5H' + LF, 'decimal_year': 'P1.2Y' + LF,
    'decimal_minute': 'PT1H1.5M' + LF, 'dot_without_leading_digit': 'PT.5S' + LF,
    'dot_without_trailing_digit': 'PT1.S' + LF, 'dot_without_fraction': 'PT1H2M3.S' + LF,
    'duplicate_year': 'P1Y1Y' + LF, 'duplicate_hour': 'PT1H1H' + LF,
    'lowercase': 'p1Y' + LF, 'leading_space': ' P1Y' + LF, 'trailing_space': 'P1Y ' + LF,
    'tab': 'P1Y' + chr(9), 'empty': '', 'only_lf': LF, 'two_lf': 'P1Y' + LF + LF,
    'trailing_cr': 'P1Y' + CR, 'crlf': 'P1Y' + CR + LF,
    'unicode_digit': 'P' + chr(0x0661) + 'Y', 'marker_not_echoed': 'ZZZMARKERZZZ' + LF,
}


def pass_test(text, newline):
    def test(self):
        self.file_result((text + (LF if newline else '')).encode('ascii'),
                         (0, 'duration ' + text + LF, ''))
    return test


def fail_test(text):
    def test(self):
        self.file_result(text.encode('utf-8'), (1, 'error bad-shape' + LF, ''))
    return test


for name, (text, newline) in PASS.items():
    setattr(Tests, 'test_' + name, pass_test(text, newline))
for name, text in FAIL.items():
    setattr(Tests, 'test_' + name, fail_test(text))
