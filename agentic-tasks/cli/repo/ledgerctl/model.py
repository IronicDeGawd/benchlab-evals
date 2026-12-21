from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Posting:
    account: str
    cents: Optional[int]  # None = amount omitted in the file
    line: int


@dataclass
class Transaction:
    date: str
    description: str
    line: int
    postings: List[Posting] = field(default_factory=list)
