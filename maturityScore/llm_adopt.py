import os
import json
import re
import requests
import base64
import hashlib



CACHE = {}

# =========================================================
class MultiLLMEvaluator:
    # =========================================================
    
    MODELS = ["llama3:latest", "mistral:latest"]

    def run_single(self, model, prompt):
        try:
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": model,
                    "prompt": prompt + "\nReturn ONLY valid JSON. Use lowercase true/false.",
                    "stream": False,
                    "temperature": 0.2
                }
            )

            content = response.json().get("response", "")
            print(f"\n🔍 RAW RESPONSE ({model}):\n", content)

            json_text = extract_json(content)
            data = json.loads(json_text)

            # Normalize outputs
            data = {k: normalize(v) for k, v in data.items()}

            return data

        except Exception as e:
            print(f"⚠️ {model} ERROR:", e)
            return {}

    def run_prompt(self, prompt):

        key = hashlib.md5(prompt.encode()).hexdigest()

        if key in CACHE:
            return CACHE[key]

        results = {}

        for model in self.MODELS:
            res = self.run_single(model, prompt)
            if res:
                results[model] = res

        CACHE[key] = results
        return results

# =========================================================
# CLEAN TEXT
# =========================================================
def clean_text(text, max_len=4000):
    if not text:
        return ""
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()[:max_len]

# =========================================================
# SAFE JSON EXTRACTION + NORMALIZE
# =========================================================
def extract_json(text):
    match = re.search(r'\{.*?\}', text, re.DOTALL)
    return match.group() if match else "{}"

