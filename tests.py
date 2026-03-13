import pytest

from solution import EventRegistration, UserStatus, DuplicateRequest, NotFound


def test_register_until_capacity_then_waitlist_fifo_positions():
    er = EventRegistration(capacity=2)

    s1 = er.register("u1")
    s2 = er.register("u2")
    s3 = er.register("u3")
    s4 = er.register("u4")

    assert s1 == UserStatus("registered")
    assert s2 == UserStatus("registered")
    assert s3 == UserStatus("waitlisted", 1)
    assert s4 == UserStatus("waitlisted", 2)

    snap = er.snapshot()
    assert snap["registered"] == ["u1", "u2"]
    assert snap["waitlist"] == ["u3", "u4"]


def test_cancel_registered_promotes_earliest_waitlisted_fifo():
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlist
    er.register("u3")  # waitlist

    er.cancel("u1")  # should promote u2

    assert er.status("u1") == UserStatus("none")
    assert er.status("u2") == UserStatus("registered")
    assert er.status("u3") == UserStatus("waitlisted", 1)

    snap = er.snapshot()
    assert snap["registered"] == ["u2"]
    assert snap["waitlist"] == ["u3"]


def test_duplicate_register_raises_for_registered_and_waitlisted():
    er = EventRegistration(capacity=1)
    er.register("u1")
    with pytest.raises(DuplicateRequest):
        er.register("u1")

    er.register("u2")  # waitlisted
    with pytest.raises(DuplicateRequest):
        er.register("u2")


def test_waitlisted_cancel_removes_and_updates_positions():
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlist pos1
    er.register("u3")  # waitlist pos2

    er.cancel("u2")    # remove from waitlist

    assert er.status("u2") == UserStatus("none")
    assert er.status("u3") == UserStatus("waitlisted", 1)

    snap = er.snapshot()
    assert snap["registered"] == ["u1"]
    assert snap["waitlist"] == ["u3"]


def test_capacity_zero_all_waitlisted_and_promotion_never_happens():
    er = EventRegistration(capacity=0)
    assert er.register("u1") == UserStatus("waitlisted", 1)
    assert er.register("u2") == UserStatus("waitlisted", 2)

    # No one can ever be registered when capacity=0
    assert er.status("u1") == UserStatus("waitlisted", 1)
    assert er.status("u2") == UserStatus("waitlisted", 2)
    assert er.snapshot()["registered"] == []

    # Cancel unknown should raise NotFound
    with pytest.raises(NotFound):
        er.cancel("missing")



#################################################################################
# Add your own additional tests here to cover more cases and edge cases as needed.
#################################################################################

def test_cancel_unknown_user_raises_notfound():
    # Validates: C6
    # Covers: AC7
    er = EventRegistration(capacity=2)

    with pytest.raises(NotFound):
        er.cancel("missing")


def test_reregister_after_registered_cancel_is_treated_as_new_request():
    # Validates: C6
    # Covers: AC8
    er = EventRegistration(capacity=1)

    er.register("u1")
    er.cancel("u1")

    assert er.status("u1") == UserStatus("none")
    assert er.register("u1") == UserStatus("registered")
    assert er.status("u1") == UserStatus("registered")


def test_multiple_cancellations_promote_in_fifo_order():
    # Validates: C3, C4, C6
    # Covers: AC3, AC4
    er = EventRegistration(capacity=2)

    er.register("u1")
    er.register("u2")
    er.register("u3")  # waitlist 1
    er.register("u4")  # waitlist 2

    er.cancel("u1")  # promotes u3
    er.cancel("u2")  # promotes u4

    assert er.snapshot()["registered"] == ["u3", "u4"]
    assert er.snapshot()["waitlist"] == []
    assert er.status("u3") == UserStatus("registered")
    assert er.status("u4") == UserStatus("registered")


def test_duplicate_registration_does_not_change_state():
    # Validates: C5, C6
    # Covers: AC5
    er = EventRegistration(capacity=1)

    er.register("u1")
    before = er.snapshot()

    with pytest.raises(DuplicateRequest):
        er.register("u1")

    after = er.snapshot()
    assert before == after
    assert after["registered"] == ["u1"]
    assert after["waitlist"] == []


def test_waitlist_order_preserved_after_middle_waitlisted_user_cancels():
    # Validates: C3, C6
    # Covers: AC6
    er = EventRegistration(capacity=1)

    er.register("u1")
    er.register("u2")
    er.register("u3")
    er.register("u4")

    er.cancel("u3")

    assert er.snapshot()["registered"] == ["u1"]
    assert er.snapshot()["waitlist"] == ["u2", "u4"]
    assert er.status("u2") == UserStatus("waitlisted", 1)
    assert er.status("u4") == UserStatus("waitlisted", 2)


def test_zero_capacity_all_users_remain_waitlisted_after_cancellations():
    # Validates: C1, C2, C3, C6
    # Covers: AC1
    er = EventRegistration(capacity=0)

    er.register("u1")
    er.register("u2")
    er.cancel("u1")

    assert er.status("u1") == UserStatus("none")
    assert er.status("u2") == UserStatus("waitlisted", 1)
    assert er.snapshot()["registered"] == []
    assert er.snapshot()["waitlist"] == ["u2"]

