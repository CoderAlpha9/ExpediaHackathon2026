from __future__ import annotations

import argparse
import json
import random
import re
import shutil
from pathlib import Path

import torch
from sentence_transformers import InputExample, SentenceTransformer, models
from transformers import BertConfig, BertModel, BertTokenizerFast

ROOT = Path(__file__).resolve().parents[1]

import sys
sys.path.insert(0, str(ROOT))

from src.config import ASPECT_DESCRIPTIONS, ASPECT_QUERY_EXAMPLES, PHRASE_RULES

TOKEN_RE = re.compile(r"[a-z0-9']+")


def collect_training_texts() -> dict[str, list[str]]:
    grouped = {aspect: [description] for aspect, description in ASPECT_DESCRIPTIONS.items()}
    for aspect, examples in ASPECT_QUERY_EXAMPLES.items():
        grouped[aspect].extend(examples)
    for phrase, aspect, _ in PHRASE_RULES:
        grouped.setdefault(aspect, []).append(phrase)
    return {aspect: sorted(set(texts)) for aspect, texts in grouped.items()}


def build_vocab(texts: list[str], path: Path) -> int:
    tokens = set()
    for text in texts:
        tokens.update(TOKEN_RE.findall(text.lower()))
    vocab = ["[PAD]", "[UNK]", "[CLS]", "[SEP]", "[MASK]"] + sorted(tokens)
    path.write_text("\n".join(vocab) + "\n", encoding="utf-8")
    return len(vocab)


def build_training_examples(grouped: dict[str, list[str]], seed: int) -> list[InputExample]:
    rng = random.Random(seed)
    aspects = sorted(grouped)
    examples: list[InputExample] = []

    for aspect in aspects:
        anchor = ASPECT_DESCRIPTIONS[aspect]
        texts = grouped[aspect]
        for text in texts:
            examples.append(InputExample(texts=[text, anchor], label=1.0))
            other_aspects = [candidate for candidate in aspects if candidate != aspect]
            for negative_aspect in rng.sample(other_aspects, k=min(4, len(other_aspects))):
                examples.append(
                    InputExample(
                        texts=[text, ASPECT_DESCRIPTIONS[negative_aspect]],
                        label=0.0,
                    )
                )

        if len(texts) > 1:
            for _ in range(min(20, len(texts) * 2)):
                left, right = rng.sample(texts, 2)
                examples.append(InputExample(texts=[left, right], label=1.0))

    rng.shuffle(examples)
    return examples


def train_model(output_dir: Path, epochs: int = 12, seed: int = 17) -> dict:
    random.seed(seed)
    torch.manual_seed(seed)
    grouped = collect_training_texts()
    all_texts = [text for texts in grouped.values() for text in texts]

    build_dir = output_dir.parent / f".{output_dir.name}_build"
    if build_dir.exists():
        shutil.rmtree(build_dir)
    build_dir.mkdir(parents=True)

    vocab_path = build_dir / "vocab.txt"
    vocab_size = build_vocab(all_texts, vocab_path)
    tokenizer = BertTokenizerFast(vocab_file=str(vocab_path), do_lower_case=True)
    tokenizer.save_pretrained(build_dir)

    config = BertConfig(
        vocab_size=vocab_size,
        hidden_size=32,
        num_hidden_layers=1,
        num_attention_heads=4,
        intermediate_size=64,
        hidden_dropout_prob=0.08,
        attention_probs_dropout_prob=0.08,
        max_position_embeddings=64,
        pad_token_id=tokenizer.pad_token_id,
    )
    BertModel(config).save_pretrained(build_dir)

    transformer = models.Transformer(str(build_dir), max_seq_length=64)
    pooling = models.Pooling(
        transformer.get_word_embedding_dimension(),
        pooling_mode_mean_tokens=True,
    )
    model = SentenceTransformer(modules=[transformer, pooling])

    train_examples = build_training_examples(grouped, seed)
    optimizer = torch.optim.AdamW(model.parameters(), lr=2e-3, weight_decay=0.01)
    model.train()
    batch_size = 256
    for epoch in range(epochs):
        random.Random(seed + epoch).shuffle(train_examples)
        running = 0.0
        for offset in range(0, len(train_examples), batch_size):
            batch = train_examples[offset: offset + batch_size]
            left = [example.texts[0] for example in batch]
            right = [example.texts[1] for example in batch]
            labels = torch.tensor([float(example.label) for example in batch], dtype=torch.float32)
            left_features = model.tokenize(left)
            right_features = model.tokenize(right)
            left_embedding = model(left_features)["sentence_embedding"]
            right_embedding = model(right_features)["sentence_embedding"]
            cosine = torch.nn.functional.cosine_similarity(left_embedding, right_embedding)
            loss_value = torch.nn.functional.mse_loss((cosine + 1.0) / 2.0, labels)
            optimizer.zero_grad()
            loss_value.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            running += float(loss_value.detach())
        print(f"epoch {epoch + 1}/{epochs} loss={running:.4f}")
    model.eval()

    if output_dir.exists():
        shutil.rmtree(output_dir)
    model.save(str(output_dir))
    shutil.rmtree(build_dir, ignore_errors=True)

    manifest = {
        "model_name": "staylens-semantic-mini",
        "architecture": "1-layer BERT sentence encoder",
        "embedding_dimension": int(model.get_sentence_embedding_dimension()),
        "training_examples": len(train_examples),
        "aspects": len(grouped),
        "epochs": epochs,
        "seed": seed,
        "external_download_required": False,
    }
    (output_dir / "staylens_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the bundled StayLens semantic encoder.")
    parser.add_argument("--output", type=Path, default=ROOT / "models" / "staylens-semantic-mini")
    parser.add_argument("--epochs", type=int, default=12)
    args = parser.parse_args()
    manifest = train_model(args.output, epochs=args.epochs)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
