import requests
import time
import json
import re
import os
import base64
from dotenv import load_dotenv
from openpyxl import Workbook

load_dotenv()

# ================================
# GitHub Config
# ================================
token = os.getenv('GITHUB_TOKEN')

headers = {
    "Accept": "application/vnd.github.v3+json",
    "Authorization": f"token {token}"
}

GITHUB_API_BASE = "https://api.github.com"


# ================================
# PROMPTS
# ================================
PROMPTS = {
    "statement of_purpose_provided": """
TRUE if the README clearly explains the purpose or goal of the project.""",

    "simple how to use provided": """TRUE if basic usage instructions are provided (e.g., quick start, basic commands).""",

        "detailed how to use provided": """TRUE if detailed usage instructions are provided (e.g., configuration options, advanced features).""",
    "online tutorials provided": """TRUE if external tutorials (videos, blogs, courses) are linked.""",
    "readme with explanation": """TRUE if the README provides a clear explanation of the project (not just code or minimal text).""",
    
"how to_guide_provided": """
TRUE if step-by-step guides or detailed usage instructions are provided.
""",
"common_example_usage_provided": """

TRUE if example commands, scripts, or use cases are shown.
""",
"documentation_as_repo_provided": """

TRUE if the project provides documentation within the repository (e.g., docs/ folder, README sections, or wiki links).""",
"api_documentation_provided": """

TRUE if API documentation is available (e.g., endpoints, usage examples, or links to API docs like Swagger, Sphinx, or similar tools).
""",
    
}


# ================================
# LLM Evaluator
# ================================
class LLMEvaluator:
    def __init__(self, model_name):
        self.model = model_name
        self.url = "http://localhost:11434/api/generate"

    def evaluate(self, prompt):
        try:
            response = requests.post(
                self.url,
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False
                }
            )

            text = response.json().get("response", "")
            return self.parse_response(text)

        except Exception as e:
            print(f"LLM Error: {e}")
            return {"value": False, "confidence": 0}

    def parse_response(self, text):
        try:
            match = re.search(r"\{.*\}", text, re.DOTALL)
            if match:
                return json.loads(match.group(0))
        except:
            pass

        if "true" in text.lower():
            return {"value": True, "confidence": 50}

        return {"value": False, "confidence": 0}


# ================================
# GitHub README Fetch
# ================================
def get_file_content(owner, repo, filename):
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{filename}"
    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        return None

    data = response.json()

    if isinstance(data, list):
        return None

    content = data.get("content")
    encoding = data.get("encoding")

    if not content:
        return None

    if encoding == "base64":
        try:
            content = content.replace("\n", "")
            return base64.b64decode(content).decode("utf-8", errors="ignore")
        except:
            return None

    return content


# ================================
# Chunking
# ================================
def split_readme_into_chunks(readme, max_chars=2000):
    sections = readme.split("##")
    chunks = []

    current = ""
    for sec in sections:
        if len(current) + len(sec) < max_chars:
            current += sec
        else:
            if current:
                chunks.append(current)
            current = sec

    if current:
        chunks.append(current)

    return chunks


# ================================
# Prompt Builder
# ================================
def build_prompt(practice_name, chunk):

    base_prompt = PROMPTS.get(
        practice_name,
        f"""
Detect ONLY this practice:
{practice_name}
"""
    )

    return f"""
{base_prompt}

Return ONLY JSON:
{{"value": true, "confidence": 0-100}}

Text:
{chunk}
"""


# ================================
# Repetition
# ================================
def evaluate_with_repetition(llm, prompt, repetitions=3):
    results = []

    for i in range(repetitions):
        res = llm.evaluate(prompt)

        print(f"\n--- {llm.model} | Run {i+1} ---")
        print(res)

        results.append(res["value"])
        time.sleep(0.5)

    return {
        "value": sum(results) >= 2,
        "votes": results
    }


# ================================
# Evaluate chunks
# ================================
def evaluate_practice_chunks(llm, practice_name, chunks):
    chunk_results = []

    for chunk in chunks:
        prompt = build_prompt(practice_name, chunk)
        res = evaluate_with_repetition(llm, prompt)
        chunk_results.append(res)

    return {
        "value": any(c["value"] for c in chunk_results),
        "chunks": chunk_results
    }


# ================================
# Two-model agreement
# ================================
def evaluate_with_two_models(practice_name, chunks):
    llm1 = LLMEvaluator("llama3")
    llm2 = LLMEvaluator("mistral")

    result1 = evaluate_practice_chunks(llm1, practice_name, chunks)
    result2 = evaluate_practice_chunks(llm2, practice_name, chunks)

    return {
        "value": result1["value"] and result2["value"],
        "models": {
            "llama3": result1,
            "mistral": result2
        }
    }


# ================================
# MAIN EVALUATION FUNCTION
# ================================
def evaluate_readme_practices(owner, repo, practice_name):
    readme = get_file_content(owner, repo, "README.md") or ""

    if not readme:
        return {"value": False}

    chunks = split_readme_into_chunks(readme)[:8]

    llm_result = evaluate_with_two_models(practice_name, chunks)

    return {
        "value": llm_result["value"],
        "llm": llm_result
    }


# ================================
# MULTIPLE REPOS + PRACTICES
# ================================
repo_urls = [
    "https://github.com/KernelTuner/kernel_tuner",
            "https://github.com/dianna-ai/dianna",
    
       
            "https://github.com/Slicer/Slicer",
          
            "https://github.com/OceanParcels/Parcels",
            "https://github.com/haddocking/haddock3",
      
           "https://github.com/eWaterCycle/ewatercycle",

            "https://github.com/eclipse-sumo/sumo"
]

practices = [
    "Statement of purpose provided",
    "Simple how-to-use provided",
    "Detailed how-to-use provided",
    "Online tutorials provided",
    "README with explanation provided",
    "How-to guide provided",
    "Common example usage provided",
    "Documentation as repo provided",
    "API documentation provided"
]


def parse_github_url(url):
    parts = url.replace("https://github.com/", "").strip("/").split("/")
    return parts[0], parts[1]


results_list = []

for url in repo_urls:

    owner, repo = parse_github_url(url)

    print(f"\n\n===== REPO: {owner}/{repo} =====")

    for practice in practices:

        print(f"\n--- Practice: {practice} ---")

        result = evaluate_readme_practices(owner, repo, practice)

        row = {
            "repository": f"{owner}/{repo}",
            "practice": practice,
            "llama3": result["llm"]["models"]["llama3"]["value"],
            "mistral": result["llm"]["models"]["mistral"]["value"],
            "final": result["value"]
        }

        results_list.append(row)


# ================================
# SAVE TO EXCEL
# ================================
def save_results_to_excel(results_list, filename="results.xlsx"):

    wb = Workbook()
    ws = wb.active
    ws.title = "LLM Results"

    ws.append(["Repository", "Practice", "LLaMA3", "Mistral", "Final"])

    for row in results_list:
        ws.append([
            row["repository"],
            row["practice"],
            row["llama3"],
            row["mistral"],
            row["final"]
        ])

    wb.save(filename)
    print(f"\nSaved to {filename}")


save_results_to_excel(results_list)