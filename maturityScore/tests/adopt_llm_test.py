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


def evaluate_adoptability(readme, evaluator):

    prompt = f"""
You are a research software auditor.

Evaluation rules:
- Return TRUE if there is explicit OR strong implicit evidence.
- Use reasonable interpretation.
- If clearly absent → FALSE.

========================
Practices:

statement_of_purpose_provided:
TRUE if purpose is clearly described or implied.

simple_how_to_use_provided:
TRUE if basic usage instructions exist.

online_tutorials_provided:
TRUE if tutorials or external learning resources exist.

readme_with_explanation:
TRUE if README explains the project clearly.

how_to_guide_provided:
TRUE if step-by-step instructions exist.

common_example_usage_provided:
TRUE if example usage or commands are shown.

documentation_as_repo_provided:
TRUE if docs exist (README sections, docs/, wiki).

api_documentation_provided:
TRUE if API or technical docs exist.

------------------------

uses_common_technology:
TRUE if common tech (Python, Docker, etc.) is used.

facilitates_integration_into_scientific_workflow:
TRUE if workflow integration is described or implied.

evaluates_technology_relevance:
TRUE if reasoning for tech choices is discussed.

instructions_for_research_workflow:
TRUE if workflow instructions exist.

instructions_for_replication_package:
TRUE if reproducibility instructions exist.

part_of_standardized_workflows:
TRUE if integrated with known pipelines/workflows.

part_of_replication_package:
TRUE if explicitly stated or implied.

------------------------

generic_educational_materials:
TRUE if guides/tutorials/docs exist.

organizes_training_events:
TRUE if workshops/tutorials are mentioned.

part_of_educational_program:
TRUE if used in courses or teaching.

------------------------

provides_standard_deployment_tools:
TRUE if Docker/pip/conda/install scripts exist.

enables_wide_range_deployment:
TRUE if multiple environments supported.

coordinates_workflow_distribution:
TRUE if workflows are distributed/shared.

generates_sbom:
TRUE if dependency/SBOM info exists.

========================

README:
{clean_text(readme)}

========================

Return ONLY JSON.
"""

    return evaluator.run_prompt(prompt)

# =========================================================
# MAIN FUNCTION (FIXED)
# =========================================================
def get_adoptability_llm_practices(owner, repo):

    readme = GetRSPMDataLLM.get_readme(owner, repo)
    evaluator = MultiLLMEvaluator()

    model_results = evaluate_adoptability(readme, evaluator)

    final_output = {}

    for model, results in model_results.items():

        # normalize again (safety)
        results = {k: normalize(v) for k, v in results.items()}

        final_output[model] = {
            "Software Adoptability": {

                "Ease of use": {
                    "Provide a statement of purpose":
                        {"value": results.get("statement_of_purpose_provided", False)},
                    "Provide a simple how to use":
                        {"value": results.get("simple_how_to_use_provided", False)},
                    "Provide online tutorials":
                        {"value": results.get("online_tutorials_provided", False)}
                },

                "Documentation": {
                    "Provide a read me file with project explanation":
                        {"value": results.get("readme_with_explanation", False)},
                    "Provide a how-to guide":
                        {"value": results.get("how_to_guide_provided", False)},
                    "Provide a common example usage":
                        {"value": results.get("common_example_usage_provided", False)},
                    "Provide documentation in repository/wiki":
                        {"value": results.get("documentation_as_repo_provided", False)},
                    "Provide API documentation":
                        {"value": results.get("api_documentation_provided", False)}
                },

                "Technology": {
                    "Use common technology":
                        {"value": results.get("uses_common_technology", False)},
                    "Facilitate workflow integration":
                        {"value": results.get("facilitates_integration_into_scientific_workflow", False)},
                    "Evaluate technology relevance":
                        {"value": results.get("evaluates_technology_relevance", False)}
                },

                "Reproducibility": {
                    "Provide workflow instructions":
                        {"value": results.get("instructions_for_research_workflow", False)},
                    "Provide replication instructions":
                        {"value": results.get("instructions_for_replication_package", False)},
                    "Part of standardized workflows":
                        {"value": results.get("part_of_standardized_workflows", False)},
                    "Part of replication package":
                        {"value": results.get("part_of_replication_package", False)}
                },

                "Education": {
                    "Provide educational materials":
                        {"value": results.get("generic_educational_materials", False)},
                    "Organize training events":
                        {"value": results.get("organizes_training_events", False)},
                    "Part of educational program":
                        {"value": results.get("part_of_educational_program", False)}
                },

                "Deployment": {
                    "Provide standard deployment tools":
                        {"value": results.get("provides_standard_deployment_tools", False)},
                    "Enable wide deployment":
                        {"value": results.get("enables_wide_range_deployment", False)},
                    "Coordinate workflow distribution":
                        {"value": results.get("coordinates_workflow_distribution", False)},
                    "Generate SBOM":
                        {"value": results.get("generates_sbom", False)}
                }
            }
        }

    return final_output


# =========================================================
# RUN
# =========================================================
if __name__ == "__main__":
    res = get_adoptability_llm_practices("oemof", "oemof-solph")
    print(json.dumps(res, indent=2))