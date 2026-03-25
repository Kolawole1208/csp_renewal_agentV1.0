import logging
from pathlib import Path
from src.data.file_loader import PartnerCenterFileLoader, CRMFileLoader, PriceListLoader
from src.profitability import ProfitabilityChecker
from src.competitor import create_competitor_predictor
from src.offer_engine import OfferEngine
from src.email_generator import EmailGenerator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    logger.info("Starting daily renewal check with file-based data")

    # File paths – adjust to your actual file locations
    partner_center_file = "data/raw/partner_center_subscriptions.csv"
    crm_file = "data/raw/crm_customer_features.csv"
    price_list_file = "data/raw/price_list.csv"

    # Initialize loaders
    pc_loader = PartnerCenterFileLoader(partner_center_file)
    crm_loader = CRMFileLoader(crm_file)
    price_loader = PriceListLoader(price_list_file)

    # Load data
    pc_loader.load()
    crm_loader.load()
    price_loader.load()

    # Get subscriptions due in next 60 days
    due_subs_df = pc_loader.get_subscriptions_due_for_renewal(days_ahead=60)

    # Initialize core components
    checker = ProfitabilityChecker()
    predictor = create_competitor_predictor()
    engine = OfferEngine(checker, predictor)
    email_gen = EmailGenerator()

    # Partner discount (you may have a fixed discount or per-product)
    partner_discount = 0.20  # placeholder – adjust as needed

    for _, sub in due_subs_df.iterrows():
        customer_id = sub['customer_id']
        customer_name = sub['customer_name']
        product_id = sub['offer_id']
        product_name = sub.get('offer_name', 'Unknown')
        renewal_date = sub['commitment_end_date']
        days_to = sub['days_to_renewal']

        logger.info(f"Processing {customer_name} - {product_name}")

        # Get list price
        list_price = price_loader.get_list_price(product_id)
        if list_price is None:
            logger.warning(f"No list price found for offer {product_id}, skipping")
            continue

        # Get incentives (you may have a static rule or another file)
        incentives = {'rebate': 0.05}  # placeholder

        # Get customer features from CRM
        cust_features = crm_loader.get_customer_features(customer_id)
        if cust_features is None:
            logger.warning(f"No CRM features for customer {customer_id}, using defaults")
            cust_features = {
                'tenure_months': 0,
                'engagement_score': 0.5,
                'previous_renewals': 0
            }

        # Generate offer
        offer = engine.generate_offer(
            customer_id=customer_id,
            product_id=product_id,
            list_price=list_price,
            partner_discount=partner_discount,
            incentives=incentives,
            days_to_renewal=days_to,
            customer_features=cust_features
        )

        if offer['discount'] is None:
            logger.warning(f"No offer generated for {customer_name}: {offer['message']}")
            continue

        # Generate email
        email_body = email_gen.generate_email(
            customer_name=customer_name,
            product_name=product_name,
            renewal_date=renewal_date.strftime('%Y-%m-%d') if hasattr(renewal_date, 'strftime') else renewal_date,
            list_price=list_price,
            our_price=offer['our_price'],
            discount_percent=offer['discount']
        )

        # Save email
        output_dir = Path("output/emails")
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = output_dir / f"{customer_id}_{product_id}_renewal_email.txt"
        email_gen.save_email(email_body, filename)
        logger.info(f"Email saved for {customer_name}")

    logger.info("Daily renewal check completed")

if __name__ == "__main__":
    main()
