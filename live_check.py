"""Smoke test against Anthropic API."""

import sys

sys.path.insert(0, "src")
from bloodwork.extraction import summarize

if __name__ == "__main__":
    data = open(sys.argv[1], "rb").read()
    result = summarize(data)
    print(result.model_dump_json(indent=2))
