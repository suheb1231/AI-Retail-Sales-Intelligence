"""Sales Intelligence API: deterministic KPI reporting and IQR anomaly analysis."""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, model_validator

app = FastAPI(
    title="Sales Intelligence & Reporting API",
    version="2.0.0",
    description="Sales KPIs, product performance and explainable anomaly detection.",
)

MIN_IQR_ORDERS = 5
CENT = Decimal("0.01")
IQR_MULTIPLIER = Decimal("1.5")


# 1. Validate incoming sales records.
class Order(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    order_id: int = Field(gt=0)
    product: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    price: Decimal = Field(ge=0, max_digits=15, decimal_places=2)


class SalesData(BaseModel):
    orders: list[Order]

    @model_validator(mode="after")
    def check_unique_orders(self):
        ids = [order.order_id for order in self.orders]
        if len(ids) != len(set(ids)):
            raise ValueError("Each order_id must be unique.")
        return self


# 2. Financial amounts retain Decimal precision until JSON output.
def money(value):
    """Round an amount to two decimal places; keep undefined amounts null."""
    if value is None:
        return None
    return float(Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP))


def percentage(numerator, denominator):
    """Return null instead of dividing by zero."""
    if denominator == 0:
        return None
    return money(Decimal(str(numerator)) * 100 / Decimal(str(denominator)))


def percentile(sorted_values, q):
    """Linear interpolation, matching the standard linear quantile method."""
    if not sorted_values:
        return None
    position = Decimal(len(sorted_values) - 1) * q
    left = int(position)
    right = min(left + 1, len(sorted_values) - 1)
    fraction = position - left
    return sorted_values[left] + (sorted_values[right] - sorted_values[left]) * fraction


@app.get("/health")
def health():
    return {"status": "ok", "service": "sales-reporting", "version": "2.0.0"}


@app.post("/analyze")
def analyze(data: SalesData):
    # 3. Convert every order to a Pandas row.
    # The current source schema has one row per order.
    df = pd.DataFrame(
        [
            {
                "order_id": order.order_id,
                "product": order.product,
                "quantity": order.quantity,
                "price": order.price,
                "revenue": order.price * order.quantity,
            }
            for order in data.orders
        ],
        columns=["order_id", "product", "quantity", "price", "revenue"],
    )

    # 4. Compute KPIs using all incoming orders, before filtering anomalies.
    count = len(df)
    total = sum(df["revenue"], Decimal(0))
    quantity = sum(int(v) for v in df["quantity"])
    ordered_revenues = sorted(df["revenue"].tolist())
    median = percentile(ordered_revenues, Decimal("0.5"))

    # 5. Product-level performance, ranked by actual revenue.
    top_products = []
    if count:
        products = (
            df.groupby("product", as_index=False)
            .agg(
                total_revenue=("revenue", "sum"),
                total_quantity=("quantity", lambda values: sum(int(v) for v in values)),
                total_orders=("order_id", "count"),
            )
            .sort_values(["total_revenue", "product"], ascending=[False, True])
        )
        for row in products.head(5).itertuples(index=False):
            top_products.append(
                {
                    "product": row.product,
                    "total_revenue": money(row.total_revenue),
                    "total_orders": int(row.total_orders),
                    "total_quantity": int(row.total_quantity),
                    "revenue_share_pct": percentage(row.total_revenue, total),
                }
            )

    # 6. Explainable IQR analysis. Fewer than five rows are insufficient
    # for this project's operational anomaly rule; do not label them normal.
    tested = count >= MIN_IQR_ORDERS
    q1 = q3 = iqr = lower = upper = None
    outliers = []
    flagged_revenue = Decimal(0)
    notes = [
        "Report covers all orders supplied in this request, not necessarily today's sales.",
        "Currency, dates and cost are not present in the source; profit and growth are not inferred.",
        "Anomaly flags identify unusual order values, not proven errors or fraud.",
    ]

    if tested:
        q1 = percentile(ordered_revenues, Decimal("0.25"))
        q3 = percentile(ordered_revenues, Decimal("0.75"))
        iqr = q3 - q1
        lower = q1 - IQR_MULTIPLIER * iqr
        upper = q3 + IQR_MULTIPLIER * iqr

        if iqr == 0:
            notes.append("IQR is zero: the baseline has limited variation; interpret flags cautiously.")
        if lower < 0:
            notes.append("A negative lower IQR fence is mathematical, not negative observed revenue.")

        for row in df.itertuples(index=False):
            if row.revenue < lower or row.revenue > upper:
                high = row.revenue > upper
                flagged_revenue += row.revenue
                outliers.append(
                    {
                        "order_id": int(row.order_id),
                        "product": row.product,
                        "quantity": int(row.quantity),
                        "price": money(row.price),
                        "revenue": money(row.revenue),
                        "anomaly_type": "HIGH_REVENUE" if high else "LOW_REVENUE",
                        "threshold": money(upper if high else lower),
                    }
                )

    # 7. Separate normal, anomalous, empty and statistically limited cases.
    if count == 0:
        status = "NO_DATA"
        summary = "No sales records were supplied."
        checks = ["Check the data extraction and reporting period."]
    elif not tested:
        status = "INSUFFICIENT_DATA"
        summary = f"{count} orders received. At least {MIN_IQR_ORDERS} are needed for IQR analysis."
        checks = ["Collect more comparable orders before judging unusual transaction values."]
    elif outliers:
        status = "ANOMALY_DETECTED"
        summary = f"{len(outliers)} of {count} orders fall outside the IQR fences."
        checks = [
            "Verify order quantities and unit prices against the source records.",
            "Review whether unusually large or small transactions have a valid business explanation.",
            "Investigate flagged records before drawing conclusions.",
        ]
    else:
        status = "NORMAL"
        summary = f"None of the {count} supplied orders falls outside the IQR fences."
        checks = [
            "Continue routine monitoring.",
            "Review leading products and changes as new sales data becomes available.",
        ]

    # 8. Maintain original response fields for compatibility with n8n,
    # and expose a structured reporting payload for the AI prompt.
    return {
        "report_version": "2.0.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "report_scope": "all_supplied_orders",
        "currency": None,
        "analysis_status": status,
        "business_summary": summary,
        "total_revenue": money(total),
        "total_orders": count,
        "total_quantity": quantity,
        "unique_products": int(df["product"].nunique()),
        "average_order_value": money(total / count) if count else None,
        "median_revenue": money(median),
        "min_revenue": money(ordered_revenues[0]) if count else None,
        "max_revenue": money(ordered_revenues[-1]) if count else None,
        "top_products": top_products,
        "iqr_analysis_performed": tested,
        "minimum_orders_for_iqr": MIN_IQR_ORDERS,
        "q1": money(q1),
        "q3": money(q3),
        "iqr": money(iqr),
        "lower_bound": money(lower),
        "upper_bound": money(upper),
        "outlier_count": len(outliers),
        "outlier_orders": outliers,
        "anomaly_rate_pct": percentage(len(outliers), count) if tested else None,
        "normal_order_count": count - len(outliers) if tested else None,
        "normal_revenue": money(total - flagged_revenue) if tested else None,
        "anomalous_revenue": money(flagged_revenue) if tested else None,
        "recommended_checks": checks,
        "data_notes": notes,
    }
