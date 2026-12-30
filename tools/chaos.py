import time

from typing import Callable, TypeVar


T = TypeVar("T")

TEMPORARY_FAILURE_ORDER = "ORD1026"

PARTIAL_FAILURE_ORDER = "ORD1027"

MAX_ATTEMPTS = 3


class TemporaryServiceError(Exception):

    pass


class RefundTimeoutError(Exception):

    pass


class ChaosSimulator:

    def __init__(self, enabled: bool = False):

        self.enabled = enabled

        self.attempts = {}

        self.events = []


    def log(self, message: str) -> None:

        self.events.append(message)


    def reset(self) -> None:

        self.attempts.clear()

        self.events.clear()


    def simulate_lookup_failure(
        self,
        order_id: str
    ) -> None:

        if not self.enabled:

            return

        if order_id != TEMPORARY_FAILURE_ORDER:

            return

        count = self.attempts.get(order_id, 0) + 1

        self.attempts[order_id] = count

        if count <= 2:

            raise TemporaryServiceError(
                "503 Service Unavailable"
            )


    def simulate_refund_timeout(
        self,
        order_id: str
    ) -> None:

        if (
            self.enabled
            and order_id == PARTIAL_FAILURE_ORDER
        ):

            raise RefundTimeoutError(
                "Refund service timed out "
                "after shipment cancellation."
            )


def retry_operation(
    operation: Callable[[], T],
    chaos: ChaosSimulator
) -> T:

    for attempt in range(1, MAX_ATTEMPTS + 1):

        try:

            chaos.log(
                f"Attempt {attempt} started."
            )

            result = operation()

            chaos.log(
                f"Attempt {attempt} succeeded."
            )

            return result

        except TemporaryServiceError as error:

            chaos.log(
                f"Attempt {attempt} failed: {error}"
            )

            if attempt == MAX_ATTEMPTS:

                chaos.log(
                    "Retry limit reached. "
                    "Human escalation required."
                )

                raise

            delay = 2 ** (attempt - 1)

            chaos.log(
                f"Retrying after {delay} second(s)."
            )

            time.sleep(delay)

    raise RuntimeError("Retry loop exhausted.")


if __name__ == "__main__":

    from tools.order_lookup import lookup_order

    chaos = ChaosSimulator(enabled=True)

    def operation():

        chaos.simulate_lookup_failure("ORD1026")

        return lookup_order("ORD1026")

    try:

        result = retry_operation(
            operation,
            chaos
        )

        print("\nORDER RESULT:")

        if result:

            print("Order ID:", result["order_id"])

            print("Product:", result["product"])

            print("Status:", result["status"])

        else:

            print("Order not found.")

    except TemporaryServiceError:

        print("Service unavailable. Escalating.")

    print("\nEXECUTION TRACE:")

    for event in chaos.events:

        print(event)