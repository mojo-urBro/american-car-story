"""Rebuild the report's figures, model results, and offline dashboard."""
from dataclasses import dataclass
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator, StrMethodFormatter
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
DATA = ROOT
OUTPUT = ROOT
STYLES = ["Sedan/Wagon", "SUVs", "Pickup", "Minivan/Van"]
BODY_TYPES = ["Sedan/Wagon", "Car SUV", "Truck SUV", "Pickup", "Minivan/Van"]
FEATURES = ["MPG", "Horsepower", "Weight", "SUVs"]
BASELINE = "Prior-year MPG"
REGRESSION = "Linear regression"
COLORS = ["#087B7A", "#BF4B23", "#4658A2", "#8A4581", "#667523"]
INK = "#16354A"


@dataclass
class Chart:
    number: int
    title: str
    x_label: str
    y_label: str
    frame: pd.DataFrame
    scatter: bool = False
    markers: bool = False
    reference: int | None = None
    year_range: bool = True
    source: str = ""
    dollars: bool = False


def load_epa():
    summary = pd.read_csv(DATA / "summary.csv", na_values="-")
    detail = pd.read_csv(DATA / "detail.csv", na_values="-")
    raw_shapes = {"summary": summary.shape, "detail": detail.shape}
    def final_years(frame):
        years = pd.to_numeric(frame["Model Year"], errors="coerce")
        keep = years.between(1975, 2024)
        return frame.loc[keep].assign(**{"Model Year": years.loc[keep].astype(int)})

    summary, detail = final_years(summary), final_years(detail)
    summary_keys = ["Model Year", "Regulatory Class", "Vehicle Type"]
    if summary.duplicated(summary_keys).any() or detail.duplicated(["Manufacturer", *summary_keys]).any():
        raise ValueError("EPA category keys must be unique.")
    body = summary[summary["Vehicle Type"].isin(BODY_TYPES)]
    shares = body.pivot(index="Model Year", columns="Vehicle Type", values="Production Share")[BODY_TYPES]
    if not np.allclose(shares.sum(axis=1), 1, rtol=0, atol=0.00001):
        raise ValueError("EPA body-style shares must sum to one.")
    mix = shares.mul(100).assign(SUVs=lambda d: d["Car SUV"] + d["Truck SUV"])[STYLES]
    fleet = summary.loc[summary["Vehicle Type"].eq("All")].set_index("Model Year").rename(
        columns={"Real-World MPG": "MPG", "Horsepower (HP)": "Horsepower", "Weight (lbs)": "Weight"}
    )[FEATURES[:3]].sort_index()
    if list(fleet.index) != list(range(1975, 2025)):
        raise ValueError("Expected one national EPA row for every complete model year.")
    fleet = fleet.join(mix["SUVs"], validate="one_to_one")
    body_mpg = body.pivot(index="Model Year", columns="Vehicle Type", values="Real-World MPG")[BODY_TYPES]
    # EPA suppresses MPG where production is zero. Use 2024 MPG for every mix.
    scenarios = shares.sum(axis=1).div(shares.div(body_mpg.loc[2024]).sum(axis=1))
    return raw_shapes, summary, detail, mix, fleet, scenarios


def load_sales():
    sales = pd.read_csv(DATA / "sales.csv", parse_dates=["Date"])
    sales["Year"] = sales["Date"].dt.year
    if sales["Date"].duplicated().any() or not sales.groupby("Year").size().eq(12).all():
        raise ValueError("Sales require 12 distinct months per year.")
    annual = sales.groupby("Year")[["Autos", "Total"]].sum().div(1000)
    return annual.assign(**{"Light trucks": annual["Total"] - annual["Autos"]})


