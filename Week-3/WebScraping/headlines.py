# pip install requests beautifulsoup4
# Import requests to fetch website content
import requests

# Import BeautifulSoup to extract information from HTML
from bs4 import BeautifulSoup

# Import Pillow to generate PNG images
from PIL import Image, ImageDraw, ImageFont

# Import textwrap to format long text inside the image
import textwrap


# --------------------------------------------------
# Step 1: Define the news website URL
# --------------------------------------------------

URL = "https://www.bbc.com/news"


# --------------------------------------------------
# Step 2: Define browser User-Agent headers
# --------------------------------------------------

browser_headers = {

    # Google Chrome
    "chrome": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    },

    # Microsoft Edge
    "edge": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0"
    },

    # Mozilla Firefox
    "firefox": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"
    },

    # Apple Safari
    "safari": {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15"
    },

    # Opera
    "opera": {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 OPR/116.0.0.0"
    }
}


# --------------------------------------------------
# Step 3: Select the browser
# --------------------------------------------------

# Change this value to chrome, edge, firefox, safari, or opera
browser = "chrome"


# --------------------------------------------------
# Step 4: Configure HTTP request headers
# --------------------------------------------------

# Select browser headers and create a separate copy
headers = browser_headers.get(
    browser,
    browser_headers["chrome"]
).copy()

# Add additional HTTP headers
headers["Accept"] = (
    "text/html,application/xhtml+xml,"
    "application/xml;q=0.9,*/*;q=0.8"
)

headers["Accept-Language"] = "en-US,en;q=0.9"


# --------------------------------------------------
# Step 5: Fetch the news website
# --------------------------------------------------

try:

    # Send an HTTP GET request
    response = requests.get(
        URL,
        headers=headers,
        timeout=10
    )

    # Check whether the HTTP request was successful
    response.raise_for_status()

    print("Website fetched successfully.")
    print("HTTP Status Code:", response.status_code)

except requests.RequestException as error:

    # Display the error and stop execution
    print(f"Error fetching website: {error}")
    raise SystemExit(1)


# --------------------------------------------------
# Step 6: Parse the HTML content
# --------------------------------------------------

# Convert HTML content into a BeautifulSoup object
soup = BeautifulSoup(
    response.text,
    "html.parser"
)


# --------------------------------------------------
# Step 7: Find headline elements
# --------------------------------------------------

# Verify the selector using the browser Inspect tool.
# "h2" is a starting point and may need updating.
headline_elements = soup.select("h2")


# --------------------------------------------------
# Step 8: Extract unique headlines
# --------------------------------------------------

# Store headline text and corresponding HTML elements
headlines = []

# Track duplicate headlines
seen_headlines = set()

for element in headline_elements:

    # Extract headline text and remove whitespace
    headline = element.get_text(" ", strip=True)

    # Skip empty headlines
    if not headline:
        continue

    # Skip duplicate headlines
    if headline in seen_headlines:
        continue

    # Record the headline
    seen_headlines.add(headline)

    # Store the headline with its HTML element
    headlines.append((headline, element))

    # Stop after finding five headlines
    if len(headlines) == 5:
        break


# --------------------------------------------------
# Step 9: Print headlines in the terminal
# --------------------------------------------------

print("\nTop News Headlines:\n")

if headlines:

    for number, (headline, element) in enumerate(
        headlines,
        start=1
    ):

        print(f"{number}. {headline}")

else:

    print("No headlines found. Check the HTML selector.")


# --------------------------------------------------
# Step 10: Handle fewer than five headlines
# --------------------------------------------------

if len(headlines) < 5:

    print(
        f"\nOnly {len(headlines)} headlines were found."
    )


# --------------------------------------------------
# Step 11: Prepare evidence information
# --------------------------------------------------

# Define the PNG evidence file
evidence_file = "headlines_evidence.png"

# Create a list to store evidence text
evidence_lines = [

    "WEEK 3 - DAY 5 NEWS HEADLINES SCRAPER",

    "",

    f"Website: {URL}",

    f"Browser: {browser}",

    f"HTTP Status Code: {response.status_code}",

    "",

    "BROWSER REQUEST HEADERS:"
]


# Add HTTP request headers
for key, value in headers.items():

    evidence_lines.append(
        f"{key}: {value}"
    )


# Add headline section
evidence_lines.append("")
evidence_lines.append("EXTRACTED NEWS HEADLINES:")


# Add each headline and its HTML information
for number, (headline, element) in enumerate(
    headlines,
    start=1
):

    evidence_lines.append("")

    # Save headline number and text
    evidence_lines.append(
        f"Headline {number}: {headline}"
    )

    # Save HTML tag name
    evidence_lines.append(
        f"HTML Tag: {element.name}"
    )

    # Save HTML class information
    evidence_lines.append(
        f"HTML Class: {element.get('class', [])}"
    )

    # Save complete HTML element
    evidence_lines.append(
        f"HTML Element: {str(element)}"
    )


# Save total headline count
evidence_lines.append("")

evidence_lines.append(
    f"Total Headlines Found: {len(headlines)}"
)


# --------------------------------------------------
# Step 12: Format evidence text for the PNG image
# --------------------------------------------------

# Wrap long text so it fits inside the image
wrapped_lines = []

for line in evidence_lines:

    wrapped_lines.extend(
        textwrap.wrap(
            line,
            width=90,
            break_long_words=True
        ) or [""]
    )


# --------------------------------------------------
# Step 13: Configure PNG image dimensions
# --------------------------------------------------

# Set image width
image_width = 1200

# Set line height
line_height = 25

# Set padding
padding = 40

# Calculate image height based on evidence content
image_height = max(
    400,
    len(wrapped_lines) * line_height + padding * 2
)


# --------------------------------------------------
# Step 14: Create PNG image
# --------------------------------------------------

# Create a white background image
image = Image.new(
    "RGB",
    (image_width, image_height),
    "white"
)

# Create a drawing object
draw = ImageDraw.Draw(image)


# --------------------------------------------------
# Step 15: Configure image font
# --------------------------------------------------

# Try using Arial font
try:

    font = ImageFont.truetype(
        "arial.ttf",
        18
    )

except OSError:

    # Use default font if Arial is unavailable
    font = ImageFont.load_default()


# --------------------------------------------------
# Step 16: Write evidence information to the image
# --------------------------------------------------

# Start drawing from the top padding
y_position = padding

for line in wrapped_lines:

    # Draw each line of evidence text
    draw.text(
        (padding, y_position),
        line,
        fill="black",
        font=font
    )

    # Move to the next line
    y_position += line_height


# --------------------------------------------------
# Step 17: Save the PNG evidence image
# --------------------------------------------------

image.save(
    evidence_file,
    "PNG"
)


# --------------------------------------------------
# Step 18: Display completion message
# --------------------------------------------------

print(
    f"\nEvidence image saved successfully: {evidence_file}"
)