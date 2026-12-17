# AI Cost Planner for BabsonAI Labs

## The Plan

This project builds on my BabsonAI Labs DuckDB database into a small tool that helps project leads estimate the monthly cost of running an LLM-powered feature and compare it with the project's remaining budget. BabsonAI Labs builds each app and runs it for the client during the project, and what it spends on the project, including the model costs, comes out of the project budget.

**1. Who will use it?**
A project lead at BabsonAI Labs deciding which models to consider for an active or planned project. My friend Will, from the MSF program, will try it.

**2. What they choose and see.**
The user selects one of the active or planned LLM-app projects. They then describe the expected workload, for example "Summarize 400 reviews a month." The app shows the workload assumptions, the project's remaining budget, and a table and Altair bar chart of estimated monthly costs by model, highlighting models where one month of usage fits within the remaining budget.

**3. Real data.**
The new `models` table stores one row per model, with its ID, name, context length, and input and output prices per token. A Python script in `db/` loads it from OpenRouter's public models list: https://openrouter.ai/api/v1/models. I noticed that the prices are stored as text, per token. I also noticed that some models, like Tinsel Alpha, cost "0".

**4. Tables and join.**
The app joins `projects` to `expenses` on `project_id`, using a `LEFT JOIN` so a planned project with no expenses still appears, then subtracts total spending from its budget. A separate query reads prices from `models` to calculate each model's estimated monthly cost.

**5. AI step.**
A model called through OpenRouter turns the workload description into three numbers: items per month, estimated input tokens per item, and estimated output tokens per item. The app displays those assumptions and multiplies them by each model's stored prices. The user can describe the work in terms they already understand, and the model estimates the token counts they wouldn't know.

## How to use it

**Open the product:** https://ai-cost-planner.onrender.com
**Walkthrough video:** https://babson.webex.com/babson/ldr.php?RCID=d37da04c2b00a1ae1f84862f0d5c4913

You lead an LLM-app project at BabsonAI Labs and need to pick an AI model your budget can pay for. Pick your project and a model maker, describe the monthly work in a sentence, such as "Summarize 400 reviews a month", and click **Estimate cost**. You will see what each model would cost per month, which ones fit the budget you have left (green), and a suggested model. Click a bar to see that model's numbers.

The free plan on Render sleeps when nobody has used it for a while, so the first visit can take about a minute to load.

To run it on your own computer instead, from the root folder: `uv sync`, then `export OPENROUTER_API_KEY="<your key>"`, then `uv run python db/build.py` and `uv run marimo run app.py`.

**Where the data comes from:** model prices are real, from OpenRouter's public models list (https://openrouter.ai/api/v1/models), downloaded by `db/load_models.py`. The projects, expenses and other tables keep the generated data from my database project.

## The person who tried it

Will, a student in Babson's MSF program, who is not in this course. I asked him to imagine leading an AI project and picking a model within the budget left. He chose the Review Summarizer project and OpenAI models, and typed "Summarize 400 emails per month!". The AI turned it into 400 items a month, about 600 tokens in and 150 out per item. At first he thought there were no bars in the chart, because the cheapest models' bars are too small to see next to the expensive ones. Then he found them and clicked one to see its numbers in the table. He said he would trust the numbers, and asked: could it recommend a model for the task? After his test I added a suggestion box above the chart that names the cheapest model that fits the budget left, how much it costs a month, and how many months the budget covers. It is based on price only, not on quality. The tiny bars are still there: a log scale would fix them, and that is my next change.

In the class demo, classmates suggested making it more visually appealing and showing the top 10 models by default, so I added a CSS file and limited the table to the 10 cheapest models (see feedback.md)

## How I know these numbers are right

**The check that runs.** The last cell of [`app.py`](https://github.com/vegardbratrok-cloud/ai-cost-planner/blob/main/app.py) takes the amount spent on the chosen project, as the SQL join gives it, and computes it again without SQL: a Python loop reads `db/data/expenses.csv` row by row and adds up the amounts for that project. The app shows both numbers and ✅ if they agree to the cent. They agree for all five projects, including Contract Q&A, where both are $0.00 because it has no expenses yet.

**Other checks I did:**
- I confirmed that the join returns all five open LLM-app projects, including Contract Q&A, which has no expenses yet, while excluding completed projects.
- I checked the model prices against OpenRouter and confirmed that Muse Ember 1.1 is free in both.
- I worked out monthly costs with a calculator (items × input tokens × input price ÷ 1,000,000 + items × output tokens × output price ÷ 1,000,000), and they match what the app shows.

## My SQL join and my AI step

**The join** ([cell `budget_left_per_project` in app.py](https://github.com/vegardbratrok-cloud/ai-cost-planner/blob/main/app.py)):

```sql
SELECT p.project_id, p.name, p.client_name, p.status, p.budget,
       SUM(e.amount) AS spent
FROM projects AS p
LEFT JOIN expenses AS e ON e.project_id = p.project_id
WHERE p.category = 'LLM app' AND p.status <> 'done'
GROUP BY p.project_id, p.name, p.client_name, p.status, p.budget
ORDER BY p.name
```

The query gives the project lead the budget and how much has been spent for each open LLM-app project, and Python subtracts the two to show how much is left. I used a `LEFT JOIN` because otherwise projects with no expenses, like Contract Q&A, would be left out. For these projects, `SUM(e.amount)` returns `NULL`, which Python replaces with zero using `fill_null(0)`. I also converted budget and spent to floats, because the database stores them as Decimal and my check loop uses floats, and Python can't subtract one from the other. I found this error in the Render logs.

**The AI step** ([cell `workload_to_numbers` in app.py](https://github.com/vegardbratrok-cloud/ai-cost-planner/blob/main/app.py)):

The user describes what they want to use the AI for, and the model returns three numbers in JSON format: monthly requests, input tokens per request, and output tokens per request. This is useful because a project lead might have no idea how many tokens they need. The agent first suggested gpt-4o-mini, but I used deepseek/deepseek-v4.1-flash-1017 because that is the one our class API key allows. These three numbers are then used in the cost query as ? parameters. The user can also see what the AI assumed, in case it misunderstood something.

## The verification question

The AI first included all models, even those that create images. When I checked Nano Banana 3 on OpenRouter, the price was $30 per million output tokens, while my CSV showed $7.50. I found out that images have a separate price. Since my app is meant for tasks like summarizing reviews, I changed the code to only include models that return text. See the commit: https://github.com/vegardbratrok-cloud/ai-cost-planner/commit/d8ebdba93c644ac0171c6727e50bf11e8ab4bda0

The rest of what I changed or rejected is in [ai-log.md](ai-log.md). Parts of the code were written with an AI coding agent. The log says which.

## Going further

I made it so the user can click on a bar in the chart and only see that model's numbers in the table below. I used `mo.ui.altair_chart` so Python can see which bar the user clicked through `chart_view.value`. Will found and used this feature when he tested the app. Next, I would use a log scale to make the cheaper models easier to see and take both price and quality into account when recommending a model.