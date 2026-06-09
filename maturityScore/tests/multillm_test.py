import os
import json
import re
import requests
import base64



import os
# =========================================================
# DATA FETCHING
# =========================================================
class GetSPMDataLLM:
    
   
    token = os.getenv("GITHUB_TOKEN")

    headers = {"Accept": "application/vnd.github.v3+json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    BASE = "https://api.github.com"

    @staticmethod
    def get_readme(owner, repo):
        r = requests.get(f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/readme",
                         headers=GetSPMDataLLM.headers)
        if not r.ok:
            return ""
        content = r.json().get("content", "")
        return base64.b64decode(content).decode("utf-8", errors="ignore")

    @staticmethod
    def get_issues(owner, repo):
        r = requests.get(
            f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/issues?state=all&per_page=10",
            headers=GetSPMDataLLM.headers
        )
        if not r.ok:
            return []

        issues = []
        for i in r.json():
            if "pull_request" in i:
                continue
            issues.append({
                "title": i.get("title"),
                "state": i.get("state"),
                "comments": i.get("comments")
            })
        return issues

    @staticmethod
    def get_pull_requests(owner, repo):
        r = requests.get(
            f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/pulls?state=all&per_page=10",
            headers=GetSPMDataLLM.headers
        )
        if not r.ok:
            return []

        return [{
            "title": p.get("title"),
            "state": p.get("state"),
            "comments": p.get("comments"),
            "review_comments": p.get("review_comments")
        } for p in r.json()]

    @staticmethod
    def get_releases(owner, repo):
        r = requests.get(
            f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/releases",
            headers=GetSPMDataLLM.headers
        )
        return r.json() if r.ok else []


# =========================================================
# CLEANING
# =========================================================
def clean_text(text, max_len=4000):
    if not text:
        return ""
    text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()[:max_len]


# =========================================================
# JSON FIXING
# =========================================================
def extract_json(text):
    match = re.search(r'\{.*\}', text, re.DOTALL)
    return match.group() if match else "{}"


def fix_json(text):
    text = text.replace("TRUE", "true").replace("FALSE", "false")
    text = text.replace("'", '"')
    text = text.replace(",}", "}").replace(",]", "]")
    text = re.sub(r'(\w+):', r'"\1":', text)
    return text


def normalize(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return v.lower() == "true"
    return False


# =========================================================
# LLM EVALUATOR (NO AGGREGATION)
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
                    "temperature": 0
                }
            )

            content = response.json().get("response", "")
            print(f"\n🔍 RAW ({model}):\n", content)

            json_text = fix_json(extract_json(content))
            parsed = json.loads(json_text)

            return {
                k: {"value": normalize(v), "confidence": 1.0}
                for k, v in parsed.items()
            }

        except Exception as e:
            print(f"⚠️ {model} ERROR:", e)
            return {}

    def run_prompt(self, prompt):
        results = {}
        for model in self.MODELS:
            res = self.run_single(model, prompt)
            if res:
                results[model] = res
        return results


# =========================================================
# PROMPTS
# =========================================================
def evaluate_readme(readme, evaluator):
    prompt = f"""
You are a strict research software auditor.

Rules:
- TRUE only if explicit evidence exists
- Otherwise FALSE

communicate_roadmap:
provide_coding_standard:
use_crash_reporting:
conduct_security_reviews:
industry_standard_security:
store_project_in_public_repository_with_version_control:
uses_public_communication:
provides_newsletter:
provide_community_website:

Return JSON.

README:
{clean_text(readme)}
"""
    return evaluator.run_prompt(prompt)


def evaluate_issues(issues, evaluator):
    prompt = f"""
file_issues_in_issue_tracker:
act_on_feedback:
manage_requirements_explicitly:

Issues:
{clean_text(str(issues))}
"""
    return evaluator.run_prompt(prompt)


def evaluate_prs_and_ci(prs, evaluator):
    prompt = f"""
conduct_code_reviews:
implement_continuous_integration:
provide_executable_tests:
define_code_coverage_targets:
execute_tests_in_public_workflow:

PRs:
{clean_text(str(prs))}
"""
    return evaluator.run_prompt(prompt)


def evaluate_releases(releases, evaluator):
    prompt = f"""
perform_release_management:
project_stability:

Releases:
{clean_text(str(releases))}
"""
    return evaluator.run_prompt(prompt)


# =========================================================
# FINAL FUNCTION
# =========================================================
def get_spm_llm_practices(owner, repo):

    readme = GetSPMDataLLM.get_readme(owner, repo)
    issues = GetSPMDataLLM.get_issues(owner, repo)
    prs = GetSPMDataLLM.get_pull_requests(owner, repo)
    releases = GetSPMDataLLM.get_releases(owner, repo)

    evaluator = MultiLLMEvaluator()

    readme_res = evaluate_readme(readme, evaluator)
    issues_res = evaluate_issues(issues, evaluator)
    pr_res = evaluate_prs_and_ci(prs, evaluator)
    releases_res = evaluate_releases(releases, evaluator)

    models = ["llama3", "mistral"]
    final_results = {}

    for model in models:
        final_results[model] = {
            **readme_res.get(model, {}),
            **issues_res.get(model, {}),
            **pr_res.get(model, {}),
            **releases_res.get(model, {})
        }

    return {
        model: final_results[model]
        for model in models
    }
res= get_spm_llm_practices("oemof", "oemof-solph")