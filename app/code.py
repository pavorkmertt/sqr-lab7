from collections import namedtuple
from decimal import Decimal, InvalidOperation
import hashlib
import secrets

Order = namedtuple('Order', 'id, items')
Item = namedtuple('Item', 'type, description, amount, quantity')
MAX_ORDER_TOTAL = Decimal("1000000")
HASH_ITERATIONS = 200_000
HASH_ALGORITHM = "pbkdf2_sha256"


def _to_decimal(value):
    return Decimal(str(value))


def _normalize_password(password):
    if isinstance(password, bytes):
        return password
    if isinstance(password, str):
        return password.encode("utf-8")
    raise TypeError("Password must be str or bytes")


def validorder(order: Order):
    net = Decimal("0")
    total_payable = Decimal("0")

    for item in order.items:
        try:
            amount = _to_decimal(item.amount)
            quantity = _to_decimal(item.quantity)
        except (InvalidOperation, ValueError):
            return "Invalid item type: %s" % item.type

        if item.type == 'payment':
            net += amount
        elif item.type == 'product':
            line_total = amount * quantity
            total_payable += line_total
            net -= line_total
        else:
            return "Invalid item type: %s" % item.type

    if total_payable > MAX_ORDER_TOTAL:
        return "Total amount payable for an order exceeded"

    if net == 0:
        return "Order ID: %s - Full payment received!" % order.id

    return "Order ID: %s - Payment imbalance: $%0.2f" % (order.id, net)


class Hasher:
    def password_hash(self, password):
        password_bytes = _normalize_password(password)
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password_bytes, salt, HASH_ITERATIONS)
        return (
            f"{HASH_ALGORITHM}${HASH_ITERATIONS}$"
            f"{salt.hex()}${digest.hex()}"
        )

    def password_verification(self, password, password_hash):
        try:
            algorithm, iterations, salt_hex, digest_hex = password_hash.split("$", 3)
            if algorithm != HASH_ALGORITHM:
                return False

            password_bytes = _normalize_password(password)
            salt = bytes.fromhex(salt_hex)
            expected_digest = bytes.fromhex(digest_hex)
            actual_digest = hashlib.pbkdf2_hmac(
                "sha256",
                password_bytes,
                salt,
                int(iterations),
            )
        except (AttributeError, TypeError, ValueError):
            return False

        return secrets.compare_digest(actual_digest, expected_digest)
