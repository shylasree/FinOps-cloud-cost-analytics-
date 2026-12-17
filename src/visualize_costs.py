from pathlib import Path
import duckdb
import matplotlib.pyplot as plt


def main() -> None:
    parquet_path = Path("data/processed/focus_cloud_costs.parquet")
    if not parquet_path.exists():
        raise FileNotFoundError(
            f"Parquet file not found at {parquet_path}. Run src/transform_to_parquet.py first."
        )

    charts_dir = Path("reports/charts")
    charts_dir.mkdir(parents=True, exist_ok=True)

    con = duckdb.connect()
    path_str = str(parquet_path).replace("\\", "/")

    # 1. Total Cost by Cloud Provider
    provider_df = con.execute(
        f"""
        SELECT
            cloud_provider,
            ROUND(SUM(billed_cost), 2) AS total_cost
        FROM read_parquet('{path_str}')
        GROUP BY cloud_provider
        ORDER BY total_cost DESC
        """
    ).fetchdf()

    plt.figure(figsize=(8, 5))
    plt.bar(provider_df["cloud_provider"], provider_df["total_cost"], color=["#FF9900", "#0089D6", "#34A853"])
    plt.title("Total Cloud Cost by Provider (FinOpsFlow)")
    plt.xlabel("Cloud Provider")
    plt.ylabel("Total Billed Cost")
    plt.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(charts_dir / "cost_by_provider.png", dpi=150)
    plt.close()

    # 2. Daily Cost Trend
    daily_df = con.execute(
        f"""
        SELECT
            CAST(usage_date AS DATE) AS usage_day,
            ROUND(SUM(billed_cost), 2) AS daily_cost
        FROM read_parquet('{path_str}')
        GROUP BY 1
        ORDER BY 1
        """
    ).fetchdf()

    plt.figure(figsize=(10, 5))
    plt.plot(daily_df["usage_day"], daily_df["daily_cost"], marker="o", linewidth=2, color="#1f77b4")
    plt.title("Daily Cloud Cost Trend")
    plt.xlabel("Date")
    plt.ylabel("Daily Billed Cost")
    plt.xticks(rotation=45)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(charts_dir / "daily_cost_trend.png", dpi=150)
    plt.close()

    print(f"Charts saved successfully to {charts_dir}/")


if __name__ == "__main__":
    main()