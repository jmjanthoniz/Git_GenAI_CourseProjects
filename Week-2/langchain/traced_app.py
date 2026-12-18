# Step 1: Import required libraries
from pathlib import Path
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Step 2: Load API keys from .env
load_dotenv()

# Step 3: Initialize the OpenAI model
llm = ChatOpenAI(model="gpt-4o-mini")

# Step 4: Define three prompts
prompts = [
    "What is Python? Explain in one sentence.",
    "List five benefits of Artificial Intelligence.",
    "Explain how LangChain works with examples."
]

# Step 5: Define the output folder
output_folder = Path(__file__).resolve().parent

# Step 6: Process each prompt
for number, prompt in enumerate(prompts, start=1):

    print(f"\nRun {number}")
    print(f"Prompt: {prompt}")

    try:
        # Send prompt to OpenAI
        response = llm.invoke(prompt)

        # Get AI-generated response
        answer = response.content

        # Display response
        print(f"Response: {answer}")

        # Create filename based on prompt number
        filename = output_folder / f"prompt_{number}.txt"

        # Save prompt and response into a text file
        filename.write_text(
            f"Prompt {number}:\n{prompt}\n\n"
            f"Response:\n{answer}\n",
            encoding="utf-8"
        )

        print(f"Saved output to: {filename.name}")

    except Exception as error:
        # Display any error
        print(f"Run {number} failed: {error}")

    print("-" * 50)

print("\nFinished processing all prompts.")