def load_affordability():
    national = pd.read_csv(DATA / "affordability_national_1975_2024.csv", index_col="Year")
    regional = pd.read_csv(DATA / "affordability_regions_1975_2024.csv")
    regional = regional.pivot(index="Year", columns="Region", values="Median_Income_2025_Dollars")
    real_price = national["New_Vehicle_CPI"].div(national["All_Items_CPI"])
    income = national["Median_Income_2025_Dollars"]
    indexed = pd.DataFrame({
        "Real median household income": income.div(income.loc[1975]).mul(100),
        "Real new-vehicle price index": real_price.div(real_price.loc[1975]).mul(100),
    })
    regional = regional.div(regional.loc[1975]).mul(100)
    regional["United States"] = indexed["Real median household income"]
    return national, indexed, regional


def loan_payment(price, down, annual_rate_percent, months=48):
    """Monthly amortizing payment. The down payment is a fraction of price."""
    amount = price * (1 - down)
    rate = np.asarray(annual_rate_percent) / 1200
    # Sum monthly discount factors, which also handles a zero rate exactly.
    discount = sum((1 + rate) ** -month for month in range(1, months + 1))
    return amount / discount


def load_transaction_months(filename, first_year, last_year):
    monthly = pd.read_csv(DATA / filename, parse_dates=["Month"]).sort_values("Month")
    periods = monthly["Month"].dt.to_period("M")
    expected = pd.period_range(f"{first_year}-01", f"{last_year}-12", freq="M")
    if not pd.PeriodIndex(periods).equals(expected):
        raise ValueError(f"{filename} must contain one observation for each month in {first_year}–{last_year}.")
    columns = monthly.columns.drop("Month")
    if not monthly[columns].gt(0).all().all():
        raise ValueError(f"{filename} must contain positive prices and sales.")
    return monthly.assign(Year=monthly["Month"].dt.year)


def annual_auto_expenditures(monthly):
    sales = monthly["AutoSalesThousands"]
    value = sales.mul(monthly["AutoExpenditureUSD"])
    totals = pd.DataFrame({"Auto sales (thousands)": sales, "Auto expenditure (thousand dollars)": value})
    annual = totals.groupby(monthly["Year"]).sum()
    annual["Nominal dollars"] = annual["Auto expenditure (thousand dollars)"] / annual["Auto sales (thousands)"]
    return annual.drop(columns="Auto expenditure (thousand dollars)")


def historical_auto_prices(national, recent):
    early = load_transaction_months("bea_autos_1976_2001.csv", 1976, 2001)
    columns = ["Year", "AutoSalesThousands", "AutoExpenditureUSD"]
    history = annual_auto_expenditures(pd.concat([early[columns], recent[columns]], ignore_index=True))
    history["Annual all-items CPI-U"] = national["All_Items_CPI"]
    history["2024 dollars"] = history["Nominal dollars"] * national.loc[2024, "All_Items_CPI"] / history["Annual all-items CPI-U"]
    reference = pd.read_csv(DATA / "cpi_reference.csv", parse_dates=["ReferenceMonth"]).iloc[0]
    current_basis = f'{reference["ReferenceMonth"]:%B %Y} dollars'
    history[current_basis] = history["Nominal dollars"] * reference["AllItemsCPIU"] / history["Annual all-items CPI-U"]
    history["Share of median annual income (%)"] = 100 * history["Nominal dollars"] / national["Income_Current_Dollars"]
    if history.isna().any().any():
        raise ValueError("Historical auto prices require CPI and income for every year.")
    return history, current_basis


