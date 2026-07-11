from __future__ import annotations

import argparse
from pathlib import Path

from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Download the optional local StayLens generator.")
    parser.add_argument("--model", default="google/flan-t5-small")
    parser.add_argument("--output", type=Path, default=ROOT / "models" / "flan-t5-small")
    args = parser.parse_args()

    args.output.mkdir(parents=True, exist_ok=True)
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForSeq2SeqLM.from_pretrained(args.model)
    tokenizer.save_pretrained(args.output)
    model.save_pretrained(args.output)
    print(f"Saved {args.model} to {args.output}")


if __name__ == "__main__":
    main()
