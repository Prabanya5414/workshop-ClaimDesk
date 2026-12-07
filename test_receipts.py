from claims_domain.receipts import check_duplicate_receipt
from claims_domain.exceptions import DuplicateReceiptError

existing_hashes = {"abc123", "xyz789"}

# Test 1: New receipt
try:
    check_duplicate_receipt("new456", existing_hashes)
    print("Test 1: Unique receipt accepted!")

except DuplicateReceiptError as error:
    print(error)


# Test 2: Duplicate receipt
try:
    check_duplicate_receipt("abc123", existing_hashes)
    print("Test 2: Unique receipt accepted!")

except DuplicateReceiptError as error:
    print("Test 2:", error)