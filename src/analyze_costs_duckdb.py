from pathlib import Path
import duckdb


def main() -> None:
    parquet_path = Path("data/processed/focus_cloud_costs.parquet")
    if not parquet_path.exists():
        raise FileNotFoundError(
            f"Parquet file not found at {parquet_path}. Run src/transform_to_parquet.py first."
        )

    con = duckdb.connect()
    path_str = str(parquet_path).replace("\\", "/")

    print("=== Schema / Columns ===")
    schema_df = con.execute(f"DESCRIBE SELECT * FROM read_parquet('{path_str}')").fetchdf()
    print(schema_df.to_string(index=False))

    print("\n=== Total Cost & Active Users by Cloud Provider ===")
    provider_df = con.execute(
        f"""
        SELECT
            cloud_provider,
            COUNT(*) AS record_count,
            ROUND(SUM(billed_cost), 2) AS total_billed_cost,
            SUM(active_users) AS total_active_users,
            ROUND(SUM(billed_cost) / NULLIF(SUM(active_users), 0), 4) AS overall_cost_per_user
        FROM read_parquet('{path_str}')
        GROUP BY cloud_provider
        ORDER BY total_billed_cost DESC
        """
    ).fetchdf()
    print(provider_df.to_string(index=False))

    print("\n=== Top 10 Costliest Services ===")
    service_df = con.execute(
        f"""
        SELECT
            cloud_provider,
            service_name,
            ROUND(SUM(billed_cost), 2) AS total_billed_cost
        FROM read_parquet('{path_str}')
        GROUP BY cloud_provider, service_name
        ORDER BY total_billed_cost DESC
        LIMIT 10
        """
    ).fetchdf()
    print(service_df.to_string(index=False))

    print("\n=== Daily Cost Trend & Potential Cost Spikes (> 1.5x Daily Avg) ===")
    daily_df = con.execute(
        f"""
        WITH daily_totals AS (
            SELECT
                CAST(usage_date AS DATE) AS usage_day,
                ROUND(SUM(billed_cost), 2) AS daily_cost,
                SUM(active_users) AS daily_users
            FROM read_parquet('{path_str}')
            GROUP BY 1
        ),
        stats AS (
            SELECT AVG(daily_cost) AS avg_daily_cost FROM daily_totals
        )
        SELECT
            d.usage_day,
            d.daily_cost,
            d.daily_users,
            ROUND(d.daily_cost / NULLIF(d.daily_users, 0), 4) AS cost_per_user,
            CASE
                WHEN d.daily_cost > s.avg_daily_cost * 1.5 THEN 'SPIKE'
                ELSE 'NORMAL'
            END AS status
        FROM daily_totals d
        CROSS JOIN stats s
        ORDER BY d.usage_day
        """
    ).fetchdf()
    print(daily_df.to_string(index=False))


if __name__ == "__main__":
    main()