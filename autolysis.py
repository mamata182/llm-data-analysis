# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "pandas",
#     "numpy",
#     "matplotlib",
#     "seaborn",
#     "requests"
# ]
# ///

import sys
import os
import time
import requests
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


# =========================
# LLM CALL (OpenRouter)
# =========================
def ask_llm(prompt, retries=3):
    api_key = os.getenv("AI_PROXY_TOKEN")
    if not api_key:
        raise ValueError("AI_PROXY_TOKEN not set in environment")

    url = "https://openrouter.ai/api/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "openai/gpt-4o-mini",
        "messages": [
            {"role": "system", "content": "You are a professional data analyst."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.3
    }

    for _ in range(retries):
        try:
            r = requests.post(url, headers=headers, json=payload, timeout=60)
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"]
        except Exception:
            pass
        time.sleep(2)

    return "LLM analysis failed."


# =========================
# ANALYSIS FUNCTION
# =========================
def analyze_dataset(csv_path):

    # -------- OUTPUT FOLDER --------
    output_dir = os.path.dirname(csv_path)
    if output_dir == "":
        output_dir = "."

    def out(name):
        return os.path.join(output_dir, name)

    # -------- LOAD CSV --------
    try:
        df = pd.read_csv(csv_path, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(csv_path, encoding="latin-1")
    except Exception as e:
        print("Error loading CSV:", e)
        sys.exit(1)

    shape = df.shape
    columns = df.columns.tolist()
    dtypes = df.dtypes.astype(str)
    missing = df.isnull().sum()

    numeric_cols = df.select_dtypes(include=['number']).columns
    categorical_cols = df.select_dtypes(include=['object']).columns

    numeric_summary = (
        df[numeric_cols].describe().round(2).to_string()
        if len(numeric_cols) > 0 else "No numeric columns"
    )

    # =========================
    # CREATE CHARTS
    # =========================

    # Correlation heatmap
    if len(numeric_cols) > 1:
        corr = df[numeric_cols].corr()
        plt.figure(figsize=(6,5))
        sns.heatmap(corr, cmap="coolwarm")
        plt.title("Correlation Matrix")
        plt.tight_layout()
        plt.savefig(out("correlation.png"))
        plt.close()

    # Distribution chart
    if len(numeric_cols) > 0:
        col = numeric_cols[0]
        plt.figure(figsize=(6,4))
        sns.histplot(df[col], kde=True)
        plt.title(f"Distribution of {col}")
        plt.tight_layout()
        plt.savefig(out("distribution.png"))
        plt.close()

    # Category chart
    if len(categorical_cols) > 0:
        col = categorical_cols[0]
        top = df[col].value_counts().head(10)
        plt.figure(figsize=(6,4))
        sns.barplot(x=top.values, y=top.index)
        plt.title(f"Top categories of {col}")
        plt.tight_layout()
        plt.savefig(out("categories.png"))
        plt.close()

    # =========================
    # PREPARE LLM PROMPT
    # =========================
    preview = df.head(5).to_string()

    prompt = f"""
You are analyzing a dataset.

DATASET INFO:
Rows: {shape[0]}, Columns: {shape[1]}

Columns:
{columns}

Data types:
{dtypes.to_string()}

Missing values:
{missing.to_string()}

Numeric summary:
{numeric_summary}

Sample rows:
{preview}

Write a professional Markdown report with:

1. Dataset overview
2. Key patterns or anomalies
3. What the charts likely show
4. Practical insights
5. Suggested next steps

Make it sound like a data story, not bullet notes.
"""

    print("Calling LLM to generate narrative...")
    story = ask_llm(prompt)

    # =========================
    # WRITE README IN DATASET FOLDER
    # =========================
    with open(out("README.md"), "w", encoding="utf-8") as f:
        f.write("# Automated Data Analysis Report\n\n")
        f.write(story)
        f.write("\n\n## Generated Charts\n")
        f.write("- correlation.png\n")
        f.write("- distribution.png\n")
        f.write("- categories.png\n")

    print(f"✅ Analysis complete. Files saved in: {output_dir}")


# =========================
# MAIN
# =========================
def main():
    if len(sys.argv) < 2:
        print("Usage: python autolysis.py <dataset.csv>")
        sys.exit(1)

    analyze_dataset(sys.argv[1])


if __name__ == "__main__":
    main()
