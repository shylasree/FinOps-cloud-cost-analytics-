from datetime import datetime
from pathlib import Path
import duckdb


def main() -> None:
    parquet_path = Path("data/processed/focus_cloud_costs.parquet")
    reports_dir = Path("reports")
    reports_dir.mkdir(parents=True, exist_ok=True)
    output_path = reports_dir / "finops_summary.md"

    if not parquet_path.exists():
        summary = (
            "# FinOpsFlow Summary Report\n\n"
            f"- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
            "- Status: Processed Parquet file not found locally. "
            "Run `src/transform_to_parquet.py` to generate `data/processed/focus_cloud_costs.parquet`.\n"
        )
        output_path.write_text(summary, encoding="utf-8")
        print(f"Wrote placeholder report to {output_path}")
        return

    con = duckdb.connect()
    path_str = parquet_path.as_posix()

    totals = con.execute(
        f"""
        SELECT
            cloud_provider,
            COUNT(*) AS line_items,
            ROUND(SUM(billed_cost), 2) AS total_cost
        FROM read_parquet('{path_str}')
        GROUP BY 1
        ORDER BY total_cost DESC
        """
    ).fetchall()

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
            ROUND(s.avg_daily_cost, 2) AS avg_daily_cost
        FROM daily_costs d
        JOIN stats s ON d.cloud_provider = s.cloud_provider
        WHERE d.daily_cost > 1.5 * s.avg_daily_cost
        ORDER BY d.usage_day DESC
        """
    ).fetchall()

    lines = [
        "# FinOpsFlow Summary Report",
        "",
        f"- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "",
        "## Provider Cost Totals",
        "| Provider | Line Items | Total Cost |",
        "|---|---:|---:|",
    ]
    for provider, count, cost in totals:
        lines.append(f"| {provider} | {count} | {cost} |")

    lines.extend(["", "## Cost Anomalies (> 1.5x Daily Average)"])
    if not anomalies:
        lines.append("- No spikes detected.")
    else:
        lines.append("| Provider | Date | Daily Cost | Avg Daily Cost |")
        lines.append("|---|---|---:|---:|")
        for provider, day, cost, avg_cost in anomalies:
            lines.append(f"| {provider} | {day} | {cost} | {avg_cost} |")

    output_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Report generated at {output_path}")


if __name__ == "__main__":
    main()