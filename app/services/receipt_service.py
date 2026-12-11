import hashlib

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Receipt
from claims_domain.exceptions import DuplicateReceiptError


def upload_receipt(
    db: Session,
    expense_id: int,
    filename: str,
    file_content: bytes,
) -> Receipt:
    file_hash = hashlib.sha256(file_content).hexdigest()
    existing = db.scalar(
        select(Receipt.receipt_id).where(Receipt.file_hash == file_hash)
    )
    if existing is not None:
        raise DuplicateReceiptError(
            f"Duplicate receipt detected: {file_hash}"
        )

    receipt = Receipt(
        expense_id=expense_id,
        file_name=filename,
        file_hash=file_hash,
    )
    db.add(receipt)
    try:
        db.flush()
    except IntegrityError as error:
        db.rollback()
        constraint_name = getattr(
            getattr(error.orig, "diag", None),
            "constraint_name",
            None,
        )
        sqlite_unique = "receipts.file_hash" in str(error.orig)
        if constraint_name == "uq_receipts_file_hash" or sqlite_unique:
            raise DuplicateReceiptError(
                f"Duplicate receipt detected: {file_hash}"
            ) from error
        raise
    return receipt
