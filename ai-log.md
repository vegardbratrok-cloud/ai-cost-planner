| Date | What the agent gave me | What I changed | How I knew | Commit/cell |
|------|------------------------|----------------|------------|-------------|

| 12/9 | load_models.py kept all models, incl. image models | Added a filter: only models whose output is text | Nano Banana 3 showed $30/M output on openrouter.ai but $7.50 in my CSV; the API has a separate image_output price | (this commit) |

| 12/11 | Agent suggested gpt-4o-mini for the AI step | Changed to deepseek/deepseek-v4.1-flash-1017 | The class OpenRouter key only works for that model | (commit "use the class model") |

| 12/12 | Check cell compared spent from SQL with the loop | Cast budget and spent to Float64 after the join | App crashed on Render; Logs showed TypeError Decimal - float | (commit "fix check cell") |

| 12/12 | Agent wrote the clickable chart (Going further) | (what you changed, or "kept as is") | (how you tested it: clicked bars on Mac and phone) | (commit "going further") |

| 12/12 | Agent's chart sorted cheapest first on a normal axis | Log scale + suggestion box | My tester Will thought there were no bars and asked for a recommended model | (commit "changes after Will's test") |

## Agent suggestions I kept
- Hide free models (price 0): free models have strict usage limits, so a client project can't rely on them.
- "Model maker" dropdown: hundreds of models make the chart unreadable; a lead usually compares models from one maker.