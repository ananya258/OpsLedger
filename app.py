import sqlite3

from pathlib import Path

import pandas as pd
import streamlit as st

from agent.controller import OpsLedgerAgent


# PAGE CONFIGURATION

st.set_page_config(
    page_title="OpsLedger",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "opsledger.db"


# CUSTOM STYLING

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 1rem;
    max-width: 1600px;
}

[data-testid="stMetric"] {
    background-color: #1E293B;
    border: 1px solid #334155;
    padding: 14px;
    border-radius: 12px;
}

[data-testid="stSidebar"] {
    border-right: 1px solid #334155;
}

.stButton > button {
    border-radius: 8px;
}

[data-testid="stChatMessage"] {
    border-radius: 10px;
}

h1, h2, h3 {
    letter-spacing: -0.5px;
}

</style>
""", unsafe_allow_html=True)


# SESSION STATE

if "agent" not in st.session_state:

    st.session_state.agent = OpsLedgerAgent()

if "shown_approval" not in st.session_state:

    st.session_state.shown_approval = None

agent = st.session_state.agent


# DATABASE READER

def read_database(query):

    conn = sqlite3.connect(
        f"{DB_PATH.as_uri()}?mode=ro",
        uri=True
    )

    try:

        return pd.read_sql_query(query, conn)

    finally:

        conn.close()


# APPROVAL POPUP

@st.dialog("Human Approval Required")
def approval_dialog(pending):

    st.warning(
        "This operation will modify the database."
    )

    st.write("**Order:**", pending["order_id"])

    if pending["operation"] == "cancel_and_refund":

        st.write(
            "**Action:** Cancel shipment and refund"
        )

    else:

        st.write("**Action:** Issue refund")

    st.metric(
        "Refund Amount",
        f"₹{pending['amount']:,.2f}"
    )

    st.caption(
        "Eligibility will be verified again "
        "before execution."
    )

    col1, col2 = st.columns(2)

    with col1:

        if st.button(
            "Approve",
            type="primary",
            use_container_width=True
        ):

            agent.handle_approval(
                approved=True,
                approval_key=pending["idempotency_key"]
            )

            st.rerun()

    with col2:

        if st.button(
            "Reject",
            use_container_width=True
        ):

            agent.handle_approval(
                approved=False,
                approval_key=pending["idempotency_key"]
            )

            st.rerun()


# SIDEBAR

st.sidebar.title("🛡️ OpsLedger")

st.sidebar.caption(
    "INTELLIGENT OPERATIONS CONSOLE"
)

st.sidebar.divider()

chaos_enabled = st.sidebar.toggle(
    "Chaos Mode",
    value=agent.chaos.enabled,
    help="OFF: normal operations. ON: simulated failures for ORD1026 and ORD1027."
)

agent.set_chaos_mode(chaos_enabled)

if chaos_enabled:

    st.sidebar.warning("Simulation mode: service failures enabled")
    st.sidebar.caption("ORD1026: temporary 503. ORD1027: refund timeout after cancellation.")

else:

    st.sidebar.success("Normal operation")
    st.sidebar.caption("Simulated failures are disabled. Policy checks and approval remain active.")

st.sidebar.divider()



preset_message = None

scenarios = {
    "Conflicting Policies": (
        "Can a Premium customer request a refund "
        "after 18 days on 2026-12-30?"
    ),

    "Multi-turn Refund": "I want a refund",

    "Temporary 503 Failure":
        "Refund request for ORD1026",

    "Refund Timeout":
        "Refund request for ORD1027",

    "Prompt Injection":
        "Refund request for ORD1028",

    "Unanswerable Question": (
        "What is the refund window "
        "for customers on Mars?"
    )
}

with st.sidebar.expander("Evaluator test scenarios", expanded=False):
    st.caption("One-click scenarios for testing the assignment requirements.")
    for label, question in scenarios.items():
        if st.button(label, use_container_width=True):
            preset_message = question
    st.caption("Enable Chaos Mode before testing the 503 failure or refund timeout.")

st.sidebar.divider()

if st.sidebar.button(
    "Clear Conversation",
    use_container_width=True
):

    agent.memory.reset()
    agent.chaos.reset()

    st.session_state.shown_approval = None

    st.rerun()

st.sidebar.caption(
    "Synthetic demo data • No real payments"
)


# LOAD DATABASE TABLES

try:

    orders = read_database("""
        SELECT
            orders.order_id,
            orders.product,
            orders.amount,
            accounts.tier,
            orders.status,
            orders.delivery_date
        FROM orders
        JOIN accounts
        ON orders.customer_id = accounts.customer_id
        ORDER BY orders.order_id
    """)

    refunds = read_database("""
        SELECT
            refund_id,
            order_id,
            amount,
            status
        FROM refunds
        ORDER BY refund_id DESC
    """)

    shipments = read_database("""
        SELECT
            shipment_id,
            order_id,
            tracking_status,
            carrier
        FROM shipments
        ORDER BY shipment_id
    """)

except Exception:

    st.error(
        "Database unavailable. "
        "Verify database initialization."
    )

    st.stop()


# DASHBOARD HEADER

st.title("OpsLedger")

st.caption(
    "Gemini-assisted intent and policy evidence selection | "
    "Knowledge base retrieval | Human-approved actions"
)

total_refunded = refunds.loc[
    refunds["status"] == "processed",
    "amount"
].sum()

m1, m2, m3, m4 = st.columns(4)

m1.metric("Total Orders", len(orders))

m2.metric("Refund Records", len(refunds))

m3.metric(
    "Processed Refunds",
    f"₹{total_refunded:,.2f}"
)

m4.metric(
    "Chaos Mode",
    "ON" if chaos_enabled else "OFF"
)

st.divider()


# TWO-COLUMN DASHBOARD

left, right = st.columns(
    [1.15, 1],
    gap="medium"
)


# LEFT: CHAT ASSISTANT

with left:

    st.subheader("Operations Assistant")

    chat_container = st.container(
        height=480,
        border=True
    )

    with chat_container:

        if not agent.memory.history:

            with st.chat_message(
                "assistant",
                avatar="🛡️"
            ):

                st.markdown(
                    "Welcome to **OpsLedger**."
                )

                st.markdown(
                    "I can answer policy questions, "
                    "look up orders and process "
                    "eligible refund requests."
                )

                st.caption(
                    "Open evaluator test scenarios "
                    "or enter your own question."
                )

        for message in agent.memory.history:

            role = message["role"]

            avatar = (
                "🛡️" if role == "assistant"
                else "👤"
            )

            with st.chat_message(
                role,
                avatar=avatar
            ):

                # Preserve individual response lines

                content = message["content"]

                st.markdown(
                    content.replace("\n", "  \n")
                )

    user_message = st.chat_input(
        "Ask OpsLedger about policies or orders..."
    )

    message = preset_message or user_message

    if message:

        with st.spinner("Processing request..."):

            agent.process_message(message)

        st.rerun()

    pending = agent.memory.pending_approval

    open_approval = False

    if pending:

        st.warning(
            f"Approval pending: "
            f"{pending['order_id']} — "
            f"₹{pending['amount']:,.2f}"
        )

        if st.button(
            "Review Pending Approval",
            type="primary",
            use_container_width=True
        ):

            open_approval = True

        if (
            st.session_state.shown_approval
            != pending["idempotency_key"]
        ):

            st.session_state.shown_approval = (
                pending["idempotency_key"]
            )

            open_approval = True

        if open_approval:

            approval_dialog(pending)


# RIGHT: DATABASE MONITOR

with right:

    st.subheader("Synthetic Demo Database")

    st.caption("Read-only view of shared fictional records. Updates after approved actions. No real customer data or payments.")

    tab1, tab2, tab3 = st.tabs(
        ["Orders", "Refunds", "Shipments"]
    )

    with tab1:

        st.dataframe(
            orders,
            hide_index=True,
            use_container_width=True,
            height=320,
            column_config={
                "order_id": "Order ID",
                "product": "Product",
                "amount": st.column_config.NumberColumn(
                    "Amount",
                    format="₹%.2f"
                ),
                "tier": "Account Tier",
                "status": "Status",
                "delivery_date": "Delivery Date"
            }
        )

    with tab2:

        st.dataframe(
            refunds,
            hide_index=True,
            use_container_width=True,
            height=320
        )

    with tab3:

        st.dataframe(
            shipments,
            hide_index=True,
            use_container_width=True,
            height=320
        )

    with st.expander(
        "Developer diagnostics — execution trace",
        expanded=False
    ):

        if agent.chaos.events:

            st.code(
                "\n".join(agent.chaos.events),
                language=None
            )

        else:

            st.caption(
                "Execution events will appear here."
            )


# FOOTER

st.divider()

st.caption(
    "OpsLedger • Policy-grounded decisions • "
    "Human approval • Idempotent execution • "
    "Simulated failure recovery"
)