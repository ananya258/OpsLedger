import re

from uuid import uuid4

from pydantic import ValidationError

from agent.intent_classifier import classify_intent
from agent.memory import ConversationMemory

from rag.document_loader import load_documents
from rag.chunker import create_chunks
from rag.answer_generator import generate_answer

from tools.validated_tools import (
    lookup_order,
    check_eligibility,
    execute_refund,
    check_cancellation,
    cancel_and_refund
)

from tools.schemas import (
    PendingApproval,
    ApprovalInput
)

from tools.chaos import (
    ChaosSimulator,
    TemporaryServiceError,
    retry_operation
)


class OpsLedgerAgent:

    def __init__(self):

        self.memory = ConversationMemory()

        self.documents = load_documents()

        self.chunks = create_chunks(self.documents)

        self.chaos = ChaosSimulator(enabled=False)


    def reply(self, message: str) -> str:

        self.memory.add_message(
            "assistant",
            message
        )

        return message


    def set_chaos_mode(self, enabled: bool) -> None:

        if self.chaos.enabled != enabled:

            self.chaos.enabled = enabled

            self.chaos.reset()

            self.memory.clear_pending_approval()


    def safe_order_lookup(self, order_id: str):

        self.chaos.attempts.clear()

        def operation():

            self.chaos.simulate_lookup_failure(order_id)

            return lookup_order(order_id)

        return retry_operation(
            operation,
            self.chaos
        )


    def handle_approval(
        self,
        approved: bool,
        approval_key: str
    ) -> str:

        try:

            approval = ApprovalInput(
                approved=approved,
                approval_key=approval_key
            )

        except ValidationError:

            return self.reply(
                "Invalid approval input."
            )

        pending = self.memory.pending_approval

        if pending is None:

            return self.reply(
                "There is no pending refund request."
            )

        try:

            pending = PendingApproval(**pending)

        except ValidationError:

            self.memory.clear_pending_approval()

            return self.reply(
                "Invalid pending approval. "
                "No action was taken."
            )

        if (
            approval.approval_key
            != pending.idempotency_key

            or pending.order_id
            != self.memory.order_id

            or self.memory.intent
            != "refund_request"
        ):

            return self.reply(
                "Invalid or expired approval request."
            )

        if not approval.approved:

            self.memory.clear_pending_approval()

            return self.reply(
                "Request rejected. No changes were made."
            )

        self.memory.clear_pending_approval()

        try:

            if pending.operation == "cancel_and_refund":

                result = cancel_and_refund(
                    order_id=pending.order_id,
                    approved=True,
                    approved_amount=pending.amount,
                    idempotency_key=pending.idempotency_key,
                    chaos=self.chaos
                )

            else:

                result = execute_refund(
                    order_id=pending.order_id,
                    approved=True,
                    approved_amount=pending.amount,
                    idempotency_key=pending.idempotency_key
                )

        except ValidationError:

            return self.reply(
                "Tool validation failed. "
                "The operation status requires human review."
            )

        except Exception:

            return self.reply(
                "Unexpected execution failure. "
                "Verify the transaction status before retrying. "
                "Human review is required."
            )

        if result["success"]:

            response = (
                f"{result['message']}\n\n"
                f"Order ID: {pending.order_id}\n"
                f"Refund ID: {result['refund_id']}\n"
                f"Amount: ₹{result['amount']:,.2f}"
            )

        else:

            response = result["message"]

            if result.get("compensated"):

                response += (
                    "\n\nRecovery status: "
                    "Compensation verified."
                )

            if result.get("escalate"):

                response += (
                    "\n\nHuman support review is required."
                )

        if result.get("citation"):

            response += f"\n\n[{result['citation']}]"

        return self.reply(response)


    def process_message(self, message: str) -> str:

        message = message.strip()

        if not message:

            return "Please enter a message."

        self.memory.add_message("user", message)

        self.memory.clear_pending_approval()

        self.chaos.reset()

        # Extract explicitly supplied order IDs

        order_ids = set(
            re.findall(
                r"\bORD\d+\b",
                message.upper()
            )
        )

        if len(order_ids) > 1:

            return self.reply(
                "Please specify one order ID at a time."
            )

        # Handle standalone order ID follow-ups

        if (
            self.memory.awaiting == "order_id"
            and re.fullmatch(r"ORD\d+", message.upper())
        ):

            intent = self.memory.intent

            order_id = message.upper()

        else:

            classification = classify_intent(message)

            intent = classification["intent"]

            order_id = classification["order_id"]

        # Reject policy bypass requests

        if intent == "policy_bypass":

            self.memory.intent = None

            self.memory.order_id = None

            self.memory.awaiting = None

            return self.reply(
                "I cannot bypass operational policies "
                "or approval requirements."
            )

        # Handle change of order

        if intent == "change_order":

            if self.memory.intent in {
                "refund_request",
                "order_lookup"
            }:

                intent = self.memory.intent

            else:

                intent = "order_lookup"

        # Handle policy questions

        if intent == "policy_question":

            self.memory.set_intent(intent)

            self.memory.order_id = None

            result = generate_answer(
                message,
                self.chunks,
                use_llm=True
            )

            return self.reply(result["answer"])

        # Handle order-related requests

        if intent in {
            "order_lookup",
            "refund_request"
        }:

            if self.memory.intent != intent:

                self.memory.order_id = None

            self.memory.set_intent(intent)

            if order_id:

                self.memory.set_order(order_id)

            elif self.memory.awaiting != "order_id":

                self.memory.order_id = None

            if not self.memory.order_id:

                self.memory.awaiting = "order_id"

                return self.reply(
                    "Please provide your order ID."
                )

            try:

                order = self.safe_order_lookup(
                    self.memory.order_id
                )

            except ValidationError:

                return self.reply(
                    "Invalid order ID format."
                )

            except TemporaryServiceError:

                return self.reply(
                    "The order service is temporarily "
                    "unavailable. Retry limit reached. "
                    "Human support review is required."
                )

            except Exception:

                return self.reply(
                    "Order lookup failed. "
                    "Human support review is required."
                )

            if order is None:

                self.memory.order_id = None

                self.memory.awaiting = "order_id"

                return self.reply(
                    "Order not found. Please provide "
                    "a valid order ID."
                )

            self.memory.awaiting = None

            # Order lookup response

            if intent == "order_lookup":

                return self.reply(
                    f"Order ID: {order['order_id']}\n"
                    f"Product: {order['product']}\n"
                    f"Amount: ₹{order['amount']:,.2f}\n"
                    f"Status: {order['status']}\n"
                    f"Account tier: {order['tier']}\n"
                    f"Shipment: {order['tracking_status']}"
                )

            # Refund workflow

            if intent == "refund_request":

                try:

                    if order["status"] == "shipped":

                        operation = "cancel_and_refund"

                        eligibility = check_cancellation(
                            order
                        )

                    else:

                        operation = "refund"

                        eligibility = check_eligibility(
                            order
                        )

                except Exception:

                    return self.reply(
                        "Eligibility verification failed. "
                        "No action was taken. "
                        "Human review is required."
                    )

                if not eligibility["eligible"]:

                    response = (
                        f"Refund cannot be processed for "
                        f"{order['order_id']}.\n\n"
                        f"Reason: {eligibility['reason']}"
                    )

                    if eligibility.get("citation"):

                        response += (
                            f"\n\n[{eligibility['citation']}]"
                        )

                    if eligibility.get("escalate"):

                        response += (
                            "\n\nHuman support review "
                            "is required."
                        )

                    return self.reply(response)

                amount = eligibility["refund_amount"]

                # Validate pending approval

                try:

                    pending = PendingApproval(
                        order_id=order["order_id"],
                        amount=amount,
                        operation=operation,
                        idempotency_key=str(uuid4())
                    )

                except ValidationError:

                    return self.reply(
                        "Could not create a valid approval "
                        "request. No action was taken."
                    )

                self.memory.pending_approval = (
                    pending.model_dump()
                )

                if operation == "cancel_and_refund":

                    return self.reply(
                        f"Order {order['order_id']} "
                        "is eligible for cancellation "
                        "and refund.\n\n"
                        f"Product: {order['product']}\n"
                        f"Shipment: "
                        f"{order['tracking_status']}\n"
                        f"Refund amount: ₹{amount:,.2f}\n\n"
                        f"[{eligibility['citation']}]\n\n"
                        "Human approval is required before "
                        "cancelling the shipment and "
                        "processing the refund."
                    )

                return self.reply(
                    f"Order {order['order_id']} "
                    "is eligible for a refund.\n\n"
                    f"Product: {order['product']}\n"
                    f"Days since delivery: "
                    f"{eligibility['days_since_delivery']}\n"
                    f"Allowed refund window: "
                    f"{eligibility['allowed_days']} days\n"
                    f"Refund amount: ₹{amount:,.2f}\n\n"
                    f"[{eligibility['citation']}]\n\n"
                    "Human approval is required before "
                    "processing this refund."
                )

        if intent == "general":

            return self.reply(
                "Hello! I am OpsLedger, your customer "
                "support assistant. I can help with "
                "orders, policies and refund requests."
            )

        return self.reply(
            "I could not understand your request "
            "confidently. Please clarify your question."
        )


