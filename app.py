import marimo

app = marimo.App(width="medium", css_file="custom.css")


@app.cell
def _():
    import marimo as mo
    import duckdb
    import polars as pl
    return duckdb, mo, pl


@app.cell
def _(mo):
    mo.md("""
    # AI Cost Planner
    For project leads at BabsonAI Labs: pick a project, describe the AI work,
    and see what each model would cost per month next to the budget you have left.
    """)
    return


@app.cell
def _(duckdb, mo):
    database = mo.notebook_dir() / "db" / "database.duckdb"

    def ask(sql, params=None):
        """Run a SQL query on the database and return the rows as a polars table."""
        with duckdb.connect(database, read_only=True) as _con:
            return _con.execute(sql, params or []).pl()
    return (ask,)


@app.cell
def _(ask, pl):
    def budget_left_per_project():
        """Join projects and expenses: budget, spent and budget left for each open LLM-app project."""
        result = ask("""
            SELECT p.project_id, p.name, p.client_name, p.status, p.budget,
                   SUM(e.amount) AS spent
            FROM projects AS p
            LEFT JOIN expenses AS e ON e.project_id = p.project_id
            WHERE p.category = 'LLM app' AND p.status <> 'done'
            GROUP BY p.project_id, p.name, p.client_name, p.status, p.budget
            ORDER BY p.name
        """)
        result = result.with_columns(
            pl.col("budget").cast(pl.Float64),
            pl.col("spent").fill_null(0).cast(pl.Float64),
        )
        return result.with_columns((pl.col("budget") - pl.col("spent")).alias("budget_left"))

    projects = budget_left_per_project()
    projects
    return (projects,)

@app.cell
def _(mo, projects):
    project_picker = mo.ui.dropdown(
        options=projects["name"].to_list(),
        value=projects["name"][0],
        label="Project",
    )
    maker_picker = mo.ui.dropdown(
        options=["openai", "anthropic", "google", "meta-llama", "mistralai", "deepseek"],
        value="openai",
        label="Model maker",
    )
    workload = mo.ui.text_area(
        placeholder="e.g. Summarize 400 customer reviews a month",
        label="Describe the AI work",
    ).form(submit_button_label="Estimate cost")
    mo.vstack([project_picker, maker_picker, workload])
    return maker_picker, project_picker, workload

@app.cell
def _():
    import os
    import json
    import requests

    def workload_to_numbers(sentence):
        """Ask a model to turn the user's sentence into items per month and tokens per item."""
        prompt = (
            "A user describes AI work they want to run each month. "
            "Estimate three numbers: items_per_month, input_tokens_per_item, output_tokens_per_item. "
            "A token is about 3/4 of an English word. "
            "Answer with only JSON, like "
            '{"items_per_month": 400, "input_tokens_per_item": 600, "output_tokens_per_item": 150}.'
            f"\n\nThe work: {sentence}"
        )
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"},
            json={
                "model": "deepseek/deepseek-v4.1-flash-1017",
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=60,
        )
        response.raise_for_status()
        answer = response.json()["choices"][0]["message"]["content"]
        answer = answer.strip().removeprefix("```json").removeprefix("```").removesuffix("```")
        return json.loads(answer)
    return (workload_to_numbers,)


@app.cell
def _(mo, pl, project_picker, projects):
    chosen = projects.filter(pl.col("name") == project_picker.value)
    budget_left = chosen["budget_left"][0]
    mo.md(
        f"**{project_picker.value}** ({chosen['client_name'][0]}, {chosen['status'][0]}): "
        f"**${budget_left:,.0f}** left of ${chosen['budget'][0]:,.0f}"
    )
    return (budget_left,)


@app.cell
def _(mo, workload, workload_to_numbers):
    mo.stop(not workload.value, mo.md("Type the work above and click **Estimate cost**."))
    numbers = workload_to_numbers(workload.value)
    mo.md(
        f"The AI read this as **{numbers['items_per_month']:,} items a month**, "
        f"about **{numbers['input_tokens_per_item']:,} tokens in** and "
        f"**{numbers['output_tokens_per_item']:,} tokens out** per item."
    )
    return (numbers,)

