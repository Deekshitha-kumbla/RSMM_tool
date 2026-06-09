import os
import json
import re
import requests
import base64
import hashlib


# =========================================================
# GITHUB DATA FETCHER
# =========================================================
class GetSPMDataLLM:

    token = os.getenv('GITHUB_TOKEN')

    headers = {
        "Accept": "application/vnd.github.v3+json"
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    BASE = "https://api.github.com"

    @staticmethod
    def get_repo_metadata(owner, repo):
        r = requests.get(f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}", headers=GetSPMDataLLM.headers)
        return r.json() if r.ok else {}

    @staticmethod
    def get_readme(owner, repo):
        r = requests.get(f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/readme", headers=GetSPMDataLLM.headers)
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
    def get_releases(owner, repo):
        r = requests.get(
            f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/releases",
            headers=GetSPMDataLLM.headers
        )
        return r.json() if r.ok else []

    @staticmethod
    def get_pull_requests(owner, repo):
        r = requests.get(
            f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/pulls?state=all&per_page=10",
            headers=GetSPMDataLLM.headers
        )
        if not r.ok:
            return []

        prs = []
        for p in r.json():
            prs.append({
                "title": p.get("title"),
                "state": p.get("state"),
                "comments": p.get("comments"),
                "review_comments": p.get("review_comments")
            })
        return prs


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
# JSON HELPERS
# =========================================================
def extract_json(text):
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return match.group() if match else "{}"


def safe_json_loads(text):
    if isinstance(text, dict):
        return text
    try:
        return json.loads(text)
    except:
        match = re.search(r"\{.*\}", str(text), re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except:
                pass
    return {}


# =========================================================
# SINGLE LLM EVALUATOR (NO MULTI MODEL)
# =========================================================
class MultiLLMEvaluator:

    #MODEL = "llama3:latest"
    MODELS = ["llama3:latest" , "mistral:latest"]

    def run_prompt(self, prompt):
        try:
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": self.MODELS,
                    "prompt": prompt + "\nReturn ONLY valid JSON.",
                    "stream": False,
                    "temperature": 0.2
                }
            )

            content = response.json().get("response", "")
            print(f"\n🔍 RAW RESPONSE:\n{content}")

            json_text = extract_json(content)
            json_text = json_text.replace("TRUE", "true").replace("FALSE", "false")

            return safe_json_loads(json_text)

        except Exception as e:
            print("LLM ERROR:", e)
            return {}


# =========================================================
# README EVALUATION
# =========================================================
def evaluate_readme(readme, evaluator):

    prompt = f"""
You are a strict research software auditor.

Return ONLY JSON:

{{
  "communicate_roadmap": true/false,
  "provide_coding_standard": true/false,
  "use_crash_reporting": true/false,
  "conduct_security_reviews": true/false,
  "industry_standard_security": true/false,
  "store_project_in_public_repository_with_version_control": true/false,
  "uses_public_communication": true/false,
  "provides_newsletter": true/false,
  "provide_community_website": true/false
}}

README:
{clean_text(readme)}
"""

    return safe_json_loads(evaluator.run_prompt(prompt))


# =========================================================
# ISSUES
# =========================================================
def evaluate_issues(issues, evaluator):

    prompt = f"""
You are a strict research software auditor.

Return ONLY JSON:

{{
  "file_issues_in_issue_tracker": true/false,
  "act_on_feedback": true/false,
  "manage_requirements_explicitly": true/false
}}

Issues:
{clean_text(str(issues))}
"""

    return safe_json_loads(evaluator.run_prompt(prompt))


# =========================================================
# PRS
# =========================================================
def evaluate_prs_and_ci(prs, evaluator):

    prompt = f"""
You are a strict research software auditor.

Return ONLY JSON:

{{
  "conduct_code_reviews": true/false,
  "implement_continuous_integration": true/false,
  "provide_executable_tests": true/false,
  "define_code_coverage_targets": true/false,
  "execute_tests_in_public_workflow": true/false
}}

Pull Requests:
{clean_text(str(prs))}
"""

    return safe_json_loads(evaluator.run_prompt(prompt))


# =========================================================
# RELEASES
# =========================================================
def evaluate_releases(releases, evaluator):

    prompt = f"""
You are a strict research software auditor.

Return ONLY JSON:

{{
  "perform_release_management": true/false,
  "project_stability": true/false
}}

Releases:
{clean_text(str(releases))}
"""

    return safe_json_loads(evaluator.run_prompt(prompt))


# =========================================================
# MAIN FUNCTION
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

    results = {**readme_res, **issues_res, **pr_res, **releases_res}

    print(results)

    return {
        "Software Project Management": {
            "Requirements": {
                "File issues in an issue tracker": results.get("file_issues_in_issue_tracker", False),
                "Act on feedback": results.get("act_on_feedback", False),
                "Manage requirements explicitly": results.get("manage_requirements_explicitly", False),
                "Perform release management": results.get("perform_release_management", False),
                "Communicate roadmap": results.get("communicate_roadmap", False)
            },
            "Code quality and security": {
                "Provide coding standard": results.get("provide_coding_standard", False),
                "Conduct code reviews": results.get("conduct_code_reviews", False),
                "Implement CI": results.get("implement_continuous_integration", False),
                "Provide executable tests": results.get("provide_executable_tests", False),
                "Use crash reporting": results.get("use_crash_reporting", False),
                "Conduct security reviews": results.get("conduct_security_reviews", False),
                "Project stability": results.get("project_stability", False),
                "Code coverage targets": results.get("define_code_coverage_targets", False),
                "Execute tests in public workflow": results.get("execute_tests_in_public_workflow", False),
                "Industry security standard": results.get("industry_standard_security", False)
            },
            "Communication and collaboration": {
                "Public communication": results.get("uses_public_communication", False),
                "Newsletter": results.get("provides_newsletter", False),
                "Community website": results.get("provide_community_website", False)
            }
        }
    }


# =========================================================
# RUN
# =========================================================
re = get_spm_llm_practices("oemof", "oemof-solph")
print(json.dumps(re, indent=2))