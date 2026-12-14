
"""Payment orchestration and external notification service layer."""

import os
import requests

from campuspay.exceptions import (
    InsufficientFundsError,
    MissingApiKeyError,
    NotificationFailedError,
)
from campuspay.repository import WalletRepository
from campuspay.wallet import calculate_discount


class PaymentService:
    """Service orchestrating payments, discount application, and third-party notifications."""

    DEFAULT_NOTIFICATION_URL = (
        "https://api.campuspay-notifications.internal/v1/notify"
    )

    def __init__(
        self,
        repo: WalletRepository,
        notification_url: str = DEFAULT_NOTIFICATION_URL,
    ) -> None:
        self.repo = repo
        self.notification_url = notification_url

    def send_payment_notification(
        self,
        student_id: str,
        amount_cents: int,
        message: str,
    ) -> bool:
        """Send an outbound notification via an external HTTP API."""

        # Get API key from environment
        api_key = os.getenv("CAMPUSPAY_API_KEY")

        if not api_key:
            raise MissingApiKeyError(
                "CAMPUSPAY_API_KEY not configured"
            )

        # Prepare request headers
        headers = {
            "Authorization": f"Bearer {api_key}"
        }

        # Prepare notification payload
        payload = {
            "student_id": student_id,
            "amount_cents": amount_cents,
            "message": message,
        }

        # Send HTTP request
        try:
            response = requests.post(
                self.notification_url,
                headers=headers,
                json=payload,
                timeout=5.0,
            )

        except requests.exceptions.RequestException as err:
            raise NotificationFailedError(
                "Failed to reach notification gateway"
            ) from err

        # Check HTTP response
        if response.status_code != 200:
            raise NotificationFailedError(
                f"HTTP error: {response.status_code}"
            )

        return True

    def pay_with_discount(
        self,
        student_id: str,
        amount_cents: int,
        item_name: str,
    ) -> int:
        """Apply student discount, deduct balance, and send notification."""

        # 1. Get student's wallet
        wallet = self.repo.get_wallet(student_id)

        # 2. Calculate discounted price
        final_amount = calculate_discount(wallet, amount_cents)

        # 3. Check sufficient balance
        if wallet.balance_cents < final_amount:
            raise InsufficientFundsError(
                "Insufficient funds for this payment"
            )

        # 4. Deduct payment
        wallet.deduct(final_amount)

        # 5. Send notification
        self.send_payment_notification(
            student_id,
            final_amount,
            f"Payment successful for {item_name}",
        )

        # 6. Return amount charged
        return final_amount
