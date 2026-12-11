class ClaimDeskException(Exception):
    """Base exception for all ClaimDesk domain errors."""
    pass


class ExpenseLimitExceededError(ClaimDeskException):
    pass


class UnknownExpenseCategoryError(ClaimDeskException):
    pass


class InvalidExpenseAmountError(ClaimDeskException):
    pass


class DuplicateReceiptError(ClaimDeskException):
    pass


class InvalidClaimStatusError(ClaimDeskException):
    pass


class EmptyClaimError(ClaimDeskException):
    pass