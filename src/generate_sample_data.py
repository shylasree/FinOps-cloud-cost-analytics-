from pathlib import Path
import numpy as np
import pandas as pd


def main() -> None:
    raw_dir = Path("data/raw")
    raw_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)
    dates = pd.date_range("2026-10-01", "2026-12-10", freq="D")

    aws_rows = []
    azure_rows = []
    gcp_rows = []

    for day in dates:
        d_str = day.strftime("%Y-%m-%d")
        active_users = int(rng.integers(900, 1400))

        # AWS sample records
        ec2_cost = round(float(rng.normal(145.0, 18.0)), 2)
        if d_str == "2026-11-18":
            ec2_cost = 490.00  # Intentional anomaly spike

        aws_rows.extend([
            {
                "usage_date": d_str,
                "service_name": "AmazonEC2",
                "region": "ap-south-1",
                "usage_quantity": round(float(rng.uniform(180, 260)), 1),
                "usage_unit": "Hours",
                "billed_cost": ec2_cost,
                "active_users": active_users,
            },
            {
                "usage_date": d_str,
                "service_name": "AmazonS3",
                "region": "ap-south-1",
                "usage_quantity": round(float(rng.uniform(400, 650)), 1),
                "usage_unit": "GB-Month",
                "billed_cost": round(float(rng.normal(38.0, 4.0)), 2),
                "active_users": active_users,
            },
        ])

        # Azure sample records
        vm_cost = round(float(rng.normal(120.0, 15.0)), 2)
        if d_str == "2026-11-27":
            vm_cost = 415.00  # Intentional anomaly spike

        azure_rows.extend([
            {
                "Date": d_str,
                "MeterCategory": "Virtual Machines",
                "ResourceLocation": "centralindia",
                "Quantity": round(float(rng.uniform(120, 210)), 1),
                "UnitOfMeasure": "Hours",
                "CostInBillingCurrency": vm_cost,
                "ActiveUsers": active_users,
            },
            {
                "Date": d_str,
                "MeterCategory": "Storage",
                "ResourceLocation": "centralindia",
                "Quantity": round(float(rng.uniform(300, 520)), 1),
                "UnitOfMeasure": "GB",
                "CostInBillingCurrency": round(float(rng.normal(32.0, 3.5)), 2),
                "ActiveUsers": active_users,
            },
        ])

        # GCP sample records
        bq_cost = round(float(rng.normal(85.0, 12.0)), 2)
        if d_str == "2026-12-03":
            bq_cost = 330.00  # Intentional anomaly spike

        gcp_rows.extend([
            {
                "usage_date": d_str,
                "service_description": "Compute Engine",
                "location": "asia-south1",
                "usage_amount": round(float(rng.uniform(100, 190)), 1),
                "usage_unit": "seconds",
                "cost": round(float(rng.normal(110.0, 14.0)), 2),
                "active_users": active_users,
            },
            {
                "usage_date": d_str,
                "service_description": "BigQuery",
                "location": "asia-south1",
                "usage_amount": round(float(rng.uniform(200, 450)), 1),
                "usage_unit": "bytes",
                "cost": bq_cost,
                "active_users": active_users,
            },
        ])

    pd.DataFrame(aws_rows).to_csv(raw_dir / "aws_billing_sample.csv", index=False)
    pd.DataFrame(azure_rows).to_csv(raw_dir / "azure_billing_sample.csv", index=False)
    pd.DataFrame(gcp_rows).to_csv(raw_dir / "gcp_billing_sample.csv", index=False)
    print("Sample AWS, Azure, and GCP billing CSVs created in data/raw/")


if __name__ == "__main__":
    main()