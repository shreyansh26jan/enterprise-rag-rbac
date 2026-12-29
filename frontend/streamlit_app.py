import streamlit as st
from api_client import (
    login,
    query_rag,
    list_documents,
    assign_document_role,
    revoke_document_role,
    list_access_audit,
    APIError,
)
# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Enterprise Knowledge Assistant",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1200px;
    }

    .hero {
        padding: 2.5rem;
        border-radius: 18px;
        background: linear-gradient(120deg, #14213d, #263f67);
        color: white;
        margin-bottom: 1.5rem;
    }

    .hero h1 {
        color: white;
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
    }

    .hero p {
        color: #dbeafe;
        font-size: 1.1rem;
    }

    .persona {
        padding: 1.2rem;
        border: 1px solid rgba(128,128,128,0.3);
        border-radius: 12px;
        min-height: 190px;
    }

    .muted {
        color: #9ca3af;
    }

    </style>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------
# DEMO PERSONAS
# --------------------------------------------------

PERSONAS = {
    "Anjali": {
        "role": "HR Manager",
        "department": "Human Resources",
        "description": "Manages employee information, HR policies and workforce operations.",
        "access": "HR + Company-wide",
        "icon": "👩‍💼",
    },
    "Shreyansh": {
        "role": "Engineer",
        "department": "Engineering",
        "description": "Works with engineering standards, technical documentation and incident response.",
        "access": "Engineering + Company-wide",
        "icon": "👨‍💻",
    },
    "Raj": {
        "role": "Employee",
        "department": "General Workforce",
        "description": "Accesses shared company information without departmental document privileges.",
        "access": "Company-wide only",
        "icon": "👨‍💼",
    },
}

# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:
    st.title("🔐 Enterprise RAG")
    st.caption("Secure Internal Knowledge Assistant")

    page = st.radio(
    "Navigation",
    [
        "Overview",
        "How It Works",
        "Access Control",
        "Technology Stack",
        "Login to Demo",
        "Admin Login",
    ],
    key="page_nav",
)
    st.divider()

    st.caption("Recruiter Demonstration")
    st.caption("Version 0.1.0")

# --------------------------------------------------
# OVERVIEW PAGE
# --------------------------------------------------


if page == "Overview":

    # HERO
    st.markdown(
        """
        <div class="hero">
            <p style="font-size:0.8rem; letter-spacing:2px;">
                🔐 RECRUITER PRODUCT DEMONSTRATION
            </p>
            <h1>Enterprise Knowledge Assistant</h1>
            <p>
                Secure AI-powered knowledge retrieval
                with Role-Based Access Control.
            </p>
            <p>
                One knowledge base. Different access permissions.
                Reliable, source-grounded answers.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("The project at a glance")

    st.write(
        """
        An enterprise RAG application that allows employees to
        ask natural-language questions about internal company
        documents while ensuring that users can only retrieve
        information they are authorized to access.
        """
    )

    # PROJECT METRICS
    m1, m2, m3, m4 = st.columns(4)

    metrics = [
        ("21", "Documents"),
        ("140", "Embedded chunks"),
        ("3", "Source types"),
        ("3", "Demo personas"),
    ]

    for col, (value, label) in zip([m1, m2, m3, m4], metrics):
        with col:
            st.metric(label, value)

    st.caption(
        "Hosted demonstration dataset: TXT, PDF and Confluence documents. "
        "Dataset figures reflect the current deployment."
    )

    st.divider()

    # PROBLEM AND SOLUTION
    st.subheader("Why does this project exist?")

    left, right = st.columns(2)

    with left:
        st.markdown("### The challenge")
        st.write(
            """
            Organizations store information across policies,
            PDFs, technical documents and internal knowledge systems.

            Conventional AI chatbots can retrieve relevant information
            without necessarily enforcing employee-level permissions.
            This creates a risk of exposing confidential information.
            """
        )

    with right:
        st.markdown("### The solution")
        st.write(
            """
            This application combines Retrieval-Augmented Generation
            with document-level authorization.

            Before retrieved content reaches the language model,
            the backend applies the user's access permissions.
            Answers are accompanied by document citations.
            """
        )

    st.divider()

    # DEMO PERSONAS
    st.subheader("Meet the demonstration users")

    st.write(
        "Explore how the same knowledge assistant behaves differently "
        "depending on the authenticated employee's role."
    )

    cols = st.columns(3)

    for col, (name, persona) in zip(cols, PERSONAS.items()):
        with col:
            with st.container(border=True):
                st.markdown(f"### {persona['icon']} {name}")
                st.markdown(f"**{persona['role']}**")
                st.caption(persona["department"])
                st.write(persona["description"])
                st.divider()
                st.markdown("**Document access**")
                st.info(persona["access"])

    st.info(
        "These are fictional demonstration personas. "
        "Their permissions represent different organizational roles."
    )

    st.divider()

    # HOW THE DEMO WORKS
    st.subheader("What happens when someone asks a question?")

    stages = [
        ("🔑", "Authenticate", "Identify the user and role."),
        ("🛡️", "Authorize", "Filter documents by permissions."),
        ("🔎", "Retrieve", "Find relevant authorized content."),
        ("🤖", "Generate", "Produce a context-grounded answer."),
        ("📚", "Cite", "Show supporting document references."),
    ]

    stage_cols = st.columns(5)

    for col, (icon, title, description) in zip(stage_cols, stages):
        with col:
            with st.container(border=True):
                st.markdown(f"### {icon}")
                st.markdown(f"**{title}**")
                st.caption(description)

    st.divider()

    # CALL TO ACTION
    st.subheader("Ready to explore the assistant?")

    st.write(
        "Sign in using one of the demonstration accounts "
        "and explore role-specific knowledge retrieval."
    )

    def go_to_demo():
        st.session_state["page_nav"] = "Login to Demo"


    if st.button(
        "Try the live demo",
        type="primary",
        use_container_width=True,
        on_click=go_to_demo,
    ):
        pass

# --------------------------------------------------
# HOW IT WORKS
# --------------------------------------------------

elif page == "How It Works":

    st.title("How the Assistant Works")

    st.write(
        "The system combines retrieval-augmented generation "
        "with role-based document authorization."
    )

    steps = [
        (
            "01. Authentication",
            "The user authenticates through the API and receives a JWT."
        ),
        (
            "02. Permission filtering",
            "The backend identifies the user's role and restricts "
            "retrieval to authorized documents."
        ),
        (
            "03. Hybrid retrieval",
            "Vector similarity and keyword search identify relevant "
            "document chunks."
        ),
        (
            "04. Reranking",
            "A CrossEncoder reranker is available to improve the "
            "ordering of retrieved results."
        ),
        (
            "05. LLM generation",
            "The language model generates an answer using retrieved "
            "document context."
        ),
        (
            "06. Source citations",
            "The response includes references to the documents "
            "used to construct the answer."
        ),
    ]

    for title, description in steps:
        with st.container(border=True):
            st.markdown(f"### {title}")
            st.write(description)

    st.warning(
        "The hosted demonstration currently has reranking disabled "
        "to accommodate deployment resource constraints."
    )

# --------------------------------------------------
# ACCESS CONTROL
# --------------------------------------------------

elif page == "Access Control":

    st.title("Role-Based Document Access")

    st.write(
        "Each demo account represents a different employee role. "
        "Access restrictions are enforced by the backend, "
        "not by the frontend."
    )

    access_data = {
        "Document Collection": [
            "Company-wide",
            "HR",
            "Engineering",
            "Finance",
        ],
        "Anjali (HR Manager)": [
            "Allowed",
            "Allowed",
            "Restricted",
            "Restricted",
        ],
        "Shreyansh (Engineer)": [
            "Allowed",
            "Restricted",
            "Allowed",
            "Restricted",
        ],
        "Raj (Employee)": [
            "Allowed",
            "Restricted",
            "Restricted",
            "Restricted",
        ],
    }

    st.dataframe(
        access_data,
        use_container_width=True,
        hide_index=True,
    )

    st.caption(
        "Finance documents are admin-only in the current demonstration."
    )

    st.subheader("Why does this matter?")

    st.write(
        """
        A conventional RAG system may retrieve relevant information
        without considering whether the requesting employee should
        be allowed to see it.

        This project applies access restrictions before the
        retrieved context is passed to the language model.

        Unauthorized document content should therefore never
        enter the generation context.
        """
    )

# --------------------------------------------------
# TECHNOLOGY STACK
# --------------------------------------------------

elif page == "Technology Stack":

    st.title("Technology Stack")

    technologies = {
        "Backend": "Python, FastAPI",
        "Authentication": "JWT",
        "Database": "Supabase PostgreSQL",
        "Vector Search": "pgvector",
        "Retrieval": "Hybrid vector + keyword search",
        "Reranking": "Sentence Transformers CrossEncoder (optional)",
        "Embeddings": "Cloudflare Workers AI",
        "Language Model": "Cloudflare Workers AI",
        "PDF Processing": "pypdf",
        "Frontend": "Streamlit",
        "Backend Hosting": "Render",
        "Database Hosting": "Supabase",
    }

    for component, technology in technologies.items():
        col1, col2 = st.columns([1, 2])
        col1.markdown(f"**{component}**")
        col2.write(technology)

# --------------------------------------------------
# LOGIN PLACEHOLDER
# --------------------------------------------------


# --------------------------------------------------
# LOGIN AND AI ASSISTANT
# --------------------------------------------------

elif page == "Login to Demo":

    st.title("Enterprise Knowledge Assistant")

    # Initialize session state
    if "access_token" not in st.session_state:
        st.session_state.access_token = None

    if "logged_in_user" not in st.session_state:
        st.session_state.logged_in_user = None

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # ----------------------------------------------
    # LOGGED-IN EXPERIENCE
    # ----------------------------------------------

    if st.session_state.access_token:

        username = st.session_state.logged_in_user
        persona = PERSONAS[username.capitalize()]

        col1, col2 = st.columns([3, 1])

        with col1:
            st.success(
                f"Logged in as {username.capitalize()} — "
                f"{persona['role']}"
            )

        with col2:
            if st.button("Logout", use_container_width=True):

                st.session_state.access_token = None
                st.session_state.logged_in_user = None
                st.session_state.messages = []

                st.rerun()

        st.caption(
            f"Department: {persona['department']} | "
            f"Document access: {persona['access']}"
        )

        st.divider()

        st.subheader("Ask your company knowledge assistant")

        st.write(
            "Ask questions about company policies, "
            "engineering procedures and internal documentation."
        )

        # Suggested questions
        st.markdown("**Try asking:**")

        suggestions = {
            "Anjali": [
                "What are the employee leave policies?",
                "Explain the employee benefits.",
                "What is the recruitment and onboarding process?",
            ],
            "Shreyansh": [
                "Explain the engineering incident response procedure.",
                "What are the engineering development standards?",
                "Explain the release management process.",
            ],
            "Raj": [
                "What is the company-wide workplace conduct policy?",
                "What are the employee leave policies?",
                "What are the IT security basics?",
            ],
        }

        suggestion_cols = st.columns(3)

        for i, question in enumerate(suggestions[username.capitalize()]):
            with suggestion_cols[i]:
                if st.button(question, key=f"suggestion_{i}"):
                    st.session_state.pending_question = question
                    st.rerun()

        st.divider()

        # Display conversation history
        for message in st.session_state.messages:

            with st.chat_message(message["role"]):

                st.markdown(message["content"])

                if message.get("citations"):
                    with st.expander("View source citations"):

                        for citation in message["citations"]:
                            st.markdown(
                                f"**{citation.get('id', 'Source')} — "
                                f"{citation.get('document_name', 'Unknown document')}**"
                            )

                            st.caption(
                                f"Source: {citation.get('source', 'Unknown')} | "
                                f"Page: {citation.get('page_number') or 'N/A'} | "
                                f"Chunk: {citation.get('chunk_id', 'N/A')}"
                            )

        # Handle suggested or typed questions
        prompt = st.chat_input(
            "Ask a question about company knowledge..."
        )

        if "pending_question" in st.session_state:
            prompt = st.session_state.pop("pending_question")

        if prompt:

            st.session_state.messages.append(
                {
                    "role": "user",
                    "content": prompt,
                }
            )

            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):

                with st.spinner("Searching authorized documents..."):

                    try:

                        api_url = st.secrets["API_BASE_URL"]

                        result = query_rag(
                            base_url=api_url,
                            access_token=st.session_state.access_token,
                            question=prompt,
                            top_k=3,
                        )

                        answer = result.get(
                            "answer",
                            "The assistant returned no answer."
                        )

                        citations = result.get("citations", [])

                        st.markdown(answer)

                        if citations:

                            with st.expander("View source citations"):
                                for citation in citations:

                                    st.markdown(
                                        f"**{citation.get('id', 'Source')} — "
                                        f"{citation.get('document_name', 'Unknown document')}**"
                                    )

                                    st.caption(
                                        f"Source: {citation.get('source', 'Unknown')} | "
                                        f"Page: {citation.get('page_number') or 'N/A'} | "
                                        f"Chunk: {citation.get('chunk_id', 'N/A')}"
                                    )

                        st.session_state.messages.append(
                            {
                                "role": "assistant",
                                "content": answer,
                                "citations": citations,
                            }
                        )

                    except APIError as exc:

                        st.error(str(exc))

                        if "Session expired" in str(exc):
                            st.session_state.access_token = None
                            st.session_state.logged_in_user = None
                            st.session_state.messages = []

                    except Exception:
                        st.error(
                            "Something went wrong. Please try again."
                        )

            st.rerun()

    # ----------------------------------------------
    # LOGIN EXPERIENCE
    # ----------------------------------------------

    else:

        st.write(
            "Choose a demonstration account to explore "
            "role-specific knowledge retrieval."
        )

        
        selected_user = st.selectbox(
            "Select demonstration account",
            list(PERSONAS.keys()),
        )

        persona = PERSONAS[selected_user]

        with st.container(border=True):

            st.markdown(f"### {persona['icon']} {selected_user}")
            st.markdown(f"**{persona['role']}**")
            st.caption(persona["department"])
            st.write(persona["description"])

            st.info(f"Document access: {persona['access']}")

        password_secret_key = (
            f"DEMO_{selected_user.upper()}_PASSWORD"
        )

        default_password = st.secrets.get(
            password_secret_key,
            "",
        )

        with st.form("login_form"):

            demo_username = st.text_input(
                "Username",
                value=selected_user.lower(),
                key=f"demo_username_{selected_user}",
            )

            demo_password = st.text_input(
                "Password",
                value=default_password,
                type="password",
                key=f"demo_password_{selected_user}",
            )

            submitted = st.form_submit_button(
                "Login to Assistant",
                type="primary",
                use_container_width=True,
            )

        if submitted:

            if not demo_username.strip() or not demo_password:
                st.warning("Please enter both username and password.")

            else:

                try:
                    with st.spinner(
                        "Connecting to the demo backend... "
                        "The free-tier server may need 60–90 seconds to wake up."
                    ):

                        api_url = st.secrets["API_BASE_URL"]

                        response = login(
                            base_url=api_url,
                            username=demo_username.strip().lower(),
                            password=demo_password,
                        )

                    st.session_state.access_token = response["access_token"]

                    st.session_state.logged_in_user = (
                        demo_username.strip().lower()
                    )

                    st.session_state.messages = []

                    st.success("Login successful!")
                    st.rerun()

                except APIError as exc:
                    st.error(str(exc))

                except Exception:
                    st.error(
                        "Unable to complete login. "
                        "Check the backend configuration."
                    )



# --------------------------------------------------
# ADMIN LOGIN AND CONSOLE
# --------------------------------------------------

elif page == "Admin Login":

    if "admin_access_token" not in st.session_state:
        st.session_state.admin_access_token = None

    # ----------------------------------------------
    # AUTHENTICATED ADMIN CONSOLE
    # ----------------------------------------------

    if st.session_state.admin_access_token:

        st.title("Administrator Console")

        col1, col2 = st.columns([3, 1])

        with col1:
            st.success("Authenticated as Administrator")

        with col2:
            if st.button("Admin Logout", use_container_width=True):

                st.session_state.admin_access_token = None

                st.rerun()

        
        st.divider()

        st.subheader("Document and Access Management")

        api_url = st.secrets["API_BASE_URL"]
        token = st.session_state.admin_access_token

        # Fetch document inventory
        try:
            with st.spinner("Loading document inventory..."):
                inventory = list_documents(api_url, token)

            documents = inventory.get("documents", [])

            st.caption(
                f"Managing {inventory.get('total', len(documents))} documents"
            )

            # Dashboard metrics
            total = len(documents)
            source_counts = {}
            classification_counts = {}

            for document in documents:
                source = document.get("source", "Unknown")
                classification = document.get("classification", "Unknown")

                source_counts[source] = source_counts.get(source, 0) + 1
                classification_counts[classification] = (
                    classification_counts.get(classification, 0) + 1
                )

            m1, m2, m3, m4 = st.columns(4)

            m1.metric("Total Documents", total)
            m2.metric("TXT", source_counts.get("txt", 0))
            m3.metric("PDF", source_counts.get("pdf", 0))
            m4.metric("Confluence", source_counts.get("confluence", 0))

            st.divider()

            # Inventory filters
            st.subheader("Document Inventory")

            filter_col1, filter_col2 = st.columns(2)

            source_options = ["All"] + sorted(source_counts.keys())
            classification_options = (
                ["All"] + sorted(classification_counts.keys())
            )

            with filter_col1:
                selected_source = st.selectbox(
                    "Filter by source",
                    source_options,
                    key="admin_source_filter",
                )

            with filter_col2:
                selected_classification = st.selectbox(
                    "Filter by classification",
                    classification_options,
                    key="admin_classification_filter",
                )

            filtered_documents = [
                doc for doc in documents
                if (
                    selected_source == "All"
                    or doc.get("source") == selected_source
                )
                and (
                    selected_classification == "All"
                    or doc.get("classification") == selected_classification
                )
            ]

            display_data = []

            for doc in filtered_documents:
                display_data.append({
                    "ID": doc["id"],
                    "Document": doc["name"],
                    "Source": doc["source"],
                    "Classification": doc["classification"],
                    "Assigned Roles": ", ".join(doc.get("roles", [])) or "None",
                    "Source ID": doc.get("source_id") or "—",
                })

            st.dataframe(
                display_data,
                use_container_width=True,
                hide_index=True,
            )

            st.caption(
                f"Showing {len(filtered_documents)} of {total} documents."
            )

            st.divider()

            # Document role management
            st.subheader("Manage Document Permissions")

            if not documents:
                st.warning("No documents are available.")
            else:
                document_lookup = {
                    f"{doc['id']} — {doc['name']}": doc
                    for doc in documents
                }

                selected_document_label = st.selectbox(
                    "Select a document",
                    list(document_lookup.keys()),
                    key="admin_selected_document",
                )

                selected_document = document_lookup[
                    selected_document_label
                ]

                st.markdown(
                    f"**Classification:** "
                    f"{selected_document['classification']}"
                )

                current_roles = selected_document.get("roles", [])

                st.markdown("**Currently assigned roles**")

                if current_roles:
                    st.write(", ".join(current_roles))
                else:
                    st.warning("No roles are currently assigned.")

                available_roles = [
                    "admin",
                    "employee",
                    "engineer",
                    "hr_manager",
                ]

                role_to_manage = st.selectbox(
                    "Select role",
                    available_roles,
                    key="admin_role_to_manage",
                )

                action_col1, action_col2 = st.columns(2)

                with action_col1:
                    if st.button(
                        "Grant Access",
                        type="primary",
                        use_container_width=True,
                        disabled=role_to_manage in current_roles,
                    ):
                        try:
                            result = assign_document_role(
                                base_url=api_url,
                                access_token=token,
                                document_id=selected_document["id"],
                                role_name=role_to_manage,
                            )

                            st.success(
                                f"Access granted to {role_to_manage}."
                            )
                            st.rerun()

                        except APIError as exc:
                            st.error(str(exc))

                with action_col2:
                    if st.button(
                        "Revoke Access",
                        use_container_width=True,
                        disabled=role_to_manage not in current_roles,
                    ):
                        try:
                            result = revoke_document_role(
                                base_url=api_url,
                                access_token=token,
                                document_id=selected_document["id"],
                                role_name=role_to_manage,
                            )

                            st.success(
                                f"Access revoked from {role_to_manage}."
                            )
                            st.rerun()

                        except APIError as exc:
                            st.error(str(exc))

            st.divider()
                        # ----------------------------------------------
            # DOCUMENT ACCESS AUDIT TRAIL
            # ----------------------------------------------

            st.subheader("Document Access Audit Trail")

            st.write(
                "History of successful document-role access changes."
            )

            audit_col1, audit_col2 = st.columns([1, 3])

            with audit_col1:
                audit_limit = st.selectbox(
                    "Events to display",
                    [10, 25, 50, 100],
                    index=2,
                    key="admin_audit_limit",
                )

            with audit_col2:
                st.write("")
                st.write("")
                refresh_audit = st.button(
                    "Refresh Audit History",
                    use_container_width=True,
                )

            try:
                audit_data = list_access_audit(
                    base_url=api_url,
                    access_token=token,
                    limit=audit_limit,
                    offset=0,
                )

                audit_events = audit_data.get("events", [])

                st.metric(
                    "Total Access Change Events",
                    audit_data.get("total", 0),
                )

                if audit_events:
                    audit_rows = [
                        {
                            "Action": event["action"],
                            "Administrator": event["actor_username"],
                            "Document": event["document_name"],
                            "Document ID": event["document_id"],
                            "Role": event["role_name"],
                            "Timestamp (UTC)": event["created_at"],
                        }
                        for event in audit_events
                    ]

                    st.dataframe(
                        audit_rows,
                        use_container_width=True,
                        hide_index=True,
                    )
                else:
                    st.info("No document access changes have been recorded.")

            except APIError as exc:
                st.error(str(exc))
                if "session expired" in str(exc).lower():
                    st.session_state.admin_access_token = None
                    st.rerun()
                    
            st.caption(
                "Changes are applied through the authenticated backend API. "
                "Document access is enforced server-side."
            )

        except APIError as exc:
            st.error(str(exc))

            if "session expired" in str(exc).lower():
                st.session_state.admin_access_token = None
                st.rerun()

    # ----------------------------------------------
    # ADMIN LOGIN FORM
    # ----------------------------------------------

    else:

        st.title("Administrator Login")

        st.write(
            "Enter your administrator credentials to access "
            "the document management console."
        )

        with st.container(border=True):

            st.markdown("### Secure Administrator Access")

            with st.form("admin_login_form"):

                admin_username = st.text_input(
                    "Admin username",
                    placeholder="Enter admin username",
                )

                admin_password = st.text_input(
                    "Admin password",
                    type="password",
                    placeholder="Enter admin password",
                )

                admin_submitted = st.form_submit_button(
                    "Login as Administrator",
                    type="primary",
                    use_container_width=True,
                )

            if admin_submitted:

                if not admin_username.strip() or not admin_password:
                    st.warning(
                        "Please enter both admin username and password."
                    )

                else:

                    try:

                        with st.spinner(
                            "Connecting to the admin authentication service... "
                            "The free-tier backend may need 60–90 seconds to wake up. "
                            "Automatic retries are enabled."
                        ):
                            api_url = st.secrets["API_BASE_URL"]

                            response = login(
                                base_url=api_url,
                                username=admin_username.strip().lower(),
                                password=admin_password,
                            )

                        st.session_state.admin_access_token = (
                            response["access_token"]
                        )

                        st.rerun()

                    except APIError as exc:
                        st.error(str(exc))

                    except Exception:
                        st.error(
                            "Unable to complete admin login. "
                            "Check the backend configuration."
                        )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Enterprise RAG with RBAC | Recruiter Demonstration | "
    "Fictional company data | Version 0.1.0"
)
