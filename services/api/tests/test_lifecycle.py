import pytest

from space_shape_api.modules.listings.lifecycle import (
    Actor,
    InvalidTransition,
    Status,
    assert_transition,
    can_transition,
)


def test_owner_submits_draft_for_review():
    assert can_transition(Status.DRAFT, Status.IN_REVIEW, Actor.OWNER)


def test_owner_cannot_approve_own_listing():
    assert not can_transition(Status.IN_REVIEW, Status.ACTIVE, Actor.OWNER)


def test_owner_cannot_skip_review():
    assert not can_transition(Status.DRAFT, Status.ACTIVE, Actor.OWNER)


def test_only_staff_remove_live_listings():
    assert can_transition(Status.ACTIVE, Status.REMOVED, Actor.STAFF)
    assert not can_transition(Status.ACTIVE, Status.REMOVED, Actor.OWNER)


def test_only_the_system_expires_listings():
    assert can_transition(Status.ACTIVE, Status.EXPIRED, Actor.SYSTEM)
    assert not can_transition(Status.ACTIVE, Status.EXPIRED, Actor.OWNER)


def test_removed_is_terminal_for_everyone():
    for target in Status:
        for actor in Actor:
            assert not can_transition(Status.REMOVED, target, actor)


def test_assert_transition_raises():
    with pytest.raises(InvalidTransition):
        assert_transition(Status.CLOSED, Status.ACTIVE, Actor.OWNER)
