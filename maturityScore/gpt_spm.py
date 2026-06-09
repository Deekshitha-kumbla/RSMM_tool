import os
import json
import re
import requests
import base64
import hashlib
from dotenv import load_dotenv
from openai import OpenAI

#from .get_softwarepmdata import GetSPMData

#spmdata = GetSPMData()
load_dotenv()

client = OpenAI()

# =========================================================
# DATA FETCHING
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
        r = requests.get(f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/releases",
                         headers=GetSPMDataLLM.headers)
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
    @staticmethod
    def clean_text(text, max_len=4000):
      if not text:
        return ""
      text = re.sub(r"!\[.*?\]\(.*?\)", "", text)
      text = re.sub(r"http\S+", "", text)
      text = re.sub(r"\s+", " ", text)
      return text.strip()[:max_len]


# =========================================================
# CACHE
# =========================================================
    


# =========================================================
# JSON HELPERS
# =========================================================
    @staticmethod
    def extract_json(text):
       match = re.search(r'\{.*\}', text, re.DOTALL)
       return match.group() if match else "{}"

    @staticmethod
    def fix_json(text):
       text = text.replace("TRUE", "true").replace("FALSE", "false")
       text = text.replace("'", '"')
       text = text.replace(",}", "}").replace(",]", "]")
       text = re.sub(r'(\w+):', r'"\1":', text)
       return text


    @staticmethod
    def safe_json_loads(text):
      try:
        return json.loads(text)
      except:
        return {}

    @staticmethod
    def get_val(results, key):
        val = results.get(key, {})

        if not isinstance(val, dict):
           return {"value": False, "confidence": 0}

        return {
        "value": val.get("value", False),
        "confidence": val.get("confidence", 0)
    }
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


CACHE = {}
# =========================================================
# GPT-mini EVALUATOR 
# =========================================================
class MultiLLMEvaluator:

    MODEL = "gpt-4.1-mini"   # or "gpt-5-mini"

    def run_prompt(self, prompt):

        key = hashlib.md5(prompt.encode()).hexdigest()

        if key in CACHE:
            return CACHE[key]

        try:
            response = client.chat.completions.create(
                model=self.MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a strict research software auditor. Return ONLY valid JSON with true/false values."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0
            )

            content = response.choices[0].message.content
            print("\n🔍 RAW GPT RESPONSE:\n", content)

            json_text = GetSPMDataLLM.extract_json(content)
            json_text = GetSPMDataLLM.fix_json(json_text)

            result = json.loads(json_text)

        except Exception as e:
            print("GPT ERROR:", e)
            result = {}

        CACHE[key] = json.dumps(result)
        return CACHE[key]


# =========================================================
# README EVALUATION
# =========================================================
def evaluate_readme(readme, evaluator):

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit evidence.
- Do NOT assume or infer.
- If unclear or missing -> FALSE.

Practices:

communicate_roadmap:
TRUE if roadmap, future plans, or milestones are documented.

provide_coding_standard:
TRUE if coding guidelines or style configurations are defined.

use_crash_reporting:
TRUE if crash/error reporting or logging mechanisms are mentioned.

conduct_security_reviews:
TRUE if security checks, audits, or vulnerability handling are mentioned.

industry_standard_security:
TRUE if security practices or SECURITY.md are mentioned.

store_project_in_public_repository_with_version_control:
TRUE if project is hosted in a public version-controlled repository (e.g., GitHub).

uses_public_communication:
TRUE if communication channels (Discord, Slack, forum, mailing list) are mentioned.

provides_newsletter:
TRUE if newsletters or email updates are mentioned.

provide_community_website:
TRUE if a project website or documentation site is available.

Return only the output in this exact format (no explanation, no extra text).
Each field must be either true or false.
Output format:
{{
   
  
    "communicate_roadmap": boolean,
  "provide_coding_standard": boolean,
  
  "use_crash_reporting": boolean,
  "conduct_security_reviews": boolean,
 
 
  "industry_standard_security": boolean,
  "store_project_in_public_repository_with_version_control": boolean,
  "uses_public_communication": boolean,
  "provides_newsletter": boolean,
  "provide_community_website": boolean
}}

