from tools.chaos import (
    ChaosSimulator,
    TemporaryServiceError,
    retry_operation
)


chaos = ChaosSimulator(enabled=True)


def failing_operation():

    raise TemporaryServiceError(
        "503 Service Unavailable"
    )


try:

    retry_operation(
        failing_operation,
        chaos
    )

except TemporaryServiceError:

    print("Operation failed. Human review required.")


print("\nEXECUTION TRACE:")

for event in chaos.events:

    print(event)