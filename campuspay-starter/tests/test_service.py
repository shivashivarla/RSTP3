import pytest
import requests

from campuspay.exceptions import (
    InsufficientFundsError,
    MissingApiKeyError,
    NotificationFailedError,
)
from campuspay.service import PaymentService


class DummyResponse:
    def __init__(self, status_code: int = 200, json_data: dict = None):
        self.status_code = status_code
        self._json_data = json_data or {"status": "ok"}

    def json(self):
        return self._json_data


# Test 1: Missing API key
def test_notification_missing_api_key_raises(monkeypatch, empty_repo):
    monkeypatch.delenv("CAMPUSPAY_API_KEY", raising=False)

    service = PaymentService(empty_repo)

    with pytest.raises(MissingApiKeyError):
        service.send_payment_notification(
            "alice.epita", 1000, "Coffee"
        )


# Test 2: Successful notification
def test_notification_success_mocked(monkeypatch, empty_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_secret_key_123")

    def fake_post(url, headers, json, timeout):
        assert headers["Authorization"] == "Bearer test_secret_key_123"
        assert json["student_id"] == "alice.epita"
        assert json["amount_cents"] == 1500
        assert json["message"] == "Cafeteria lunch"
        assert timeout == 5.0

        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)

    service = PaymentService(empty_repo)

    result = service.send_payment_notification(
        "alice.epita", 1500, "Cafeteria lunch"
    )

    assert result is True


# Test 3: Network failure
def test_notification_network_failure_handled(monkeypatch, empty_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    def fake_failing_post(url, headers, json, timeout):
        raise requests.exceptions.ConnectionError(
            "DNS failure: host unreachable"
        )

    monkeypatch.setattr(requests, "post", fake_failing_post)

    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError):
        service.send_payment_notification(
            "alice.epita", 1500, "Cafeteria lunch"
        )


# Test 4: HTTP 500 error
def test_notification_http_500_raises(monkeypatch, empty_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    monkeypatch.setattr(
        requests,
        "post",
        lambda *args, **kwargs: DummyResponse(status_code=500),
    )

    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match="500"):
        service.send_payment_notification(
            "alice.epita", 500, "Coffee"
        )


# Test 5: Successful discounted payment
def test_pay_with_discount_success(monkeypatch, funded_repo):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    notification_calls = []

    def fake_post(url, headers, json, timeout):
        notification_calls.append(json)
        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)

    service = PaymentService(funded_repo)

    charged = service.pay_with_discount(
        "alice.epita", 1000, "Algorithms Book"
    )

    assert charged == 800

    wallet = funded_repo.get_wallet("alice.epita")
    assert wallet.balance_cents == 4200

    assert len(notification_calls) == 1


# Test 6: Insufficient funds
def test_pay_with_discount_insufficient_funds_raises(
    monkeypatch, funded_repo
):
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    service = PaymentService(funded_repo)

    with pytest.raises(InsufficientFundsError):
        service.pay_with_discount(
            "bob.epita", 5000, "Computer monitor"
        )

    wallet = funded_repo.get_wallet("bob.epita")
    assert wallet.balance_cents == 2000