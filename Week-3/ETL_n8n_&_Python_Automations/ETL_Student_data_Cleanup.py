# Import libraries
import os
import json
import pandas as pd

from openai import OpenAI
from dotenv import load_dotenv


# ------------------------------------------
# STEP 1: LOAD OPENAI API KEY
# ------------------------------------------

load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")


# ------------------------------------------
# STEP 2: DEFINE FILE NAMES
# ------------------------------------------

INPUT_FILE = "student_enrollment_raw.csv"

VALID_FILE = "Py_ETL_Valid_Student_Records.csv"

INVALID_FILE = "Py_ETL_Invalid_Student_Records.csv"


# ------------------------------------------
# STEP 3: DEFINE CLEANUP PROMPT
# ------------------------------------------

CLEANUP_PROMPT = """
You are an expert Data Cleaning and ETL Assistant.

Clean and validate student enrollment records.

Follow these cleanup rules:

1. Remove leading and trailing whitespace.

2. Convert student names to Title Case.
   Example: MANOJ K -> Manoj K.

3. Validate email addresses:
   - Convert valid emails to lowercase.
   - Email must contain a username, @ symbol,
     domain name, and domain extension.
   - Missing or empty email -> "".
   - Invalid or incomplete email -> "Invalid".
   - Do not invent email domains.

4. Validate phone numbers:
   - Phone must contain exactly 10 digits.
   - Missing or empty phone -> "".
   - Invalid phone -> "Invalid".

5. Standardize course names:
   - python -> Python
   - ml -> Machine Learning
   - machine learning -> Machine Learning
   - data science -> Data Science
   - Missing course -> "".
   - Unknown course -> "Invalid".

6. Standardize Fee_Paid:
   - yes -> Yes
   - no -> No
   - Missing value -> "".
   - Unknown value -> "Invalid".

7. Standardize city names to Title Case.
   - Missing city -> "".
   - Invalid city -> "Invalid".

8. Convert Enrolled_Date:
   - Input format: DD-MM-YYYY.
   - Output format: YYYY-MM-DD.
   - Missing date -> "".
   - Invalid date -> "Invalid".

9. Validate Student_ID:
   - Valid format: STU followed by four digits.
   - Preserve valid IDs.
   - Missing ID -> "".
   - Invalid ID -> "Invalid".

10. Missing or empty column values:
    - Replace with "".
    - Never return null.

11. Invalid non-empty values:
    - Replace with "Invalid".

12. Data integrity:
    - Preserve all eight original columns.
    - Preserve record order.
    - Do not invent missing information.
    - Do not remove any input records.
    - Do not filter or deduplicate records.
    - Python will handle filtering and duplicates.

Return only valid JSON:

{
  "cleaned_records": [
    {
      "Student_ID": "",
      "Name": "",
      "Email": "",
      "Phone": "",
      "Course": "",
      "Fee_Paid": "",
      "City": "",
      "Enrolled_Date": ""
    }
  ]
}

Return exactly one cleaned record per input record.
Do not include explanations or Markdown.
"""


# ------------------------------------------
# STEP 4: EXTRACT DATA USING PANDAS
# ------------------------------------------

print("\nStarting Student ETL Pipeline...")

# Read CSV and preserve values as strings
df = pd.read_csv(
    INPUT_FILE,
    dtype=str,
    keep_default_na=False
)

# Remove surrounding whitespace from column names
df.columns = df.columns.str.strip()

# Define required headers
columns = [
    "Student_ID",
    "Name",
    "Email",
    "Phone",
    "Course",
    "Fee_Paid",
    "City",
    "Enrolled_Date"
]

# Verify required columns
missing_columns = set(columns) - set(df.columns)

if missing_columns:
    raise ValueError(f"Missing columns: {missing_columns}")

# Keep original columns in the correct order
df = df[columns]

print(f"Total input records: {len(df)}")


# ------------------------------------------
# STEP 5: TRANSFORM DATA USING OPENAI
# ------------------------------------------

# Convert DataFrame into JSON records
student_records = df.to_dict(orient="records")

# Send records to OpenAI
response = client.responses.create(
    model=MODEL,
    instructions=CLEANUP_PROMPT,
    input=(
        "Clean these student records and return the result as JSON only:\n"
        + json.dumps(student_records, ensure_ascii=False)
    ),
    text={
        "format": {
            "type": "json_object"
        }
    }
)

# Convert OpenAI response into Python dictionary
result = json.loads(response.output_text)

# Extract cleaned student records
cleaned_records = result["cleaned_records"]

# Verify OpenAI returned the correct number of records
if len(cleaned_records) != len(df):
    raise ValueError(
        "OpenAI returned an incorrect number of records."
    )

# Verify each cleaned record has the correct fields
for record in cleaned_records:
    if (
        not isinstance(record, dict)
        or set(record.keys()) != set(columns)
        or any(not isinstance(record[col], str) for col in columns)
    ):
        raise ValueError("OpenAI returned an invalid record structure.")

# Convert cleaned records into DataFrame
clean_df = pd.DataFrame(cleaned_records, columns=columns)

print("OpenAI data cleanup completed.")


# ------------------------------------------
# STEP 6: REMOVE DUPLICATES
# ------------------------------------------

# Only valid Student_ID values participate in deduplication
valid_ids = clean_df["Student_ID"].str.fullmatch(r"STU\d{4}")

# Mark repeated valid Student_ID values
duplicate_mask = (
    valid_ids
    & clean_df["Student_ID"].duplicated(keep="first")
)

duplicates_removed = int(duplicate_mask.sum())

# Remove duplicates
clean_df = clean_df.loc[~duplicate_mask].copy()


# ------------------------------------------
# STEP 7: FILTER UNPAID STUDENTS
# ------------------------------------------

# Exclude records where Fee_Paid is No
filtered_mask = clean_df["Fee_Paid"] == "No"

filtered_records = int(filtered_mask.sum())

clean_df = clean_df.loc[~filtered_mask].copy()


# ------------------------------------------
# STEP 8: SEPARATE VALID AND INVALID RECORDS
# ------------------------------------------

# A record is invalid if any field is blank or "Invalid"
invalid_mask = clean_df.isin(["", "Invalid"]).any(axis=1)

# Separate valid records
valid_df = clean_df.loc[~invalid_mask].copy()

# Separate invalid records
invalid_df = clean_df.loc[invalid_mask].copy()


# ------------------------------------------
# STEP 9: LOAD DATA INTO CSV FILES
# ------------------------------------------

# Save valid records with headers
valid_df.to_csv(
    VALID_FILE,
    index=False,
    encoding="utf-8-sig"
)

# Save invalid records with headers
invalid_df.to_csv(
    INVALID_FILE,
    index=False,
    encoding="utf-8-sig"
)


# ------------------------------------------
# STEP 10: PRINT ETL SUMMARY
# ------------------------------------------

print("\n========== ETL SUMMARY ==========")

print(f"Input Records      : {len(df)}")
print(f"Duplicates Removed : {duplicates_removed}")
print(f"Filtered Records   : {filtered_records}")
print(f"Valid Records      : {len(valid_df)}")
print(f"Invalid Records    : {len(invalid_df)}")

print("\nOutput Files Created:")

print(f"1. {VALID_FILE}")
print(f"2. {INVALID_FILE}")

print("\nETL Pipeline Completed Successfully!")