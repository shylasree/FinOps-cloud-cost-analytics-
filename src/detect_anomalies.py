from pathlib import Path
import duckdb


def main() -> None:
    parquet_path = Path("data/processed/focus_cloud_costs.parquet")
    if not parquet_path.exists():
        print(
            f"Parquet file not found at {parquet_path}. "
            "Run src/transform_to_parquet.py first to generate processed data."
        )
        return

    con = duckdb.connect()
    path_str = parquet_path.as_posix()

    # Flag days where daily billed cost is more than 1.5x the provider average
    anomalies = con.execute(
        f"""
        WITH daily_costs AS (
            SELECT
                cloud_provider,
                CAST(usage_date AS DATE) AS usage_day,
                SUM(billed_cost) AS daily_cost
            FROM read_parquet('{path_str}')
            GROUP BY 1, 2
        ),
        stats AS (
            SELECT
                cloud_provider,
                AVG(daily_cost) AS avg_daily_cost
            FROM daily_costs
            GROUP BY 1
        )
        SELECT
            d.cloud_provider,
            d.usage_day,
            ROUND(d.daily_cost, 2) AS daily_cost,
            ROUND(s.avg_daily_cost, 2) AS avg_daily_cost,
            ROUND(d.daily_cost / NULLIF(s.avg_daily_cost, 0), 2) AS ratio_to_avg
        FROM daily_costs d
        JOIN stats s ON d.cloud_provider = s.cloud_provider
        WHERE d.daily_cost > 1.5 * s.avg_daily_cost
        ORDER BY d.usage_day DESC, d.cloud_provider
        """
    ).fetchdf()

    if anomalies.empty:
        print("No cost spikes (>1.5x average) detected.")
    else:
        print("Detected cost anomalies (>1.5x provider average):")
        print(anomalies.to_string(index=False))


if __name__ == "__main__":
    main()