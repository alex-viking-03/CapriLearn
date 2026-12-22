from enum import Enum


class CourseStatus(str, Enum):
    DRAFT = "Draft"
    PENDING_REVIEW = "PendingReview"
    PUBLISHED = "Published"
    REJECTED = "Rejected"
    ARCHIVED = "Archived"