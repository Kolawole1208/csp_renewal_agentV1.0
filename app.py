import sys
import os
from pathlib import Path

# Add csp-renewal-agent to sys.path so we can import from its src module, overriding the local src if needed.
csp_path = os.path.abspath(os.path.join(os.path.dirname(__file__), 'csp-renewal-agent'))
if csp_path not in sys.path:
    # Insert at the beginning so it takes precedence over the root src directory
    sys.path.insert(0, csp_path)

import streamlit as st
import pandas as pd
import logging
from datetime import datetime

from src.data.file_loader import PartnerCenterFileLoader, CRMFileLoader, PriceListLoader
from src.profitability import ProfitabilityChecker
from src.competitor import create_competitor_predictor
from src.offer_engine import OfferEngine
from src.email_generator import EmailGenerator

st.set_page_config(page_title="CSP Renewal Agent", page_icon="⚡", layout="wide")

# Custom CSS for a premium look
st.markdown("""
<style>
    /* Main background */
    .stApp {
        background-color: #0E1117;
        color: #FAFAFA;
    }
    
    /* Expander style */
    .streamlit-expanderHeader {
        font-size: 1.1rem;
        font-weight: 600;
        background-color: #1E232E;
        border-radius: 8px;
    }
    
    /* Metrics */
    div[data-testid="stMetricValue"] {
        font-size: 2rem;
        color: #00A63E; /* Green tint for values */
    }
    
    /* Headers */
    h1, h2, h3 {
        color: #E2E8F0;
        font-weight: 700;
    }
    
    /* Info box */
    .stAlert {
        border-radius: 8px;
        border: 1px solid #2D3748;
    }
    
    /* Button */
    .stButton > button {
        background-color: #2B6CB0;
        color: white;
        border-radius: 6px;
        border: none;
        padding: 0.5rem 1rem;
        transition: all 0.2s ease;
    }
    .stButton > button:hover {
        background-color: #2C5282;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
    }
</style>
""", unsafe_allow_html=True)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constants pointing to the root data dir
DATA_DIR = Path(os.path.dirname(__file__)) / "data" / "raw"
OUTPUT_DIR = Path(os.path.dirname(__file__)) / "output" / "emails" / "approved"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

PARTNER_DISCOUNT = 0.20
INCENTIVES = {'rebate': 0.05}

@st.cache_resource
def load_models_and_engines():
    """Load the ML models and core engines once to save time."""
    checker = ProfitabilityChecker()
    # Force rule-based predictor to avoid FileNotFoundError with missing ML models
    predictor = create_competitor_predictor(predictor_type='rule')
    engine = OfferEngine(checker, predictor)
    email_gen = EmailGenerator()
    return engine, email_gen

@st.cache_data
def load_data():
    """Load CSV data from the file system."""
    pc_loader = PartnerCenterFileLoader(DATA_DIR / "partner_center_subscriptions.csv")
    crm_loader = CRMFileLoader(DATA_DIR / "crm_customer_features.csv")
    price_loader = PriceListLoader(DATA_DIR / "price_list.csv")

    try:
        pc_loader.load()
        crm_loader.load()
        price_loader.load()
    except Exception as e:
        st.error(f"Error loading data files: {e}")
        return None, None, None

    return pc_loader, crm_loader, price_loader

def main():
    st.title("⚡ CSP Renewal Agent Dashboard")
    st.markdown("### AI-Powered Subscription Renewal Management")
    st.markdown("Review AI-generated renewal offers and draft emails before sending them to customers.")

    # Load components
    engine, email_gen = load_models_and_engines()
    pc_loader, crm_loader, price_loader = load_data()

    if not pc_loader:
        st.warning("Failed to load necessary data sources. Please check the `data/raw` folder.")
        st.stop()

    # Sidebar
    st.sidebar.title("Configuration")
    days_ahead = st.sidebar.slider("Days to Renewal", min_value=15, max_value=90, value=60)
    
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Agent Status")
    st.sidebar.success("Models Loaded")
    st.sidebar.success("Data Connected")

    # Get subscriptions due in next N days
    due_subs_df = pc_loader.get_subscriptions_due_for_renewal(days_ahead=days_ahead)
    
    st.sidebar.metric("Subscriptions Due", len(due_subs_df))

    if due_subs_df.empty:
        st.info(f"No subscriptions due for renewal within the next {days_ahead} days.")
        st.stop()

    # Process and display each subscription
    for index, sub in due_subs_df.iterrows():
        customer_id = sub['customer_id']
        customer_name = sub['customer_name']
        product_id = sub['offer_id']
        product_name = sub.get('offer_name', 'Unknown')
        renewal_date = sub['commitment_end_date']
        days_to = sub['days_to_renewal']

        list_price = price_loader.get_list_price(product_id)
        if list_price is None:
            st.warning(f"No list price found for **{product_name}** ({product_id}). Skipping.")
            continue

        cust_features = crm_loader.get_customer_features(customer_id) or {
            'tenure_months': 0, 'engagement_score': 0.5, 'previous_renewals': 0
        }

        # Generate the offer
        offer = engine.generate_offer(
            customer_id=customer_id,
            product_id=product_id,
            list_price=list_price,
            partner_discount=PARTNER_DISCOUNT,
            incentives=INCENTIVES,
            days_to_renewal=days_to,
            customer_features=cust_features
        )

        if not offer.get('discount'):
            st.error(f"Could not generate an offer for {customer_name}: {offer.get('message', 'Unknown Error')}")
            continue

        # Generate Email
        email_body = email_gen.generate_email(
            customer_name=customer_name,
            product_name=product_name,
            renewal_date=renewal_date.strftime('%Y-%m-%d') if hasattr(renewal_date, 'strftime') else renewal_date,
            list_price=list_price,
            our_price=offer['our_price'],
            discount_percent=offer['discount']
        )

        filename_to_save = OUTPUT_DIR / f"{customer_id}_{product_id}_renewal_email.txt"
        is_approved = filename_to_save.exists()

        # UI Element per customer
        with st.expander(f"📦 {customer_name} — {product_name} (Renewing in {days_to} days)", expanded=not is_approved):
            col1, col2 = st.columns([1, 1.5], gap="large")

            with col1:
                st.markdown("#### 💰 Pricing Details")
                st.write(f"**List Price:** ${list_price:.2f}")
                st.write(f"**Offered Price:** ${offer['our_price']:.2f}")
                
                # Show metric
                st.metric(label="AI Proposed Discount", value=f"{offer['discount'] * 100:.1f}%")

                st.markdown("---")
                st.markdown("#### 🧠 AI Rationale")
                st.info(offer.get('message', 'AI determined this is the optimal discount to balance competitiveness and profitability.'))
                
                if offer.get('details'):
                    st.write(f"**Win Probability:** {offer['details'].get('win_probability', 0):.2f}")
                    st.write(f"**Estimated Margin:** ${offer['details'].get('margin', 0):.2f}")

            with col2:
                st.markdown("#### ✉️ Draft Email")
                edited_email = st.text_area("Edit Email Before Sending:", value=email_body, height=300, key=f"email_{index}")

                button_label = "✅ Approved & Saved" if is_approved else "Approve & Save Email"
                if st.button(button_label, disabled=is_approved, key=f"btn_{index}", use_container_width=True):
                    email_gen.save_email(edited_email, filename_to_save)
                    st.success(f"Email successfully saved to `{filename_to_save.relative_to(os.path.dirname(__file__))}`")
                    st.rerun()


if __name__ == "__main__":
    main()
