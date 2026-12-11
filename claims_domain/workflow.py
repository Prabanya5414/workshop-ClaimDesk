from enum import Enum
from claims_domain.exceptions import InvalidClaimStatusError


class ClaimStatus(str, Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    MANAGER_APPROVED = "MANAGER_APPROVED"
    MANAGER_REJECTED = "MANAGER_REJECTED"
    FINANCE_APPROVED = "FINANCE_APPROVED"
    FINANCE_REJECTED = "FINANCE_REJECTED"
    RETURNED = "RETURNED"
    APPROVED = "APPROVED"
    PAID = "PAID"

class UserRole(str, Enum):
    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"
    FINANCE = "FINANCE"
    SYSTEM = "SYSTEM"

VALID_TRANSITIONS = {
    ClaimStatus.DRAFT: {
        ClaimStatus.SUBMITTED
    },

    ClaimStatus.SUBMITTED: {
        ClaimStatus.MANAGER_APPROVED,
        ClaimStatus.MANAGER_REJECTED,
        ClaimStatus.RETURNED,
    },

    ClaimStatus.MANAGER_APPROVED: {
        ClaimStatus.FINANCE_APPROVED,
        ClaimStatus.FINANCE_REJECTED,
        ClaimStatus.RETURNED,
        ClaimStatus.APPROVED,
    },

    ClaimStatus.FINANCE_APPROVED: {
        ClaimStatus.APPROVED
    },

    ClaimStatus.RETURNED: {
        ClaimStatus.SUBMITTED
    },

    ClaimStatus.APPROVED: {
        ClaimStatus.PAID
    }
}
def validate_transition(current_status, new_status):

    allowed_statuses = VALID_TRANSITIONS.get(current_status, set())

    if new_status not in allowed_statuses:
        raise InvalidClaimStatusError(
            f"Invalid transition: {current_status.value} "
            f"to {new_status.value}"
        )

    return True

ROLE_TRANSITIONS = {
    UserRole.EMPLOYEE: {
        (ClaimStatus.DRAFT, ClaimStatus.SUBMITTED),
        (ClaimStatus.RETURNED, ClaimStatus.SUBMITTED),
    },

    UserRole.MANAGER: {
        (ClaimStatus.SUBMITTED, ClaimStatus.MANAGER_APPROVED),
        (ClaimStatus.SUBMITTED, ClaimStatus.MANAGER_REJECTED),
        (ClaimStatus.SUBMITTED, ClaimStatus.RETURNED),
    },

    UserRole.FINANCE: {
        (ClaimStatus.MANAGER_APPROVED, ClaimStatus.FINANCE_APPROVED),
        (ClaimStatus.MANAGER_APPROVED, ClaimStatus.FINANCE_REJECTED),
        (ClaimStatus.MANAGER_APPROVED, ClaimStatus.RETURNED),
        (ClaimStatus.APPROVED, ClaimStatus.PAID)
    },

    UserRole.SYSTEM: {
        (ClaimStatus.MANAGER_APPROVED, ClaimStatus.APPROVED),
        (ClaimStatus.FINANCE_APPROVED, ClaimStatus.APPROVED)
    }
}
def validate_role_transition(role, current_status, new_status):

    transition = (current_status, new_status)

    allowed_transitions = ROLE_TRANSITIONS.get(role, set())

    if transition not in allowed_transitions:
        raise PermissionError(
            f"{role.value} is not allowed to change "
            f"{current_status.value} to {new_status.value}"
        )

    return True