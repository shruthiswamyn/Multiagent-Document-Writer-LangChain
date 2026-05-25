import os
import re
import unicodedata
from dotenv import load_dotenv
from openai import OpenAI
from fpdf import FPDF

# Load environment variables
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def query_openai(prompt, model="gpt-4o-mini"):
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content

def sanitize_filename(text):
    return re.sub(r'[^A-Za-z0-9_]+', '_', text)[:50]

def normalize_text(text):
    # Replace smart quotes and normalize to ASCII
    text = text.replace("’", "'").replace("“", '"').replace("”", '"').replace("–", "-")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")

def researcher(topic):
    research_prompt = f"""
    Provide a brief, objective summary of the main product, tool, or feature mentioned in the query.
    Focus on capabilities, setup requirements, dependencies, and official links.
    Query: {topic}
    """
    return query_openai(research_prompt)

def task_breaker(user_query):
    task_prompt = f"""
    Break down the query into a clear, logical, step-by-step plan.
    Query: {user_query}
    """
    return query_openai(task_prompt)

def writer_agent(user_query, steps, research_output):
    writer_prompt = f"""
    Write a comprehensive technical guide in Markdown format.
    Include introduction, step-by-step guide, and conclusion.
    Add image references starting with /screenshots.
    Query: {user_query}
    Steps: {steps}
    Research context: {research_output}
    """
    return query_openai(writer_prompt)

def save_outputs(user_query, guide_output):
    filename_base = sanitize_filename(user_query)
    os.makedirs("guides", exist_ok=True)

    # Save Markdown
    md_path = f"guides/{filename_base}.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(guide_output)

    # Save PDF
    pdf_path = f"guides/{filename_base}.pdf"
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("helvetica", size=12)

    in_code_block = False

    for line in guide_output.splitlines():
        line = normalize_text(line)

        # Detect code block markers
        if line.strip().startswith("```"):
            in_code_block = not in_code_block
            continue

        if line.strip().startswith("!["):
            # Extract image path
            start = line.find("(/screenshots") + 1
            end = line.find(")", start)
            img_path = line[start:end].lstrip("/")
            if os.path.exists(img_path):
                pdf.image(img_path, w=150)
            else:
                pdf.multi_cell(0, 10, f"[Image not found: {img_path}]")
        else:
            try:
                if in_code_block or len(line) > 150 or "http" in line:
                    pdf.set_font("courier", size=10)
                    pdf.cell(0, 10, line[:200], new_x="LMARGIN", new_y="NEXT")
                    pdf.set_font("helvetica", size=12)
                else:
                    pdf.multi_cell(0, 10, line)
            except Exception:
                pdf.cell(0, 10, line[:200], new_x="LMARGIN", new_y="NEXT")

    pdf.output(pdf_path)
    print(f"\n✅ Guide saved to {md_path} and {pdf_path}")

if __name__ == "__main__":
    user_query = input("Enter your query: ")

    print("\n🔎 Researching...")
    research_output = researcher(user_query)
    print(research_output)

    print("\n📝 Breaking down tasks...")
    steps_output = task_breaker(user_query)
    print(steps_output)

    print("\n📖 Writing technical guide...")
    guide_output = writer_agent(user_query, steps_output, research_output)
    print(guide_output)

    save_outputs(user_query, guide_output)