def transactions(national, monthly, autos):
    monthly["TruckUnits"] = monthly["DomesticLightTruckSalesThousands"] + monthly["ImportedLightTruckSalesThousands"]
    monthly["TruckValue"] = monthly["TruckUnits"] * monthly["LightTruckExpenditureUSD"]
    summed = monthly.groupby("Year")[["AutoSalesThousands", "TruckUnits", "TruckValue"]].sum()
    out = pd.DataFrame(index=summed.index)
    out["Autos"] = autos["Nominal dollars"]
    out["Light trucks"] = summed["TruckValue"] / summed["TruckUnits"]
    total = summed["AutoSalesThousands"] + summed["TruckUnits"]
    out["Light-truck share"] = summed["TruckUnits"] / total
    out["All new light vehicles"] = out["Autos"] * (1 - out["Light-truck share"]) + out["Light trucks"] * out["Light-truck share"]
    out["Median income"] = national["Income_Current_Dollars"]
    out["Price share of income"] = 100 * out["All new light vehicles"] / out["Median income"]
    earlier = out.loc[2002, "Light-truck share"]
    out["Fixed 2002 sales mix"] = earlier * out["Light trucks"] + (1 - earlier) * out["Autos"]
    rates = pd.read_csv(DATA / "fed_48_month_rates.csv", parse_dates=["Month"])
    rates["Year"] = rates["Month"].dt.year
    if rates["Month"].duplicated().any() or not rates.groupby("Year").size().eq(4).all():
        raise ValueError("Expected four published 48-month lending rates per year.")
    out["Finance rate"] = rates.groupby("Year")["FinanceRatePct"].mean()
    if out.isna().any().any():
        raise ValueError("Transaction or financing inputs are incomplete.")
    out["Monthly payment"] = loan_payment(out["All new light vehicles"], .20, out["Finance rate"])
    out["Total interest"] = out["Monthly payment"] * 48 - out["All new light vehicles"] * .80
    out["Payment share of monthly income"] = out["Monthly payment"] * 1200 / out["Median income"]
    return out


def forecast(fleet):
    pairs = fleet[FEATURES].copy()
    pairs["Actual MPG"] = pairs["MPG"].shift(-1)
    pairs = pairs.iloc[:-1].rename_axis("Predictor year").reset_index()
    pairs["Target year"] = pairs["Predictor year"] + 1
    pairs = pairs.set_index("Target year")
    train, test = pairs.loc[:2014], pairs.loc[2015:2024]
    if (len(train), len(test)) != (39, 10) or pairs.isna().any().any():
        raise ValueError("The model requires 39 training years and 10 complete test years.")
    model = make_pipeline(StandardScaler(), LinearRegression())
    model.fit(train[FEATURES], train["Actual MPG"])
    predictions = test[["Actual MPG"]].assign(**{
        BASELINE: test["MPG"],
        REGRESSION: model.predict(test[FEATURES]),
    })
    errors = predictions[[BASELINE, REGRESSION]].sub(predictions["Actual MPG"], axis=0)
    scores = pd.DataFrame({
        "MAE (MPG)": errors.abs().mean(),
        "RMSE (MPG)": np.sqrt(errors.pow(2).mean()),
        "Mean signed error (MPG)": errors.mean(),
        "Test years": len(test),
    })
    return pairs, predictions, scores


