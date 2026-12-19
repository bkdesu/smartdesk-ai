import streamlit as st
import uuid
from smartdesk.service import process_message


st.set_page_config(
    page_title="SmartDesk AI",
    page_icon="🤖",
    layout="wide"
)

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_approval" not in st.session_state:
    st.session_state.pending_approval = False

st.title("🤖 SmartDesk AI")

st.caption("Your intelligent employee support assistant")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

def recover_workflow(result: dict):
    if result.get("reset_required"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.pending_approval = False

user_input = st.chat_input(
    "How can I help you today?",
    disabled=st.session_state.get("pending_approval", False)
)
if user_input:
    st.session_state.messages.append({
        "role": "user",
        "content": user_input
    })

    with st.chat_message("user"):
        st.markdown(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            result = process_message(
                user_input,
                st.session_state.thread_id
            )
            recover_workflow(result)

            interrupts = result.get("__interrupt__", [])

            if interrupts:
                interrupt_value = interrupts[0].value

                if isinstance(interrupt_value, str):
                    response = interrupt_value
                    st.session_state.pending_approval = False
                else:
                    response = (
                      f"**{interrupt_value['message']}**\n\n"
                      f"**Summary:** {interrupt_value['summary']}\n\n"
                      f"**Description:** {interrupt_value['description']}\n\n"
                      f"**Category:** {interrupt_value['category']}\n\n"
                      f"**Priority:** {interrupt_value['priority']}\n\n"
                      f"**Employee Email:** {interrupt_value['employee_email']}"
                    )

                    st.session_state.pending_approval = True
            else:
                response = result["messages"][-1].content
                st.session_state.pending_approval = False

        st.markdown(response)

    st.session_state.messages.append({
        "role": "assistant",
        "content": response
    })
    if st.session_state.pending_approval:
      st.rerun()

if st.session_state.pending_approval:

    with st.container(horizontal=True, gap="small"):
        approve = st.button("✅ Approve", type="primary")
        reject = st.button("❌ Reject")

    if approve or reject:
        with st.spinner("Processing..."):
            result = process_message(
                approve,
                st.session_state.thread_id
            )
            recover_workflow(result)

        response = result["messages"][-1].content

        st.session_state.messages.append({
            "role": "assistant",
            "content": response
        })

        st.session_state.pending_approval = False

        st.rerun()