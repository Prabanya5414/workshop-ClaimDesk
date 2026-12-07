from claims_domain.workflow import (
    ClaimStatus,
    validate_transition
)

# Test 1: Valid transition
try:
    validate_transition(
        ClaimStatus.DRAFT,
        ClaimStatus.SUBMITTED
    )
    print("Test 1: Transition allowed!")

except ValueError as error:
    print(error)


# Test 2: Invalid transition
try:
    validate_transition(
        ClaimStatus.DRAFT,
        ClaimStatus.PAID
    )
    print("Test 2: Transition allowed!")

except ValueError as error:
    print("Test 2:", error)


# Test 3: Rejected claim cannot be resubmitted
try:
    validate_transition(
        ClaimStatus.MANAGER_REJECTED,
        ClaimStatus.SUBMITTED
    )

except ValueError as error:
    print("Test 3:", error)