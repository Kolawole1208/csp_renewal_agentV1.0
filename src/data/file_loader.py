import pandas as pd
import logging
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

class PartnerCenterFileLoader:
    """
    Loads subscription data from a CSV file exported from Partner Center.
    Expected columns:
        customer_id, customer_name, subscription_id, offer_id, offer_name,
        commitment_end_date, status, quantity, billing_cycle
    """

    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self.df = None

    def load(self):
        logger.info(f"Loading Partner Center data from {self.file_path}")
        self.df = pd.read_csv(self.file_path, parse_dates=['commitment_end_date'])
        # Basic validation
        required_cols = ['customer_id', 'customer_name', 'offer_id', 'commitment_end_date']
        for col in required_cols:
            if col not in self.df.columns:
                raise ValueError(f"Missing required column: {col}")
        # Filter active subscriptions only (if status column exists)
        if 'status' in self.df.columns:
            self.df = self.df[self.df['status'].str.lower() == 'active']
        logger.info(f"Loaded {len(self.df)} active subscriptions")
        return self.df

    def get_subscriptions_due_for_renewal(self, days_ahead=60):
        """Return DataFrame of subscriptions ending within next `days_ahead` days."""
        if self.df is None:
            self.load()
        cutoff = datetime.now() + pd.Timedelta(days=days_ahead)
        due = self.df[self.df['commitment_end_date'] <= cutoff].copy()
        due['days_to_renewal'] = (due['commitment_end_date'] - datetime.now()).dt.days
        logger.info(f"Found {len(due)} subscriptions due for renewal in next {days_ahead} days")
        return due


class CRMFileLoader:
    """
    Loads customer features from a CRM export CSV.
    Expected columns:
        customer_id, tenure_months, engagement_score, previous_renewals
    """

    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self.df = None

    def load(self):
        logger.info(f"Loading CRM data from {self.file_path}")
        self.df = pd.read_csv(self.file_path)
        required_cols = ['customer_id', 'tenure_months', 'engagement_score', 'previous_renewals']
        for col in required_cols:
            if col not in self.df.columns:
                raise ValueError(f"Missing required column: {col}")
        logger.info(f"Loaded {len(self.df)} customers from CRM")
        return self.df

    def get_customer_features(self, customer_id):
        """Return features dict for a specific customer."""
        if self.df is None:
            self.load()
        row = self.df[self.df['customer_id'] == customer_id]
        if row.empty:
            return None
        return {
            'tenure_months': row.iloc[0]['tenure_months'],
            'engagement_score': row.iloc[0]['engagement_score'],
            'previous_renewals': row.iloc[0]['previous_renewals']
        }


class PriceListLoader:
    """
    Loads offer-to-list-price mapping from a CSV.
    Expected columns: offer_id, list_price
    """

    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self.price_map = {}

    def load(self):
        logger.info(f"Loading price list from {self.file_path}")
        df = pd.read_csv(self.file_path)
        required_cols = ['offer_id', 'list_price']
        for col in required_cols:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")
        self.price_map = dict(zip(df['offer_id'], df['list_price']))
        logger.info(f"Loaded {len(self.price_map)} price mappings")
        return self.price_map

    def get_list_price(self, offer_id):
        return self.price_map.get(offer_id)