def normalize(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return False

# =========================================================
# PROMPT (FIXED → HIGHER RECALL)
# =========================================================
class GetRSPMDataLLM:

    token = os.getenv('GITHUB_TOKEN')

    headers = {
        "Accept": "application/vnd.github.v3+json",
        "Authorization": f"Bearer {token}" if token else ""
    }

    BASE = "https://api.github.com"

    @staticmethod
    def get_readme(owner, repo):
        r = requests.get(
            f"{GetRSPMDataLLM.BASE}/repos/{owner}/{repo}/readme",
            headers=GetRSPMDataLLM.headers
        )
        if not r.ok:
            return ""

        content = r.json().get("content", "")
        return base64.b64decode(content).decode("utf-8", errors="ignore")[:4000]
    @staticmethod
    def get_file_content(owner, repo, path):
        """Fetch any file from GitHub repo (docs, CONTRIBUTING, etc.)"""
        try:
            r = requests.get(
                f"{GetRSPMDataLLM.BASE}/repos/{owner}/{repo}/contents/{path}",
                headers=GetRSPMDataLLM.headers
            )

            if not r.ok:
                return ""

            data = r.json()
            content = data.get("content", "")

            return base64.b64decode(content).decode("utf-8", errors="ignore")[:4000]

        except Exception:
            return ""
   


# =========================================================
# CLEANING
# =========================================================
def clean_text(text, max_len=6000):
    if not text:
        return ""
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()[:max_len]


# =========================================================
# SAFE JSON EXTRACTION
# =========================================================
def safe_json_loads(text):
    if isinstance(text, dict):
        return text  # already parsed

    if not isinstance(text, str):
        return {}

    try:
        return json.loads(text)
    except:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
    return {}


# =========================================================
# PROMPT
# =========================================================
def evaluate_adoptability(combined_text, evaluator):

    prompt = f"""
You are a STRICT research software auditor.

STRICT RULES:
- Return TRUE only if explicit textual evidence exists.
- Do NOT assume or infer.
- Folder names alone (e.g., "examples/") are NOT sufficient.
- Generic words like "docs" or "guide" are NOT sufficient.
- If unclear → FALSE.

Each field must return:
{{
  "value": true/false,
  "confidence": 0-1
}}

========================
PRACTICES:

statement_of_purpose_provided:
TRUE if the README clearly explains the purpose.

simple_how_to_use_provided:
TRUE if basic usage instructions are provided.

online_tutorials_provided:
TRUE if external tutorials (videos, blogs, courses) are linked.

readme_with_explanation:
TRUE if README explains the project clearly.

how_to_guide_provided:
TRUE if step-by-step instructions exist.

common_example_usage_provided:
TRUE if examples or commands are shown.

documentation_as_repo_provided:
TRUE if documentation exists in repo (docs/, wiki, etc).

api_documentation_provided:
TRUE if API documentation exists.

uses_common_technology:
TRUE if widely used tools/frameworks are mentioned.

facilitates_integration_into_scientific_workflow:
TRUE if workflow/pipeline integration is described.

evaluates_technology_relevance:
TRUE if reasoning for technology choice is given.

instructions_for_research_workflow:
TRUE if workflow usage instructions are provided.

instructions_for_replication_package:
TRUE if reproducibility instructions exist.

part_of_standardized_workflows:
TRUE if known workflows/tools are mentioned.

part_of_replication_package:
TRUE if explicitly part of replication package.

generic_educational_materials:
TRUE if tutorials, guides, or docs exist.

organizes_training_events:
TRUE if workshops/training mentioned.

part_of_educational_program:
TRUE if used in courses.

provides_standard_deployment_tools:
TRUE if Docker, pip, conda etc mentioned.

enables_wide_range_deployment:
TRUE if multiple deployment environments supported.

coordinates_workflow_distribution:
TRUE if distributed workflows described.

generates_sbom:
TRUE if SBOM or dependency reports mentioned.

========================
TEXT:
{combined_text}

========================
Return ONLY valid JSON.
"""

    response = evaluator.run_prompt(prompt)

    if not response:
        return {}

    # 🔥 FIX: pick first model result
    first_model_output = next(iter(response.values()), {})

    # ensure it's JSON string OR dict-safe
    if isinstance(first_model_output, dict):
        return first_model_output

    return safe_json_loads(first_model_output)


# =========================================================
# MAIN FUNCTION
# =========================================================
def get_adoptability_llm_practices(owner, repo):

    evaluator = MultiLLMEvaluator()

    # ✅ MULTI-SOURCE CONTEXT (CRITICAL FIX)
    readme = GetRSPMDataLLM.get_readme(owner, repo)
    docs = GetRSPMDataLLM.get_file_content(owner, repo, "docs/index.md")
    contributing = GetRSPMDataLLM.get_file_content(owner, repo, "CONTRIBUTING.md")

    combined_text = clean_text(readme + docs + contributing)

    # ✅ LLM evaluation
    results = evaluate_adoptability(combined_text, evaluator)

    # =========================================================
    # SAFE ACCESS HELPER
    # =========================================================
    def get_val(key):
     val = results.get(key, {})

    # FIX: if model returns wrong type (bool/None/etc.)
     if not isinstance(val, dict):
        return {"value": False, "confidence": 0}

     return {
        "value": val.get("value", False),
        "confidence": val.get("confidence", 0)
    }

    # =========================================================
    # FINAL STRUCTURE
    # =========================================================
    return {
      
            "Software Adoptability": {
                "Ease of use": {
                    "Provide a statement of purpose": get_val("statement_of_purpose_provided"),
                    "Provide a simple how to use": get_val("simple_how_to_use_provided"),
                    "Provide online tutorials": get_val("online_tutorials_provided")
                },
                "Documentation": {
                    "Provide a read me file with project explanation": get_val("readme_with_explanation"),
                    "Provide a how-to guide": get_val("how_to_guide_provided"),
                    "Provide a common example usage": get_val("common_example_usage_provided"),
                    "Provide a documentation as repository/ documentation wiki": get_val("documentation_as_repo_provided"),
                    "Provide API documentation": get_val("api_documentation_provided")
                },
                "Technology": {
                    "Use common non-exotic or established technology": get_val("uses_common_technology"),
                    "Facilitate integration into scientific workflow": get_val("facilitates_integration_into_scientific_workflow"),
                    "Evaluate technology relevance regularly": get_val("evaluates_technology_relevance")
                },
                "Reproducibility": {
                    "Provide instructions on how to put into research workflow": get_val("instructions_for_research_workflow"),
                    "Provide instructions on how to make part of a replication package": get_val("instructions_for_replication_package"),
                    "Make part of standardized workflows": get_val("part_of_standardized_workflows"),
                    "Make part of a replication package": get_val("part_of_replication_package")
                },
                "Education": {
                    "Develop generic educational materials": get_val("generic_educational_materials"),
                    "Organize training events in person": get_val("organizes_training_events"),
                    "Make project part of an educational program": get_val("part_of_educational_program")
                },
                "Deployment": {
                    "Provide with standard deployment tools": get_val("provides_standard_deployment_tools"),
                    "Enable deployment on a wide range of technology": get_val("enables_wide_range_deployment"),
                    "Provide coordination mechanisms for workflow distribution over different machines": get_val("coordinates_workflow_distribution"),
                    "Generate SBOM": get_val("generates_sbom")
                }
            }
        }
 
    
re=get_adoptability_llm_practices("oemof", "oemof-solph")