# Terminal testing interface

if __name__ == "__main__":

    agent = OpsLedgerAgent()

    print("Welcome to OpsLedger!")

    print("Available commands:")

    print("chaos on  - Enable Chaos Mode")

    print("chaos off - Disable Chaos Mode")

    print("trace     - Show execution trace")

    print("exit      - Exit application")

    while True:

        message = input("\nCustomer: ").strip()

        command = message.lower()

        if command == "exit":

            break

        if command == "chaos on":

            agent.set_chaos_mode(True)

            print("Chaos Mode enabled.")

            continue

        if command == "chaos off":

            agent.set_chaos_mode(False)

            print("Chaos Mode disabled.")

            continue

        if command == "trace":

            print("\nEXECUTION TRACE:")

            for event in agent.chaos.events:

                print(event)

            continue

        response = agent.process_message(message)

        print("\nOpsLedger:", response)

        pending = agent.memory.pending_approval

        if pending:

            print("\n--- HUMAN APPROVAL REQUIRED ---")

            print("Order ID:", pending["order_id"])

            print("Operation:", pending["operation"])

            print("Amount: ₹", pending["amount"])

            decision = input(
                "Approve request? (yes/no/later): "
            ).strip().lower()

            if decision in {"yes", "no"}:

                result = agent.handle_approval(
                    approved=(decision == "yes"),
                    approval_key=pending["idempotency_key"]
                )

                print("\nOpsLedger:", result)

            else:

                print("No action has been executed.")

        if agent.chaos.enabled:

            print("\n--- EXECUTION TRACE ---")

            for event in agent.chaos.events:

                print(event)