README:
{GetSPMDataLLM.clean_text(readme)}
"""
    return GetSPMDataLLM.safe_json_loads(evaluator.run_prompt(prompt))


# =========================================================
# ISSUES
# =========================================================
def evaluate_issues(issues, evaluator):

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit evidence.
- Do NOT assume or infer.
- If unclear or missing -> FALSE.

Practices:

file_issues_in_issue_tracker:
TRUE if issues exist and are used.

act_on_feedback:
TRUE if issues have comments or responses.

manage_requirements_explicitly:
TRUE if issues describe features, tasks, or requirements.

Return JSON only:

{{
  "file_issues_in_issue_tracker": boolean,
  "act_on_feedback": boolean,
  "manage_requirements_explicitly": boolean
}}

Issues:
{GetSPMDataLLM.clean_text(str(issues))}
"""
    return GetSPMDataLLM.safe_json_loads(evaluator.run_prompt(prompt))


# =========================================================
# PRs + CI
# =========================================================
def evaluate_prs_and_ci(prs, evaluator):

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit evidence.
- Do NOT assume or infer.
- If unclear or missing -> FALSE.

Practices:

conduct_code_reviews:
TRUE if pull requests show reviews, approvals, or comments before merging.

implement_continuous_integration:
TRUE if CI workflows (e.g., GitHub Actions, checks) are present in PRs.

provide_executable_tests:
TRUE if tests are executed or mentioned in PR checks or changes.

define_code_coverage_targets:
TRUE if code coverage tools (e.g., coverage reports, Codecov) are mentioned.

execute_tests_in_public_workflow:
TRUE if tests run in visible CI/CD pipelines linked to PRs.

Return JSON only:

{{
  "conduct_code_reviews": boolean,
  "implement_continuous_integration": boolean,
  "provide_executable_tests": boolean,
  "define_code_coverage_targets": boolean,
  "execute_tests_in_public_workflow": boolean
}}

Pull Requests:
{GetSPMDataLLM.clean_text(str(prs))}
"""
    return GetSPMDataLLM.safe_json_loads(evaluator.run_prompt(prompt))


# =========================================================
# RELEASES
# =========================================================
def evaluate_releases(releases, evaluator):

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit evidence.
- Do NOT assume or infer.
- If unclear or missing -> FALSE.

Practices:
perform_release_management:
TRUE if releases are versioned, tagged, and include release notes.

project_stability:
TRUE if:
- versioning exists AND
- more than one release AND
- not only alpha/beta

Return only the output in this exact format (no explanation, no extra text).
Each field must be either true or false.
Output format:

{{
    "perform_release_management":boolean,
  "project_stability": boolean
}}

Releases:
{GetSPMDataLLM.clean_text(str(releases))}
"""
    return GetSPMDataLLM.safe_json_loads(evaluator.run_prompt(prompt))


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

    results = {**readme_res, **issues_res, **pr_res, **releases_res}

    print(results)

    return  {
    "Software Project Management": {
        "Requirements": {
            "File issues in an issue tracker": GetSPMDataLLM.get_val(results, "file_issues_in_issue_tracker"),
            "Act on feedback": GetSPMDataLLM.get_val(results, "act_on_feedback"),
            "Manage requirements explicitly": GetSPMDataLLM.get_val(results, "manage_requirements_explicitly"),
            "Perform release management": GetSPMDataLLM.get_val(results, "perform_release_management"),
            "Communicate roadmap": GetSPMDataLLM.get_val(results, "communicate_roadmap"),
        },

        "Code quality and security": {
            "Provide a coding standard": GetSPMDataLLM.get_val(results, "provide_coding_standard"),
            "Conduct code reviews": GetSPMDataLLM.get_val(results, "conduct_code_reviews"),
            "Implement continuous integration": GetSPMDataLLM.get_val(results, "implement_continuous_integration"),
            "Provide executable tests": GetSPMDataLLM.get_val(results, "provide_executable_tests"),
            "Use crash reporting": GetSPMDataLLM.get_val(results, "use_crash_reporting"),
            "Conduct security reviews": GetSPMDataLLM.get_val(results, "conduct_security_reviews"),
            "Measure project stability continuously": GetSPMDataLLM.get_val(results, "project_stability"),
            "Define code coverage targets": GetSPMDataLLM.get_val(results, "define_code_coverage_targets"),
            "Execute tests in a public workflow": GetSPMDataLLM.get_val(results, "execute_tests_in_public_workflow"),
            "Follow an industry standard for security": GetSPMDataLLM.get_val(results, "industry_standard_security"),
        },

        "Communication and collaboration": {
            "Use public communication platform": GetSPMDataLLM.get_val(results, "uses_public_communication"),
            "Provide newsletter": GetSPMDataLLM.get_val(results, "provides_newsletter"),
            "Provide community website": GetSPMDataLLM.get_val(results, "provide_community_website"),
        }
    }
}
result = get_spm_llm_practices("wadpac", "GGIR")
print(result)