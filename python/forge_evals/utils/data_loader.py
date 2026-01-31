"""Data loading utilities."""

import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Union, Iterator
import random

from ..evals.base import EvalSample


def load_dataset(
    path: Union[str, Path],
    format: str = "jsonl",
    limit: int = None,
    shuffle: bool = False,
    seed: int = None
) -> Iterator[EvalSample]:
    """Load dataset from file."""
    path = Path(path)
    
    if not path.exists():
        raise FileNotFoundError(f"Dataset file not found: {path}")
    
    # Load data
    if format.lower() == "jsonl":
        data = _load_jsonl(path)
    elif format.lower() == "json":
        data = _load_json(path)
    elif format.lower() == "csv":
        data = _load_csv(path)
    else:
        raise ValueError(f"Unsupported format: {format}")
    
    # Apply limit
    if limit:
        data = data[:limit]
    
    # Shuffle if requested
    if shuffle:
        if seed is not None:
            random.seed(seed)
        random.shuffle(data)
    
    # Convert to EvalSample objects
    for i, item in enumerate(data):
        yield EvalSample(
            id=item.get("id", str(i)),
            question=item.get("question", ""),
            expected=item.get("expected"),
            context=item.get("context"),
            metadata=item.get("metadata", {})
        )


def _load_jsonl(path: Path) -> List[Dict[str, Any]]:
    """Load JSONL file."""
    data = []
    with open(path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                data.append(json.loads(line))
    return data


def _load_json(path: Path) -> List[Dict[str, Any]]:
    """Load JSON file."""
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Handle both single object and array
    if isinstance(data, dict):
        return [data]
    elif isinstance(data, list):
        return data
    else:
        raise ValueError("JSON file must contain an object or array")


def _load_csv(path: Path) -> List[Dict[str, Any]]:
    """Load CSV file."""
    data = []
    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append(dict(row))
    return data
