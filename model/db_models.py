from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
import hashlib
import json

@dataclass
class Transaction:
    transaction_id: int | None
    transaction_date: date
    transaction_hash: str = field(init=False)
    bank_transaction_id: int
    amount_minor: int
    currency: str
    type: str
    merchant_id: int | None = None
    merchant_message: str | None = None
    recipient: str | None = None
    sender: str | None = None
    category_id: int = 0

    def __post_init__(self):
        self.transaction_hash = self.generate_transaction_hash()

    def generate_transaction_hash(self):
        data = [
            str(self.transaction_date),
            self.bank_transaction_id,
            self.amount_minor,
            self.currency,
            self.type,
            self.merchant_message,
            self.sender,
            self.recipient
        ]

        serialized = json.dumps(data, ensure_ascii=False)

        return hashlib.sha256(
            serialized.encode("utf-8")
        ).hexdigest()

    @property
    def amount(self) -> Decimal:
        return Decimal(self.amount_minor) / Decimal(100)


@dataclass
class Category:
    category_id: int
    category_name: str

    def __str__(self):
        return f"ID {self.category_id} | Name {self.category_name}"

@dataclass
class Merchant:
    merchant_id: int
    category_id: int
    merchant_name: str
    aliases: list[str] = field(default_factory=list)

    def __str__(self):
        return f"ID {self.merchant_id} | Name {self.merchant_name} | Aliases {self.aliases}"
