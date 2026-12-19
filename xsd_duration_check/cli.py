import os
import re
import stat
import sys


EXPRESSION = re.compile(
    rb'-?P((([0-9]+Y([0-9]+M)?([0-9]+D)?|([0-9]+M)([0-9]+D)?|([0-9]+D))'
    rb'(T(([0-9]+H)([0-9]+M)?([0-9]+([.][0-9]+)?S)?|([0-9]+M)'
    rb'([0-9]+([.][0-9]+)?S)?|([0-9]+([.][0-9]+)?S)))?)|'
    rb'(T(([0-9]+H)([0-9]+M)?([0-9]+([.][0-9]+)?S)?|([0-9]+M)'
    rb'([0-9]+([.][0-9]+)?S)?|([0-9]+([.][0-9]+)?S))))'
)


def main(args=None):
    if args is None:
        args = sys.argv[1:]
    if len(args) == 1 and args[0] in ('-h', '--help'):
        print('xsd-duration-check <path>')
        print('Check one saved XML Schema duration against the XSD 1.1 lexical expression.')
        return 0
    if (len(args) != 1 or any(c in args[0] for c in (chr(10), chr(13), chr(0)))
            or (args[0].startswith('-') and args[0] != '-')):
        print('usage: xsd-duration-check <path>', file=sys.stderr)
        return 2
    path = args[0]
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            print('symlink: ' + path)
            return 1
        if not stat.S_ISREG(mode):
            print('error unreadable')
            return 1
        descriptor = os.open(path, os.O_RDONLY)
        try:
            data = os.read(descriptor, 257)
        finally:
            os.close(descriptor)
    except OSError:
        print('error unreadable')
        return 1
    if len(data) == 257:
        print('error too-large')
        return 1
    if data.endswith(bytes([10])):
        data = data[:-1]
    if EXPRESSION.fullmatch(data) is None:
        print('error bad-shape')
        return 1
    print('duration ' + data.decode('ascii'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
