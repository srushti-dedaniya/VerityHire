"""Recruitment pipeline stage definitions and transition validation state machine."""

PIPELINE_STAGES: tuple[str, ...] = (
    "applied",
    "under_review",
    "shortlisted",
    "assessment_pending",
    "assessment_completed",
    "interview_scheduled",
    "interview_completed",
    "selected",
    "rejected",
    "withdrawn",
)

STAGE_ORDER: dict[str, int] = {stage: idx for idx, stage in enumerate(PIPELINE_STAGES[:8])}

# Explicit forward transitions HR may take directly without requiring backward justification
ALLOWED_FORWARD_TRANSITIONS: dict[str, set[str]] = {
    "applied": {"under_review", "shortlisted", "rejected"},
    "under_review": {"shortlisted", "assessment_pending", "interview_scheduled", "rejected"},
    "shortlisted": {"assessment_pending", "interview_scheduled", "selected", "rejected"},
    "assessment_pending": {"assessment_completed", "interview_scheduled", "rejected"},
    "assessment_completed": {"interview_scheduled", "selected", "rejected"},
    "interview_scheduled": {"interview_completed", "rejected"},
    "interview_completed": {"selected", "rejected"},
    "selected": {"rejected"},
    "rejected": set(),
    "withdrawn": set(),
}

TERMINAL_STUDENT_WITHDRAW_BLOCKED = {"selected", "rejected", "withdrawn"}


def validate_stage_transition(
    previous_status: str,
    new_status: str,
    reason: str | None = None,
) -> tuple[bool, str | None]:
    """Validate HR stage transition and flag backward moves.

    Returns (is_backward_move, error_message_if_invalid).
    """
    if new_status not in PIPELINE_STAGES:
        return False, f"Invalid recruitment stage: {new_status}"
    if new_status == "withdrawn":
        return False, "Only candidates can withdraw their own application."
    if previous_status == "withdrawn":
        return False, "Cannot transition a withdrawn application."
    if previous_status == new_status:
        return False, "Application is already in this stage."

    if new_status in ALLOWED_FORWARD_TRANSITIONS.get(previous_status, set()):
        return False, None

    # Allow justified backward moves between active stages (excluding withdrawn)
    if previous_status in STAGE_ORDER and new_status in STAGE_ORDER:
        if STAGE_ORDER[new_status] < STAGE_ORDER[previous_status]:
            if not reason or len(reason.strip()) < 5:
                return True, "Provide a brief reason (at least 5 characters) when moving a candidate to an earlier stage."
            return True, None

    # Allow reopening rejected -> under_review with explicit reason
    if previous_status == "rejected" and new_status == "under_review":
        if not reason or len(reason.strip()) < 5:
            return True, "Provide a brief reason when reopening a rejected application."
        return True, None

    return False, f"Transition from '{previous_status}' to '{new_status}' is not allowed."
