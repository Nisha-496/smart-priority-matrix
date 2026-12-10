# AI evaluation (4 December 2026)

A small manual check, not a benchmark. Model: `qwen2.5:3b` through Ollama on a laptop CPU, with the made-up demo project. Responses took about 25 to 50 seconds.

## First run: serious errors

| The model said | Truth |
|---|---|
| The login task blocks 3 other tasks | It blocks none; "Database design" blocks 3 |
| There are two critical risks | One Critical and one Medium |
| The risks have no mitigation plans | One had a plan |
| Mitigation: SQL Server tools, caching, clustering | None of these technologies were mentioned |

## Changes made

1. Send task **names** for "waiting on" and "must wait for" instead of ids.
2. Calculate key facts in code and put them in the request.
3. Risk summary: show facts from code first; model text is a short, labelled comment.
4. Mitigation: shorter, more restrictive instruction.
5. Show **verified facts** from the database next to every suggestion.
6. Code moves blocked tasks below tasks that can start.

## Second run

Better: the "blocking the most" question was answered correctly, and the risk facts were right. **Errors remain:**

- It called the login task "overdue" when it was due the next day (see `screenshots/11-ai-model.png`).
- It said documentation must wait for "Database design"; there is no such link.
- Some reasons were confused or generic.

## Conclusion

A 3B model is not reliable enough to trust on its own. The design handles this: scores and dependencies come from code, output is checked for shape and task ids, facts are shown beside the text, and only a person can change anything. The checks do **not** verify the sentences themselves.

## Possible next steps

Try a larger model, build a fixed set of questions with expected answers, and measure error rates before and after each prompt change.
