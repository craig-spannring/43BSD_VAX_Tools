#!/usr/bin/env python3
"""
Write files to a virtual mag tape in format used by the 43BSD distribution.

Based on mkdisttap.pl
ftp://ftp.mrynet.com/pub/os/PUPS/PDP-11/Boot_Images/2.11_on_Simh/211bsd/mkdisttap.pl

Based on the maketape.c program and maketape.data.
"""

import argparse
import os
import struct
import sys
from pathlib import Path


def _parse_args(cmdline):
    p = argparse.ArgumentParser(
        description=("Create a tape image from the 43BSD distribution "
                     "files or a list of files."),
        epilog=("If no files are specified, the standard 43BSD "
                "distribution.  BLOCKSIZE will default to 10240 "
                "if ommitted."))

    bsd43_files = [("stand",        512),  # tape file 0 - stand alone utilities and boot
                   ("miniroot",   10240),  # tape file 1 - minimal root filesystem
                   ("rootdump",   10240),  # tape file 2 - A backup dump of / (root) 
                   ("usr.tar",    10240),  # tape file 3 - /usr filesystem 
                   ("srcsys.tar", 10240),  # tape file 4 - kernel source code, mounts on /usr/src/sys
                   ("src.tar",    10240)]  # tape file 5 - user space soruce, mounts on /usr/src

    def _writable_file(fname):
        path = Path(fname).expanduser().absolute()
        if path.is_file():
            if not os.access(path, os.W_OK):
                p.error(f"File is not writable: {fname}")
        else:
            if path.parent.is_dir() and (not os.access(path.parent, os.W_OK)):
                p.error(f"Directory is not writable: {path.parent}")
        result = '-' if fname == '-' else path
        return result

    def _item(s):
        if len(s.split("//")) > 2:
            p.error(f"Only one block size is permitted : {s}")
        fname, blocksize = s.split("//", 1) if "//" in s else (s, "10240")
        if not blocksize.isnumeric():
            p.error(f"Block size must be an integer: {blocksize}")
        if not Path(fname).is_file():
            p.error(f"File does not exist: {fname}")
        return (Path(fname).absolute(), int(blocksize))

    p.add_argument('-o', '--output', dest='output_fname', 
                   type=_writable_file, default='-',
                   help="output file (default: stdout)")
    p.add_argument(
        "--43bsd",
        dest="bsd43",
        action="store_true",
        help="use the standard 4.3 BSD distribution file set",
    )
    p.add_argument(
        "items",
        nargs="*",
        type=_item,
        metavar="FILE[//BLOCKSIZE]",
        help="filename, optionally followed by // and a block size")

    args = p.parse_args(cmdline[1:])

    if args.bsd43 and args.items:
        p.error("--43bsd cannot be used with a list of items")

    if args.bsd43:
        args.items = bsd43_files

    for fname, blocksize in args.items:
        if not Path(fname).is_file():
            p.error(f"File does not exist: {fname}")
        if blocksize < 16: 
            p.error(f"blocksize too small: {fname}//{blocksize}")

    return args


def add_file(output, filename, blocksize):
    try:
        with open(filename, "rb") as file:
            while True:
                block = file.read(blocksize)
                if not block:
                    break

                if len(block) < blocksize:
                    block += b"\x00" * (blocksize - len(block))

                length = struct.pack("<I", len(block))
                output.write(length)
                output.write(block)
                output.write(length)
    except OSError as error:
        raise RuntimeError(f"Can't open {filename}: {error.strerror}") from error


def end_file(output):
    output.write(b"\x00\x00\x00\x00")


def _main(args):
    output = (sys.stdout.buffer
              if args.output_fname == '-'
              else open(args.output_fname, "wb"))

    try:
        end_file(output)
        for filename, blocksize in args.items:
            add_file(output, filename, blocksize)
            end_file(output)
        end_file(output)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    output.flush()
    return 0


if __name__ == "__main__":
    sys.exit(_main(_parse_args(sys.argv)))
