"""The listing state machine. Pure rules: no database, no framework."""

from enum import StrEnum


class Status(StrEnum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    ACTIVE = "active"
    UNDER_OFFER = "under_offer"
    CLOSED = "closed"
    EXPIRED = "expired"
    REMOVED = "removed"


class Actor(StrEnum):
    OWNER = "owner"  # the listing's owner or organization staff
    STAFF = "staff"  # platform moderators
    SYSTEM = "system"  # automated checks and timers


S, A = Status, Actor

_ALLOWED: dict[tuple[Status, Status], frozenset[Actor]] = {
    (S.DRAFT, S.IN_REVIEW): frozenset({A.OWNER}),
    (S.IN_REVIEW, S.DRAFT): frozenset({A.STAFF, A.SYSTEM}),
    (S.IN_REVIEW, S.ACTIVE): frozenset({A.STAFF, A.SYSTEM}),
    (S.IN_REVIEW, S.REMOVED): frozenset({A.STAFF}),
    (S.ACTIVE, S.UNDER_OFFER): frozenset({A.OWNER}),
    (S.UNDER_OFFER, S.ACTIVE): frozenset({A.OWNER}),
    (S.ACTIVE, S.CLOSED): frozenset({A.OWNER}),
    (S.UNDER_OFFER, S.CLOSED): frozenset({A.OWNER}),
    (S.ACTIVE, S.EXPIRED): frozenset({A.SYSTEM}),
    (S.EXPIRED, S.ACTIVE): frozenset({A.OWNER}),
    (S.ACTIVE, S.REMOVED): frozenset({A.STAFF}),
    (S.UNDER_OFFER, S.REMOVED): frozenset({A.STAFF}),
    (S.EXPIRED, S.REMOVED): frozenset({A.STAFF}),
}

EDITABLE = frozenset({Status.DRAFT, Status.ACTIVE, Status.UNDER_OFFER})
LIVE = frozenset({Status.ACTIVE, Status.UNDER_OFFER})


class InvalidTransition(Exception):
    def __init__(self, source: Status, target: Status, actor: Actor) -> None:
        super().__init__(f"{actor} cannot move a listing from {source} to {target}")
        self.source, self.target, self.actor = source, target, actor


def can_transition(source: Status, target: Status, actor: Actor) -> bool:
    return actor in _ALLOWED.get((source, target), frozenset())


def assert_transition(source: Status, target: Status, actor: Actor) -> None:
    if not can_transition(source, target, actor):
        raise InvalidTransition(source, target, actor)
