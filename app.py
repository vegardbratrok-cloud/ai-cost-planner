import marimo

app = marimo.App()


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
        result = result.with_columns(pl.col("spent").fill_null(0))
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
    workload = mo.ui.text_area(
        placeholder="e.g. Summarize 400 customer reviews a month",
        label="Describe the AI work",
    ).form(submit_button_label="Estimate cost")
    mo.vstack([project_picker, workload])
    return project_picker, workload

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


if __name__ == "__main__":
    app.run()
