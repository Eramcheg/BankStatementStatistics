import hashlib
import json


def generate_transaction_hash(transaction):
    data = [
        str(transaction.date),
        transaction.bank_transaction_id,
        transaction.amount,
        transaction.currency,
        transaction.type,
        transaction.merchant_message,
        transaction.sender,
        transaction.recipient
    ]

    serialized = json.dumps(data, ensure_ascii=False)

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()
