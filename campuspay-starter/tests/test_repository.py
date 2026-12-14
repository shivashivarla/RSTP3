
import pytest

from campuspay.exceptions import (
    AccountNotFoundError,
    DuplicateAccountError,
    InsufficientFundsError,
)
from campuspay.wallet import Wallet
from campuspay.repository import WalletRepository


def test_add_and_get_wallet(empty_repo):
    w1 = Wallet("test.student", 3000, "standard")

    empty_repo.add_wallet(w1)
    retrieved = empty_repo.get_wallet("test.student")

    assert retrieved.balance_cents == 3000
    assert empty_repo.count() == 1


def test_add_duplicate_wallet_raises(empty_repo):
    w1 = Wallet("dup.student", 1000)

    empty_repo.add_wallet(w1)

    with pytest.raises(DuplicateAccountError):
        empty_repo.add_wallet(Wallet("dup.student", 2000))


def test_get_nonexistent_wallet_raises(empty_repo):
    with pytest.raises(AccountNotFoundError):
        empty_repo.get_wallet("unknown.student")


def test_transfer_success(funded_repo):
    funded_repo.transfer("alice.epita", "bob.epita", 1500)

    assert funded_repo.get_wallet("alice.epita").balance_cents == 3500
    assert funded_repo.get_wallet("bob.epita").balance_cents == 3500


def test_transfer_insufficient_funds_leaves_balances_untouched(funded_repo):
    with pytest.raises(InsufficientFundsError):
        funded_repo.transfer("bob.epita", "alice.epita", 9999)

    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000
    assert funded_repo.get_wallet("alice.epita").balance_cents == 5000


def test_transfer_negative_amount_raises(funded_repo):
    with pytest.raises(ValueError, match="positive"):
        funded_repo.transfer("alice.epita", "bob.epita", -500)


def test_transfer_to_self_raises(funded_repo):
    with pytest.raises(ValueError, match="same"):
        funded_repo.transfer("alice.epita", "alice.epita", 500)


def test_transfer_unknown_account_raises(funded_repo):
    with pytest.raises(AccountNotFoundError):
        funded_repo.transfer("ghost.user", "alice.epita", 500)
