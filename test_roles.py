from claims_domain.workflow import (
    ClaimStatus,
    UserRole,
    validate_role_transition
)

# Test 1: Employee submits claim
try:
    validate_role_transition(
        UserRole.EMPLOYEE,
        ClaimStatus.DRAFT,
        ClaimStatus.SUBMITTED
    )
    print("Test 1: Employee submission allowed!")

except PermissionError as error:
    print(error)


# Test 2: Employee tries to approve claim
try:
    validate_role_transition(
        UserRole.EMPLOYEE,
        ClaimStatus.SUBMITTED,
        ClaimStatus.MANAGER_APPROVED
    )
    print("Test 2: Employee approval allowed!")

except PermissionError as error:
    print("Test 2:", error)


# Test 3: Manager approves claim
try:
    validate_role_transition(
        UserRole.MANAGER,
        ClaimStatus.SUBMITTED,
        ClaimStatus.MANAGER_APPROVED
    )
    print("Test 3: Manager approval allowed!")

except PermissionError as error:
    print(error)