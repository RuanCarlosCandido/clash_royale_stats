"""One follow-up on known players only, kept separate from the main sample."""
import os

from .collect import fetch, read

FOLLOW_UP = (0, 1, 8, 9, 15, 17, 18, 25, 28)

if __name__ == "__main__":
    os.umask(0o077)
    for i in FOLLOW_UP:
        fetch(f"repeat{i:02}", read(f"log{i:02}")["path"])
