# ⚡ CSP Renewal Agent

## Overview

The **CSP Renewal Agent** is an AI-powered dashboard and orchestration system designed to manage Microsoft Cloud Solution Provider (CSP) subscription renewals. It proactively identifies subscriptions nearing their commitment end dates, evaluates customer engagement features, predicts competitive dynamics, and recommends optimal, profitable pricing offers. It also auto-generates customized renewal emails for account managers to review, edit, and send.

The application leverages an intelligent **Offer Engine**, a **Profitability Checker**, and an **Email Generator** to streamline the renewal process, helping to maximize customer retention while protecting margins.

---

## Key Features

- **Automated Renewal Tracking:** Automatically parses Partner Center and CRM data to identify which subscriptions are due for renewal within a customizable timeframe.
- **AI-Powered Pricing Engine:** Calculates recommended discounts based on predicted competitor behavior, internal margin constraints, and historical customer behavior (tenure, engagement scores).
- **Machine Learning Models:** Employs trained competitor prediction models (`.pkl`) for specific products (e.g., Azure VM, Office 365 Business Premium, Office 365 E3) to simulate market dynamics.
- **Profitability Guardlines:** Ensures proposed offers do not fall below minimum acceptable margins.
- **Smart Email Generation:** Drafts personalized renewal emails outlining proposed pricing, valid through the commitment end date.
- **Interactive UI (Streamlit):** Provides a clean, premium dashboard for account managers to review AI rationales, tweak generated emails, and approve them with a single click.

---

## Project Architecture

The system is broken down into modular components, separating the Streamlit UI from the core algorithmic engine:

```text
My_Agent/
├── app.py                             # Main Streamlit Dashboard Application
├── Architecturer Diagram.docx         # High-level architecture and system design 
├── Documentation.docx                 # Detailed project requirements and specifications
├── csp-renewal-agent/                 # Core Engine modules
│   └── src/
│       ├── offer_engine.py            # AI algorithm for pricing & offer generation
│       ├── profitability.py           # Evaluates margin limits and discount caps
│       ├── competitor.py              # Rule-based/ML predictor for competitor actions
│       ├── email_generator.py         # Constructs and formats the renewal emails
│       ├── models/                    # Pre-trained ML competitor models (.pkl) & plots
│       ├── orchestration/             # Automated background processes (e.g., daily checks)
│       └── utils/                     # Shared utilities (config, credentials, logging)
├── src/                               # Agent-specific wrappers & overrides
│   └── data/
│       └── file_loader.py             # Logic for parsing CSV data sources
├── data/                              # Data ingestion sources
│   └── raw/
│       ├── partner_center_subscriptions.csv   # CSP subscriptions data
│       ├── crm_customer_features.csv          # CRM engagement metrics
│       └── price_list.csv                     # Current list prices
└── output/                            # Output directory for saved results
    └── emails/
        └── approved/                  # Approved emails ready to be dispatched
```

---

## Prerequisites

- **Python:** 3.8+
- Recommended to use a virtual environment (`.venv`).

---

## Installation

1. **Clone or Navigate to the Repository:**
   ```bash
   cd My_Agent
   ```

2. **Create and Activate a Virtual Environment:**
   ```bash
   # Windows
   python -m venv .venv
   .\.venv\Scripts\activate

   # macOS / Linux
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Dependencies:**
   Ensure you have installed all required libraries. If you have a `requirements.txt`, run:
   ```bash
   pip install -r requirements.txt
   ```
   *(Common core dependencies include: `streamlit`, `pandas`, `numpy`, `scikit-learn`)*

---

## Usage

### Running the Dashboard

Launch the interactive dashboard to review and approve renewal offers manually:

```bash
streamlit run app.py
```

1. **Configure Parameters:** Use the sidebar to adjust the **Days to Renewal** slider. Only subscriptions ending within this timeframe will be shown.
2. **Review Offers:** Evaluate the AI's proposed discount, estimated margin, and win probability rationale.
3. **Approve Emails:** Edit the pre-drafted renewal emails directly in the UI. Click **✅ Approve & Save Email** to save the final text to the `output/emails/approved/` directory.

### Automated Orchestration

If you want to run the core engine in a headless or scheduled mode (e.g., as a cron job), use the daily renewal check script:

```bash
python csp-renewal-agent/src/orchestration/daily_renewal_check.py
```

---

## How It Works (Under the Hood)

1. **Data Ingestion:** The `PartnerCenterFileLoader` and `CRMFileLoader` map raw CSV data into a normalized format.
2. **Feature Extraction:** Customer tenure, engagement scores, and previous renewal history are gathered.
3. **Competitor Prediction:** Pre-trained ML models (`.pkl`) within `src/models/` map product offerings (O365, Azure VM) to potential market-discounted prices.
4. **Offer Generation:** 
   - The `OfferEngine` compares list prices and incentives (like rebates or partner discounts).
   - The `ProfitabilityChecker` establishes a price floor.
   - The engine recommends an `our_price` that maximizes retention probability while staying within profitability limits.
5. **Email Drafting:** The `EmailGenerator` combines the offer, customer details, and dates to draft a highly personalized text message.

---

## Documentation

For a deeper dive into the system design, please refer to the documents located in the root of the repository:
- **`Documentation.docx`**: Comprehensive specifications and details of the agent requirements.
- **`Architecturer Diagram.docx`**: Visual mappings of component integrations.

---

## Future Enhancements
- **Dynamic Email Integration**: Automatically send approved emails via an SMTP server or Microsoft Graph API instead of saving to a local disk.
- **Cloud Database Integration**: Transition from local CSV data sources to direct API integrations (e.g., Salesforce, Dynamics 365, Partner Center API, or Azure SQL).
- **CI/CD & Dockerization**: Fully containerize the application for easier deployment on cloud platforms like Azure Container Apps.

---

## Disclaimer

*This application is currently actively in development as a Minimum Viable Product (MVP). Simulated data and pricing rules are being optimized.*