def test_cancel_registered_when_waitlist_empty():
    # Edge Case: EC5
    # Description: A cancellation occurs when the waitlist is empty
    # Linked Constraint ID(s): C6
    # Covered by Acceptance Criteria ID(s): AC6

    er = EventRegistration(capacity=2)

    er.register("u1")
    er.cancel("u1")

    assert er.snapshot()["registered"] == []
    assert er.snapshot()["waitlist"] == []
    assert er.status("u1") == UserStatus("none")


def test_waitlisted_user_cancels_before_promotion():
    # Edge Case: EC6
    # Description: A waitlisted user cancels before being promoted
    # Linked Constraint ID(s): C6
    # Covered by Acceptance Criteria ID(s): AC6

    er = EventRegistration(capacity=1)

    er.register("u1")
    er.register("u2")
    er.register("u3")

    er.cancel("u2")

    assert er.snapshot()["registered"] == ["u1"]
    assert er.snapshot()["waitlist"] == ["u3"]
    assert er.status("u2") == UserStatus("none")
    assert er.status("u3") == UserStatus("waitlisted", 1)

#################################################################################
# TEST CASES FOR LAB 9
#################################################################################

def test_negative_capacity_raises_valueerror():
    # Edge Case: Constructor validation
    # Description: Creating the system with a negative capacity should be rejected
    # Linked Constraint ID(s): C6, C7
    # Covered by Acceptance Criteria ID(s): AC1

    with pytest.raises(ValueError):
        EventRegistration(capacity=-1)

def test_non_integer_capacity_raises_typeerror():
    # Edge Case: Constructor validation
    # Description: Creating the system with a non-integer capacity should be rejected
    # Linked Constraint ID(s): C6, C7
    # Covered by Acceptance Criteria ID(s): AC1

    with pytest.raises(TypeError):
        EventRegistration(capacity=1.5)
    
def test_same_sequence_of_operations_produces_same_snapshot():
    # Edge Case: EC7
    # Description: The same valid sequence of operations is repeated and must produce the same result
    # Linked Constraint ID(s): C3, C4, C8
    # Covered by Acceptance Criteria ID(s): AC7

    er1 = EventRegistration(capacity=2)
    er2 = EventRegistration(capacity=2)

    er1.register("u1")
    er1.register("u2")
    er1.register("u3")
    er1.register("u4")
    er1.cancel("u1")
    er1.cancel("u3")

    er2.register("u1")
    er2.register("u2")
    er2.register("u3")
    er2.register("u4")
    er2.cancel("u1")
    er2.cancel("u3")

    assert er1.snapshot() == er2.snapshot()
    assert er1.snapshot()["registered"] == ["u2", "u4"]
    assert er1.snapshot()["waitlist"] == []

def test_case_sensitive_user_ids_are_treated_as_different_users():
    # Edge Case: Case sensitivity
    # Description: User IDs that differ only by case should be treated as different valid users
    # Linked Constraint ID(s): C3, C7
    # Covered by Acceptance Criteria ID(s): AC7

    er = EventRegistration(capacity=1)

    assert er.register("u1") == UserStatus("registered")
    assert er.register("U1") == UserStatus("waitlisted", 1)

    assert er.snapshot()["registered"] == ["u1"]
    assert er.snapshot()["waitlist"] == ["U1"]
    assert er.status("u1") == UserStatus("registered")
    assert er.status("U1") == UserStatus("waitlisted", 1)

def test_new_waitlisted_user_goes_to_end_after_middle_waitlist_cancel():
    # Edge Case: FIFO order preservation
    # Description: After a middle waitlisted user cancels, a new waitlisted user should still be appended at the end
    # Linked Constraint ID(s): C3, C8
    # Covered by Acceptance Criteria ID(s): AC2, AC8

    er = EventRegistration(capacity=1)

    er.register("u1")
    er.register("u2")
    er.register("u3")
    er.register("u4")

    er.cancel("u3")
    er.register("u5")

    assert er.snapshot()["registered"] == ["u1"]
    assert er.snapshot()["waitlist"] == ["u2", "u4", "u5"]
    assert er.status("u2") == UserStatus("waitlisted", 1)
    assert er.status("u4") == UserStatus("waitlisted", 2)
    assert er.status("u5") == UserStatus("waitlisted", 3)

def test_cancel_only_waitlisted_user_leaves_waitlist_empty():
    # Edge Case: EC6
    # Description: A waitlisted user cancels before promotion and no waitlisted users remain afterward
    # Linked Constraint ID(s): C3, C7
    # Covered by Acceptance Criteria ID(s): AC8

    er = EventRegistration(capacity=1)

    er.register("u1")
    er.register("u2")

    er.cancel("u2")

    assert er.snapshot()["registered"] == ["u1"]
    assert er.snapshot()["waitlist"] == []
    assert er.status("u2") == UserStatus("none")