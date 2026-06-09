import os
import json
import re
import requests
import base64
import hashlib

# =========================================================
# CACHE
# =========================================================
CACHE = {}

# =========================================================
# SAFE JSON EXTRACTION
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
# CLEAN TEXT
# =========================================================
def clean_text(text, max_len=4000):
    if not text:
        return ""
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text[:max_len]

# =========================================================
# MULTI LLM (SEPARATE OUTPUTS)
# =========================================================
class MultiLLMEvaluator:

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
# DATA FETCHING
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


# =========================================================
# PROMPT
# =========================================================
def evaluate_rspm(readme, evaluator):

    prompt = f"""
You are a research software auditor.

Evaluation rules:
- Return TRUE if there is explicit OR strong implicit evidence.
- Use reasonable interpretation.
- If clearly absent → FALSE.

========================
Practices:

audience_defined:
TRUE if target users are mentioned or implied.

infrequent_impact_measurement:
TRUE if reports, case studies, or examples exist.

evaluates_audience_goals:
TRUE if feedback, surveys, or evaluation is mentioned.

continuous_impact_measurement:
TRUE if analytics or monitoring is implied.

explores_new_audiences:
TRUE if outreach or collaborations exist.

------------------------

acquire_temporary_funding:
TRUE if funding or grants are mentioned.

write_software_management_plan:
TRUE if roadmap or structured planning exists.

obtain_support_from_national_center:
TRUE if affiliated with institutions.

acquire_viable_sustainability_pathways:
TRUE if long-term maintenance is implied.

secure_continuous_funding:
TRUE if ongoing support is mentioned.

define_end_of_life_policy:
TRUE if lifecycle or deprecation is described.

------------------------

make_code_citable:
TRUE if DOI, CITATION, or citation instructions exist.

enable_indexing_of_project_metadata:
TRUE if metadata or DOI exists.

promote_project_continuously:
TRUE if updates, blogs, or releases exist.

publish_in_research_software_directory:
TRUE if listed in directories.

acquire_research_software_center_acknowledgement:
TRUE if recognized by organizations.

enable_indexing_of_source_code:
TRUE if hosted publicly (e.g., GitHub).

garner_industrial_partner_adoption:
TRUE if industry usage is mentioned.

------------------------

privacy_usage_impact_analyzed:
TRUE if privacy is discussed.

ethical_consequences_analyzed:
TRUE if ethics is mentioned.

cost_of_running_documented:
TRUE if cost/infrastructure is described.

energy_consumption_considered:
TRUE if environmental impact is mentioned.

========================

README:
{clean_text(readme)}

========================

Return ONLY JSON.
"""

    return evaluator.run_prompt(prompt)


# =========================================================
# FINAL FUNCTION
# =========================================================
def get_rspm_llm_practices(owner, repo):

    readme = GetRSPMDataLLM.get_readme(owner, repo)
    evaluator = MultiLLMEvaluator()

    model_results = evaluate_rspm(readme, evaluator)

    final_output = {}

    for model, results in model_results.items():

        final_output[model] = {
            "Research Software Management": {

                "Impact Measurement": {
                    "Define a clear audience for the project":
                        {"value": results.get("audience_defined", False)},
                    "Perform infrequent impact measurement":
                        {"value": results.get("infrequent_impact_measurement", False)},
                    "Evaluate whether the audience's goals are met":
                        {"value": results.get("evaluates_audience_goals", False)},
                    "Perform continuous impact measurement":
                        {"value": results.get("continuous_impact_measurement", False)},
                    "Explore new audiences regularly":
                        {"value": results.get("explores_new_audiences", False)},
                },

                "Sustainability": {
                    "Acquire temporary funding":
                        {"value": results.get("acquire_temporary_funding", False)},
                    "Write software management plan":
                        {"value": results.get("write_software_management_plan", False)},
                    "Obtain support from a national research software center":
                        {"value": results.get("obtain_support_from_national_center", False)},
                    "Acquire viable pathways for project sustainability":
                        {"value": results.get("acquire_viable_sustainability_pathways", False)},
                    "Secure continuous funding":
                        {"value": results.get("secure_continuous_funding", False)},
                    "Define end-of-life policy":
                        {"value": results.get("define_end_of_life_policy", False)},
                },

                "Visibility": {
                    "Make code citable":
                        {"value": results.get("make_code_citable", False)},
                    "Enable indexing of project meta-data":
                        {"value": results.get("enable_indexing_of_project_metadata", False)},
                    "Promote the project continuously":
                        {"value": results.get("promote_project_continuously", False)},
                    "Publish in a research software directory":
                        {"value": results.get("publish_in_research_software_directory", False)},
                    "Acquire research software center acknowledgement":
                        {"value": results.get("acquire_research_software_center_acknowledgement", False)},
                    "Enable indexing of the project's source code":
                        {"value": results.get("enable_indexing_of_source_code", False)},
                    "Garner industrial partner adoption":
                        {"value": results.get("garner_industrial_partner_adoption", False)},
                },

                "Usage costs & Ethics": {
                    "Analyze privacy usage impact":
                        {"value": results.get("privacy_usage_impact_analyzed", False)},
                    "Analyze ethical consequences of project use":
                        {"value": results.get("ethical_consequences_analyzed", False)},
                    "Document the cost of running the application":
                        {"value": results.get("cost_of_running_documented", False)},
                    "Consider total energy consumption":
                        {"value": results.get("energy_consumption_considered", False)},
                }
            }
        }

    return final_output


# =========================================================
# RUN
# =========================================================
if __name__ == "__main__":
    res = get_rspm_llm_practices("oemof", "oemof-solph")
    print(json.dumps(res, indent=2))