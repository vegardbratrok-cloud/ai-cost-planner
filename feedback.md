# Feedback from class demo (12/16)

## What happened in class
I showed the AI Cost Planner to my group. We did not try an input during the demo, and I was not asked any questions. My group gave me the two pieces of feedback below.

## The input (tried after class, on 12/16)
Since we did not try an input in class, I tried one myself afterwards, the same one my tester Will used.
- **Input:** Review Summarizer, openai, "Summarize 400 emails per month!"
- **What I predicted:** 400 items a month, a few hundred tokens in per email and fewer tokens out, and most OpenAI models fitting the budget left.
- **What the product showed:** 400 items a month, about 500 tokens in and 100 tokens out per item. It suggested OpenAI: gpt-oss-20b (batch), the cheapest OpenAI model that fits, at about $0.01 a month. The prediction was right: the item count matched exactly, and the token estimates were a little lower than in Will's test (600 in, 150 out), which shows the AI's estimates can vary a bit from run to run.

## Questions I was asked
None.

## Feedback from my group
The feedback was given as suggestions, not as "I would want" sentences:
1. "Use CSS to make it more visually appealing."
2. "Make the table show the top 10 by default."

## What I changed
1. Added `custom.css` with colors and spacing for the title, headings and button (commit "final: add CSS to make the app more visually appealing").
2. The table now shows the 10 cheapest models by default; clicking a bar still shows that model (commit "final: show the 10 cheapest models in the table by default").
