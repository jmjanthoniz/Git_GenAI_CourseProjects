# pip install langchain langchain-openai python-dotenv
# Step 1: Import required libraries
import os   #Reads environment variables
import argparse # Parses command-line arguments

# LangChain integration with OpenAI
from langchain_openai import ChatOpenAI

# Load API key from the .env file
#How it will works
#Python reads your .env file.
#It loads OPENAI_API_KEY.
#The program accesses the key using os.getenv().

from dotenv import load_dotenv


# Step 2: Load environment variables
load_dotenv()


# Step 3: Define the prompt
# This tells the AI exactly what response we expect.
PROMPT = (
    "Give me exactly 5 healthy breakfast ideas. "
    "Each breakfast should include nutritious ingredients "
    "such as whole grains, protein, fruit, or vegetables. "
    "Format the response as a numbered list from 1 to 5 in the form of table "
    "Write only one idea per line. "
    "Do not include an introduction or conclusion."
)


# Step 4: Create a function to initialize the AI model
def get_llm(temperature=0.7):

    # Read the API key from environment variables
    api_key = os.getenv("OPENAI_API_KEY")

    # Check if the API key is available
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Check your .env file."
        )

    # Read the model name from the environment
    model_name = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    # Initialize the ChatOpenAI model
    # temperature: Controls response randomness and is supported by ChatOpenAI.
    llm = ChatOpenAI(
        model=model_name,
        temperature=temperature
    )

    return llm


# Step 5: Create a function to generate breakfast ideas
def generate_breakfast(llm, show_raw=False):

    # Send the prompt to OpenAI using LangChain
    response = llm.invoke(PROMPT)

    # Display the complete AIMessage object if requested
    if show_raw:
        print("\n--- RAW AI MESSAGE ---")
        print(response)
        print("--- END RAW AI MESSAGE ---\n")

    # Extract only the text from the AI response
    # The response is an AIMessage object, not a plain string.
    if isinstance(response.content, str):
        breakfast_ideas = response.content.strip()
    else:
        # Handle responses containing multiple content blocks
        breakfast_ideas = response.text.strip()

    # Return the formatted breakfast ideas
    return breakfast_ideas


# Step 6: Read optional arguments from the terminal
parser = argparse.ArgumentParser()

# Number of times to generate breakfast ideas
parser.add_argument(
    "--runs",
    type=int,
    default=3
)

# Control the randomness of AI responses
parser.add_argument(
    "--temperature",
    type=float,
    default=0.7
)

# Optional: Display the complete AI response
parser.add_argument(
    "--raw",
    action="store_true"
)

args = parser.parse_args()


# Step 7: Validate user inputs
if args.runs < 1:
    parser.error("--runs must be at least 1")

if not 0 <= args.temperature <= 2:
    parser.error("--temperature must be between 0 and 2")


# Step 8: Initialize the AI model
llm = get_llm(temperature=args.temperature)


# Step 9: Store the generated results
results = []


# Step 10: Execute the prompt based on the number of runs
for i in range(args.runs):

    print(f"\n========== RUN {i + 1} ==========\n")

    # Generate breakfast ideas
    # Print the raw AIMessage only during the first run
    ideas = generate_breakfast(
        llm,
        show_raw=(args.raw and i == 0)
    )

    # Store the output for comparison
    results.append(ideas)

    # Print only the breakfast ideas
    print(ideas)


# Step 11: Compare results if executed multiple times
if args.runs >= 3:

    # Check whether all generated outputs are identical
    identical = all(
        result == results[0]
        for result in results[1:]
    )

    print("\n========== FINAL SUMMARY ==========")

    print(f"Total Runs: {args.runs}")

    print(f"Temperature: {args.temperature}")

    print(f"Identical Results: {identical}")

    if identical:
        print("Conclusion: All runs produced identical results.")
    else:
        print("Conclusion: The generated results were different.")