def build(project_output=OUTPUT):
    project_output.mkdir(parents=True, exist_ok=True)
    figures = project_output / "figures"
    figures.mkdir(exist_ok=True)
    shapes, summary, detail, mix, fleet, scenarios = load_epa()
    sales = load_sales()
    survey = pd.read_csv(DATA / "survey.csv", index_col="Year").drop(columns="Unsure")
    gas = pd.read_csv(DATA / "gas.csv", index_col="Year")["Real2023"].rename("Gasoline price")
    matched = survey[["Fuel economy"]].join(gas, how="inner").join(fleet["MPG"])
    national, indexed, regional = load_affordability()
    recent = load_transaction_months("bea_transactions_monthly.csv", 2002, 2024)
    history, current_basis = historical_auto_prices(national, recent)
    cost = transactions(national, recent, history)
    long_rates = pd.read_csv(DATA / "fed_long_terms.csv", index_col="Year")
    assert list(long_rates.index)==list(range(2020,2025)) and long_rates.gt(0).all().all()
    terms = []
    for year, row in long_rates.iterrows():
        price = cost.at[year, "All new light vehicles"]
        for term, apr in [(48,cost.at[year,"Finance rate"]),(60,row["60"]),(72,row["72"])]:
            pay = loan_payment(price,.20,apr,term)
            terms.append([year,term,apr,price,pay,pay*term-price*.8,pay*1200/cost.at[year,"Median income"]])
    loans = pd.DataFrame(terms,columns=["Year","Months","Rate (%)","Price","Payment","Interest","Gross income (%)"])
    loans.to_csv(project_output / "loan_terms.csv",index=False)
    cost = cost.join(long_rates).fillna(0)
    pairs, predictions, scores = forecast(fleet)

    charts = [
        Chart(1, "SUVs took over new-vehicle production", "Model year", "Share of production (%)", mix, source="EPA Automotive Trends"),
        Chart(2, "Power and fuel economy eventually rose together", "Model year", "Index (1975 = 100)", fleet[FEATURES[:3]].div(fleet.loc[1975, FEATURES[:3]]).mul(100), reference=100, source="EPA Automotive Trends"),
        Chart(3, "Light trucks overtook autos in retail sales", "Calendar year", "Vehicles sold (millions)", sales[["Autos", "Light trucks"]], source="BEA via FRED"),
        Chart(4, "Shoppers’ first priority changed across survey waves", "Survey year", "Respondents choosing first (%)", survey, markers=True, source="DOE / NREL"),
        Chart(5, "Fuel economy got more first-place votes when gas cost more", "Gasoline price per gallon (2023 dollars)", "Respondents choosing fuel economy first (%)", matched, scatter=True, year_range=False, source="DOE / NREL and AFDC"),
        Chart(6, "What did buyers spend on a new passenger car?", "Calendar year", f"Average expenditure ({current_basis})", history[[current_basis]], source="BEA NIPA Table 7.2.5S and BLS CPI-U", dollars=True),
        Chart(7, "Buyers spent more per light truck than per auto", "Calendar year", "Average expenditure (current dollars)", cost[["Autos", "Light trucks", "All new light vehicles", "Fixed 2002 sales mix"]], source="BEA NIPA Table 7.2.5S", dollars=True),
        Chart(8, "How much of median income would the payment take?", "Calendar year", "Share of gross monthly median income (%)", cost[["Payment share of monthly income"]], source="BEA, Federal Reserve G.19 and U.S. Census Bureau"),
        Chart(9, "The quality-adjusted price index fell as real income rose", "Calendar year", "Index (1975 = 100)", indexed, reference=100, source="BLS and U.S. Census Bureau"),
        Chart(10, "Real median household income grew unevenly by region", "Calendar year", "Index (1975 = 100)", regional[["Northeast", "Midwest", "South", "West", "United States"]], reference=100, source="U.S. Census Bureau, H-5 and H-6"),
        Chart(11, "Can regression predict next year’s MPG?", "Target model year", "Overall average MPG", predictions, markers=True, source="EPA Automotive Trends and project calculations"),
    ]
    for chart in charts:
        render_static(chart, figures)

    tables = {
        "annual_vehicles": fleet,
        "annual_production_share": mix,
        "annual_sales": sales,
        "matched_survey": matched,
        "historical_auto_expenditures": history,
        "transaction_and_financing": cost.drop(columns=["60","72"]),
        "model_data": pairs,
        "model_test_predictions": predictions,
        "model_test_metrics": scores,
        "mix_scenarios": scenarios.rename("MPG with 2024 efficiency"),
    }
    for name, table in tables.items():
        table.to_csv(project_output / f"{name}.csv", float_format="%.8f")

    metadata = {
        "raw_shapes": shapes, "summary_rows": len(summary), "detail_rows": len(detail),
        "missing_footprint": int(summary["Footprint (sq. ft.)"].isna().sum()),
        "corr_gas": matched["Fuel economy"].corr(matched["Gasoline price"]),
        "corr_mpg": matched["Fuel economy"].corr(matched["MPG"]),
        "corr_excluding_1980": matched.drop(index=1980)["Fuel economy"].corr(matched.drop(index=1980)["Gasoline price"]),
        "suv_majority": int(mix.index[mix["SUVs"].gt(50)][0]),
        "light_truck_majority": int(sales.index[sales["Light trucks"].gt(sales["Autos"])][0]),
    }
    (project_output / "checks.json").write_text(json.dumps(metadata, indent=2))
    write_dashboard(charts, history, current_basis, cost, scenarios, scores, project_output)
    return tables


