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


if __name__ == "__main__":
    app.run()
