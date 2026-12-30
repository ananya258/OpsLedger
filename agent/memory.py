from dataclasses import dataclass, field


@dataclass
class ConversationMemory:

    intent: str | None = None

    order_id: str | None = None

    pending_approval: dict | None = None

    awaiting: str | None = None

    history: list[dict] = field(default_factory=list)


    def add_message(
        self,
        role: str,
        content: str
    ) -> None:

        self.history.append({
            "role": role,
            "content": content
        })


    def set_intent(self, intent: str) -> None:

        if self.intent != intent:

            self.pending_approval = None
            self.awaiting = None

        self.intent = intent


    def set_order(self, order_id: str) -> None:

        order_id = order_id.strip().upper()

        if self.order_id != order_id:

            self.pending_approval = None
            self.awaiting = None

        self.order_id = order_id


    def clear_pending_approval(self) -> None:

        self.pending_approval = None


    def reset(self) -> None:

        self.intent = None
        self.order_id = None
        self.pending_approval = None
        self.awaiting = None
        self.history.clear()


if __name__ == "__main__":

    memory = ConversationMemory()

    memory.add_message(
        "user",
        "I want a refund"
    )

    memory.set_intent("refund_request")

    memory.awaiting = "order_id"

    print("\nINITIAL MEMORY:")
    print(memory)

    memory.add_message(
        "user",
        "ORD1005"
    )

    memory.set_order("ORD1005")

    print("\nAFTER RECEIVING ORDER ID:")
    print(memory)

    memory.pending_approval = {
        "order_id": "ORD1005",
        "amount": 3000
    }

    print("\nPENDING APPROVAL:")
    print(memory.pending_approval)

    memory.set_order("ORD1004")

    print("\nAFTER CHANGING ORDER:")
    print(memory)

    print("\nPending approval:",
          memory.pending_approval)