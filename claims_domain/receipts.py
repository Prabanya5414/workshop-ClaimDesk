from claims_domain.exceptions import DuplicateReceiptError


def check_duplicate_receipt(file_hash, existing_hashes):

    if file_hash in existing_hashes:
        raise DuplicateReceiptError(
            f"Duplicate receipt detected: {file_hash}"
        )

    return True