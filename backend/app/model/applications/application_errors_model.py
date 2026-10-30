"""
Application command errors mapped to HTTP responses by the Candidate and Recruiter controllers.
"""


class ApplicationCvRequiredError(ValueError):
    def __init__(self):
        super().__init__("cv not found")


class ApplicationJobNotFoundError(ValueError):
    def __init__(self):
        super().__init__("job not found")


class ApplicationJobClosedError(ValueError):
    def __init__(self):
        super().__init__("job is closed")


class ApplicationAlreadyExistsError(ValueError):
    def __init__(self):
        super().__init__("application already exists")


class ApplicationNotFoundError(ValueError):
    def __init__(self):
        super().__init__("application not found")


class ApplicationNotEditableError(ValueError):
    def __init__(self):
        super().__init__("application is not editable")


class ApplicationNotWithdrawableError(ValueError):
    def __init__(self):
        super().__init__("application is not withdrawable")


class ApplicationNotDecidableError(ValueError):
    def __init__(self):
        super().__init__("application is not decidable")


class InvalidApplicationDecisionError(ValueError):
    def __init__(self):
        super().__init__("invalid decision")
