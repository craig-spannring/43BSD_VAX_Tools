#!/usr/bin/env python3

import struct
import sys

# Based on mkdisttap.pl
# ftp://ftp.mrynet.com/pub/os/PUPS/PDP-11/Boot_Images/2.11_on_Simh/211bsd/mkdisttap.pl
#
# Based on the maketape.c program and maketape.data.


def end_file():
    sys.stdout.buffer.write(b"\x00\x00\x00\x00")


def add_file(filename, blocksize):
    try:
        with open(filename, "rb") as file:
            while True:
                block = file.read(blocksize)
                if not block:
                    break

                if len(block) < blocksize:
                    block += b"\x00" * (blocksize - len(block))

                length = struct.pack("<I", len(block))
                sys.stdout.buffer.write(length)
                sys.stdout.buffer.write(block)
                sys.stdout.buffer.write(length)
    except OSError as error:
        raise RuntimeError(f"Can't open {filename}: {error.strerror}") from error


def _parse_args(args):
    pass


def _main(args):
    try:
        add_file("stand", 512)
        end_file()
        add_file("miniroot", 10240)
        end_file()
        add_file("rootdump", 10240)
        end_file()
        add_file("usr.tar", 10240)
        end_file()
        add_file("srcsys.tar", 10240)
        end_file()
        add_file("src.tar", 10240)
        end_file()
        end_file()
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(_main(_parse_args(sys.argv[1:])))
