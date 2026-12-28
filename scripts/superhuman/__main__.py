"""Command line: see the package's docstring."""
import argparse

from . import __doc__ as about, compose, install

parser = argparse.ArgumentParser(prog='scripts.superhuman', description=about, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument('folder', nargs='?')
parser.add_argument('--install', action='store_true')
args = parser.parse_args()
if args.install:
    install()
elif args.folder:
    compose(args.folder)
else:
    parser.error('give a folder, or --install')