@app.cell
def _():
    import altair as alt
    return (alt,)


@app.cell
def _(ask, budget_left, maker_picker, numbers, pl):
    def monthly_cost_per_model(numbers, maker):
        """Monthly cost of the workload for each paid model from one maker, cheapest first."""
        return ask("""
            SELECT name, input_price_per_m, output_price_per_m,
                   (? * ? * input_price_per_m + ? * ? * output_price_per_m) / 1000000 AS monthly_cost
            FROM models
            WHERE model_id LIKE ? AND input_price_per_m > 0
            ORDER BY monthly_cost
        """, [numbers["items_per_month"], numbers["input_tokens_per_item"],
              numbers["items_per_month"], numbers["output_tokens_per_item"],
              maker + "/%"])

    costs = monthly_cost_per_model(numbers, maker_picker.value).with_columns(
        pl.col("monthly_cost").round(2),
        (pl.col("monthly_cost") <= budget_left).alias("fits_budget"),
        (budget_left / pl.col("monthly_cost")).round(1).alias("months_covered"),
    )
    return (costs,)

@app.cell
def _(costs, maker_picker, mo, pl):
    _fits = costs.filter(pl.col("fits_budget"))
    mo.stop(
        len(_fits) == 0,
        mo.callout(mo.md(f"**No {maker_picker.value} model fits the budget left.**"), kind="danger"),
    )
    _best = _fits.row(0, named=True)
    mo.callout(
        mo.md(
            f"**Suggested:** {_best['name']}, the cheapest {maker_picker.value} model that fits. "
            f"About **${_best['monthly_cost']:,.2f} a month**, so the budget left covers "
            f"**{_best['months_covered']:,.0f} months**. *Based on price only, not quality.*"
        ),
        kind="success",
    )
    return


@app.cell
def _(alt, budget_left, costs, maker_picker, mo):
    _chart = alt.Chart(costs).mark_bar().encode(
        x=alt.X("monthly_cost:Q", title="Estimated cost per month ($)"),
        y=alt.Y("name:N", sort="x", title=None),
        color=alt.Color(
            "fits_budget:N",
            title="Fits budget left",
            scale=alt.Scale(domain=[True, False], range=["#2a9d8f", "#e76f51"]),
        ),
        tooltip=["name", "monthly_cost", "months_covered"],
    )
    chart_view = mo.ui.altair_chart(_chart)
    mo.vstack([
        mo.md(f"### {maker_picker.value} models: cost per month vs. ${budget_left:,.0f} left"),
        chart_view,
        mo.md(
            "*Model prices: OpenRouter API (openrouter.ai/api/v1/models). "
            "Budgets and expenses: BabsonAI Labs database (generated data).*"
        ),
    ])
    return (chart_view,)


@app.cell
def _(chart_view, costs, mo):
    _picked = chart_view.value
    mo.vstack([
        mo.md("**The 10 cheapest models.** Click a bar to see that model's numbers. Click an empty spot to show the top 10 again."),
        _picked if len(_picked) > 0 else costs.head(10),
    ])
    return

@app.cell
def _(mo, pl, project_picker, projects):
    import csv

    def spent_by_loop(project_id):
        """Add up one project's expenses straight from the CSV file with a loop, without SQL."""
        total = 0
        with open(mo.notebook_dir() / "db" / "data" / "expenses.csv") as f:
            for row in csv.DictReader(f):
                if int(row["project_id"]) == project_id:
                    total += float(row["amount"])
        return total

    _row = projects.filter(pl.col("name") == project_picker.value)
    _sql_spent = _row["spent"][0]
    _loop_spent = spent_by_loop(_row["project_id"][0])
    _agree = abs(_sql_spent - _loop_spent) < 0.01
    mo.md(
        f"**Check:** spent on {project_picker.value}: SQL join ${_sql_spent:,.2f}, "
        f"Python loop ${_loop_spent:,.2f} → {'✅ they agree' if _agree else '❌ they differ'}"
    )
    return



if __name__ == "__main__":
    app.run()
