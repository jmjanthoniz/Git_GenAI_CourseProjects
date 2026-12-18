"""Week 2 Day 3: LangChain prompts and a LangSmith-friendly run summary."""

# Import the tools used for API calls, loading keys, files, and timing.
from pathlib import Path
from time import perf_counter
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Load OpenAI and LangSmith environment variables from local .env.
# LangSmith tracing is enabled by the .env variables, not by code.
load_dotenv()

# Create the language model using the API key from the environment.
llm = ChatOpenAI(model="gpt-4o-mini")

# Three prompts required by the assignment.
prompts = [
    "What is Python? Explain in one sentence.",
    "List five benefits of Artificial Intelligence.",
    "Explain how LangChain works with examples.",
]

# Save all text files beside traced_app.py, regardless of terminal folder.
output_folder = Path(__file__).resolve().parent

# Collect one record per prompt for the final summary.
summary = []

for number, prompt in enumerate(prompts, start=1):
    print(f"\nRun {number}: {prompt}")
    start_time = perf_counter()  # Start timing before the API request.

    try:
        # Send the prompt. LangSmith traces this automatically if enabled.
        response = llm.invoke(prompt)
        seconds = perf_counter() - start_time

        # Read actual token usage reported by the model.
        usage = response.usage_metadata or {}
        input_tokens = usage.get("input_tokens")
        output_tokens = usage.get("output_tokens")
        total_tokens = usage.get("total_tokens")

        # Save the answer and individual performance measurements.
        filename = output_folder / f"prompt_{number}.txt"
        filename.write_text(
            f"Prompt {number}:\n{prompt}\n\n"
            f"Response:\n{response.content}\n\n"
            f"Time taken: {seconds:.2f} seconds\n"
            f"Input tokens: {input_tokens if input_tokens is not None else 'N/A'}\n"
            f"Output tokens: {output_tokens if output_tokens is not None else 'N/A'}\n"
            f"Total tokens: {total_tokens if total_tokens is not None else 'N/A'}\n",
            encoding="utf-8",
        )
        print(f"Response saved to {filename.name}")
        status = "Success"

    except Exception as error:
        # Keep a failed prompt in the summary without inventing token data.
        seconds = perf_counter() - start_time
        total_tokens = None
        status = "Failed"
        print(f"Run {number} failed: {error}")

    summary.append({
        "number": number,
        "prompt": prompt,
        "time": seconds,
        "tokens": total_tokens,
        "status": status,
    })

# Create the complete terminal summary and a matching text file.
lines = [
    "=" * 92,
    "FINAL EXECUTION SUMMARY",
    "Project: caie-week2",
    "=" * 92,
    f"{'Run':<6}{'Prompt':<45}{'Time':<12}{'Tokens':<12}{'Status'}",
    "-" * 92,
]

for item in summary:
    # Trim only the displayed prompt, not the prompt sent to the model.
    short_prompt = item["prompt"][:42]
    token_text = str(item["tokens"]) if item["tokens"] is not None else "N/A"
    lines.append(
        f"{item['number']:<6}{short_prompt:<45}"
        f"{item['time']:.2f}s{'':<7}"
        f"{token_text:<12}{item['status']}"
    )

lines.append("-" * 92)

# Add only known token counts, so missing values are not treated as zero.
valid_results = [item for item in summary if item["tokens"] is not None]
if valid_results:
    total_used = sum(item["tokens"] for item in valid_results)
    expensive = max(valid_results, key=lambda item: item["tokens"])
    lines.append(f"Total Tokens Used (reported runs): {total_used}")
    lines.append(f"Most Expensive Prompt by Tokens: Run {expensive['number']}")
    lines.append(f"Tokens Used by Run {expensive['number']}: {expensive['tokens']}")
    if len(valid_results) != len(summary):
        lines.append("Note: Some runs have unavailable token totals.")
else:
    lines.append("Total Tokens Used: N/A")
    lines.append("Most Expensive Prompt by Tokens: N/A")

lines.append("=" * 92)
final_summary = "\n".join(lines) + "\n"
print("\n" + final_summary)

# Keep the final summary for screenshots, review, and GitHub submission.
summary_file = output_folder / "prompt_summary.txt"
summary_file.write_text(final_summary, encoding="utf-8")
print(f"Summary saved to {summary_file.name}")
