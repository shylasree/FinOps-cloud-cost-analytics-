from pathlib import Path
import pandas as pd


def standardize_aws(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "usage_date": pd.to_datetime(df["usage_date"]),
        "cloud_provider": "AWS",
        "service_name": df["service_name"].astype(str).str.strip(),
        "region": df["region"].astype(str).str.strip(),
        "usage_quantity": pd.to_numeric(df["usage_quantity"], errors="coerce").fillna(0.0),
        "usage_unit": df["usage_unit"].astype(str).str.strip(),
        "billed_cost": pd.to_numeric(df["billed_cost"], errors="coerce").fillna(0.0),
        "active_users": pd.to_numeric(df["active_users"], errors="coerce").fillna(0).astype(int),
    })


def standardize_azure(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "usage_date": pd.to_datetime(df["Date"]),
        "cloud_provider": "Azure",
        "service_name": df["MeterCategory"].astype(str).str.strip(),
        "region": df["ResourceLocation"].astype(str).str.strip(),
        "usage_quantity": pd.to_numeric(df["Quantity"], errors="coerce").fillna(0.0),
        "usage_unit": df["UnitOfMeasure"].astype(str).str.strip(),
        "billed_cost": pd.to_numeric(df["CostInBillingCurrency"], errors="coerce").fillna(0.0),
        "active_users": pd.to_numeric(df["ActiveUsers"], errors="coerce").fillna(0).astype(int),
    })


def standardize_gcp(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "usage_date": pd.to_datetime(df["usage_date"]),
        "cloud_provider": "GCP",
        "service_name": df["service_description"].astype(str).str.strip(),
        "region": df["location"].astype(str).str.strip(),
        "usage_quantity": pd.to_numeric(df["usage_amount"], errors="coerce").fillna(0.0),
        "usage_unit": df["usage_unit"].astype(str).str.strip(),
        "billed_cost": pd.to_numeric(df["cost"], errors="coerce").fillna(0.0),
        "active_users": pd.to_numeric(df["active_users"], errors="coerce").fillna(0).astype(int),
    })


def main() -> None:
    raw_dir = Path("data/raw")
    processed_dir = Path("data/processed")
    processed_dir.mkdir(parents=True, exist_ok=True)

    aws_df = standardize_aws(pd.read_csv(raw_dir / "aws_billing_sample.csv"))
    azure_df = standardize_azure(pd.read_csv(raw_dir / "azure_billing_sample.csv"))
    gcp_df = standardize_gcp(pd.read_csv(raw_dir / "gcp_billing_sample.csv"))

    unified_df = pd.concat([aws_df, azure_df, gcp_df], ignore_index=True)
    unified_df = unified_df.drop_duplicates().sort_values(["usage_date", "cloud_provider", "service_name"])
    unified_df["cost_per_user"] = (unified_df["billed_cost"] / unified_df["active_users"].replace(0, pd.NA)).round(4)

    output_path = processed_dir / "focus_cloud_costs.parquet"
    unified_df.to_parquet(output_path, index=False)
    print(f"Saved {len(unified_df)} standardized rows to {output_path}")


if __name__ == "__main__":
    main()