# AI Cost Planner for BabsonAI Labs

## The Plan

This project builds on my BabsonAI Labs DuckDB database into a small tool that helps project leads estimate the monthly cost of running an LLM-powered feature and compare it with the project's remaining budget. BabsonAI Labs builds each app and runs it for the client during the project, and what it spends on the project, including the model costs, comes out of the project budget.

**1. Who will use it?**
A project lead at BabsonAI Labs deciding which models to consider for an active or planned project. My friend Will, from the MSF program, will try it.

**2. What they choose and see.**
The user selects one of the active or planned LLM-app projects. They then describe the expected workload, for example "Summarize 400 reviews a month." The app shows the workload assumptions, the project's remaining budget, and a table and Altair bar chart of estimated monthly costs by model, highlighting models where one month of usage fits within the remaining budget.

**3. Real data.**
The new `models` table stores one row per model, with its ID, name, context length, and input and output prices per token. A Python script in `db/` loads it from OpenRouter's public models list: https://openrouter.ai/api/v1/models. I noticed that the prices are stored as text, per token. I also noticed that some models, like Tinsel Alpha, cost "0".

Will, a student in Babson's MSF program, who is not in this course. I asked him to imagine leading an AI project and picking a model within the budget left. He chose the Review Summarizer project and OpenAI models, and typed "Summarize 400 emails per month!". The AI turned it into 400 items a month, about 600 tokens in and 150 out per item. At first he thought there were no bars in the chart, because the cheapest models' bars are too small to see next to the expensive ones. Then he found them and clicked one to see its numbers in the table. He said he would trust the numbers, and asked: could it recommend a model for the task? After his test I added a suggestion box above the chart that names the cheapest model that fits the budget left, how much it costs a month, and how many months the budget covers. It is based on price only, not on quality. The tiny bars are still there: a log scale would fix them, and that is my next change.

**4. Tables and join.**
The app joins `projects` to `expenses` on `project_id`, using a `LEFT JOIN` so a planned project with no expenses still appears, then subtracts total spending from its budget. A separate query reads prices from `models` to calculate each model's estimated monthly cost.

**5. AI step.**
A model called through OpenRouter turns the workload description into three numbers: items per month, estimated input tokens per item, and estimated output tokens per item. The app displays those assumptions and multiplies them by each model's stored prices. The user can describe the work in terms they already understand, and the model estimates the token counts they wouldn't know.

## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