def render_static(chart, directory):
    fig, ax = plt.subplots(figsize=(9.2, 4.5))
    fig.patch.set_facecolor("white")
    fig.suptitle(chart.title, x=.025, y=.97, ha="left", color=INK, weight="bold", fontsize=16)
    ax.set(xlabel=chart.x_label, ylabel=chart.y_label)
    ax.grid(axis="y", color="#DDE6EA", linewidth=.8)
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#A8B7C0")
    if chart.reference is not None:
        ax.axhline(chart.reference, color="#8899A3", linestyle="--", linewidth=1)
    if chart.scatter:
        data = chart.frame
        ax.scatter(data["Gasoline price"], data["Fuel economy"], color=COLORS[0], s=34, zorder=3)
        ax.annotate("1980", (data.loc[1980, "Gasoline price"], data.loc[1980, "Fuel economy"]),
                    xytext=(6, -2), textcoords="offset points", fontsize=9)
        ax.text(.02, .92, f"19 survey waves · Pearson r = {data['Fuel economy'].corr(data['Gasoline price']):.2f}",
                transform=ax.transAxes, color=INK)
    else:
        for idx, name in enumerate(chart.frame.columns):
            ax.plot(chart.frame.index, chart.frame[name], label=name, color=COLORS[idx],
                    marker="o" if chart.markers else None, markersize=3.5, linewidth=2.4,
                    linestyle="--" if name in [BASELINE, "Fixed 2002 sales mix"] else "-")
        if chart.frame.shape[1] > 1:
            ax.legend(frameon=False, fontsize=9, ncol=2, loc="best")
        ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=7))
        ax.set_xlim(chart.frame.index.min() - .4, chart.frame.index.max() + .4)
    if chart.dollars:
        ax.yaxis.set_major_formatter(StrMethodFormatter("${x:,.0f}"))
    if chart.number == 6:
        series = chart.frame.iloc[:, 0]
        endpoints = series.iloc[[0, -1]]
        ax.scatter(endpoints.index, endpoints, color=COLORS[0], s=25, zorder=3)
        for year, value, offset, align in zip(endpoints.index, endpoints, [(5, -14), (-5, -14)], ["left", "right"]):
            ax.annotate(f"${value:,.0f}", (year, value), xytext=offset, textcoords="offset points",
                        ha=align, color=INK, fontsize=10, weight="bold")
        ax.margins(y=.16)
    fig.tight_layout(rect=(0, 0, 1, .91))
    fig.savefig(directory / f"figure_{chart.number:02}.png", dpi=170)
    plt.close(fig)


def write_dashboard(charts, history, current_basis, cost, scenarios, scores, destination):
    payload = {
        "charts": [{
            "id": chart.number, "title": chart.title, "x": chart.x_label, "y": chart.y_label,
            "years": chart.frame.index.tolist(), "data": chart.frame.to_dict(orient="list"),
            "scatter": chart.scatter, "markers": chart.markers, "reference": chart.reference,
            "range": chart.year_range, "source": chart.source, "dollars": chart.dollars,
        } for chart in charts],
        "price_bases": history[[current_basis, "2024 dollars", "Nominal dollars"]].to_dict(orient="list"),
        "cost": {str(year): row for year, row in cost.to_dict(orient="index").items()},
        "scenarios": {str(year): value for year, value in scenarios.items()},
        "scores": scores.round(3).to_dict(orient="index"),
    }
    template = (ROOT / "assets" / "dashboard.html").read_text(encoding="utf-8")
    plotly = (ROOT / "assets" / "plotly.min.js").read_text(encoding="utf-8")
    html = template.replace("/* PLOTLY_SOURCE */", plotly).replace("/* PROJECT_DATA */", json.dumps(payload, allow_nan=False))
    (destination / "Car_Scene_Interactive.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    outputs = build()
    print(outputs["model_test_metrics"].round(3).to_string())
    print(f"11 figures, model tables, and dashboard saved in {OUTPUT}")
