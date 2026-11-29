"""Minimal bounded worker entry point.

The MVP performs fixture analysis synchronously. This process is reserved for explicitly
queued repository and benchmark jobs; it never executes imported repository code.
"""
import time


def main() -> None:
    while True:
        time.sleep(30)


if __name__ == "__main__":
    main()
