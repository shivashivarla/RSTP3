
"""Cycle 2: Tests for WalletRepository and atomic transaction guarantees.

Lead Test Engineer: Student B
Lead Implementation Engineer: Student C

Workflow (TDD Ping-Pong):
1. Student B writes failing tests (RED).
2. Student B commits the tests.
3. Student C implements WalletRepository (GREEN).
4. Student C commits the implementation.
"""

import pytest

from campuspay.exceptions import (
    AccountNotFoundError,
    DuplicateAccountError,
    InsufficientFundsError,
)

from campuspay.wallet import Wallet


# ==============================================================================
# Task 2.1: Basic Persistence Tests (Student B)
# ==============================================================================

def test_add_and_get_wallet(empty_repo):
    """Verify storing and retrieving a wallet."""

    wallet = Wallet("test.student", 3000, "standard")

    empty_repo.add_wallet(wallet)

    retrieved = empty_repo.get_wallet("test.student")

    assert retrieved.balance_cents == 3000
    assert empty_repo.count() == 1


def test_add_duplicate_wallet_raises(empty_repo):
    """Verify duplicate student IDs are not allowed."""

    wallet = Wallet("dup.student", 1000)

    empty_repo.add_wallet(wallet)

    with pytest.raises(DuplicateAccountError):
        empty_repo.add_wallet(Wallet("dup.student", 2000))


def test_get_nonexistent_wallet_raises(empty_repo):
    """Verify querying an unknown student ID raises an exception."""

    with pytest.raises(AccountNotFoundError):
        empty_repo.get_wallet("unknown.student")


# ==============================================================================
# Task 2.2: Transfer & Transaction Integrity Tests (Student B)
# ==============================================================================

def test_transfer_success(funded_repo):
    """Verify that a valid transfer moves money correctly."""

    funded_repo.transfer(
        "alice.epita",
        "bob.epita",
        1500
    )

    assert funded_repo.get_wallet(
        "alice.epita"
    ).balance_cents == 3500

    assert funded_repo.get_wallet(
        "bob.epita"
    ).balance_cents == 3500


def test_transfer_insufficient_funds_leaves_balances_untouched(funded_repo):
    """Verify atomicity when the sender has insufficient funds."""

    # Record original balances.
    original_alice = funded_repo.get_wallet(
        "alice.epita"
    ).balance_cents

    original_bob = funded_repo.get_wallet(
        "bob.epita"
    ).balance_cents

    # Bob attempts to transfer more money than he owns.
    with pytest.raises(InsufficientFundsError):
        funded_repo.transfer(
            "bob.epita",
            "alice.epita",
            9999
        )

    # CRITICAL ATOMICITY CHECK:
    # Neither account balance should change.
    assert funded_repo.get_wallet(
        "bob.epita"
    ).balance_cents == original_bob

    assert funded_repo.get_wallet(
        "alice.epita"
    ).balance_cents == original_alice


def test_transfer_negative_amount_raises(funded_repo):
    """Verify negative or zero transfers are rejected."""

    with pytest.raises(ValueError, match="positive"):
        funded_repo.transfer(
            "alice.epita",
            "bob.epita",
            -500
        )


def test_transfer_to_self_raises(funded_repo):
    """Verify transferring to the same account is rejected."""

    with pytest.raises(ValueError, match="same"):
        funded_repo.transfer(
            "alice.epita",
            "alice.epita",
            500
        )


def test_transfer_unknown_account_raises(funded_repo):
    """Verify transferring from an unknown account is rejected."""

    with pytest.raises(AccountNotFoundError):
        funded_repo.transfer(
            "ghost.user",
            "alice.epita",
            500
        )
