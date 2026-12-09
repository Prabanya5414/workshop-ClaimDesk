
import hashlib

from claims_domain.receipts import check_duplicate_receipt

# Temporary in-memory receipt storage
receipts_db = {}

# Store hashes of previously uploaded receipts
existing_receipt_hashes = set()


def upload_receipt(claim_id: int, filename: str, file_content: bytes):

    # Generate SHA-256 hash from file content
    file_hash = hashlib.sha256(file_content).hexdigest()

    # Check for duplicate receipt
    check_duplicate_receipt(
        file_hash,
        existing_receipt_hashes
    )

    # Prepare receipt information
    receipt = {
        "filename": filename,
        "file_hash": file_hash
    }

    # Store receipt against its claim ID
    if claim_id not in receipts_db:
        receipts_db[claim_id] = []

    receipts_db[claim_id].append(receipt)

    # Remember the hash to detect future duplicates
    existing_receipt_hashes.add(file_hash)

    return receipt
