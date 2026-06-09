import os
import json
import re
import requests
import base64
import hashlib
from dotenv import load_dotenv
from .get_softwarepmdata import GetSPMData
spmdata=GetSPMData()
load_dotenv()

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
CACHE = {}


# =========================================================
# SAFE JSON EXTRACTION
# =========================================================
def extract_json(text):
    match = re.search(r'\{.*\}', text, re.DOTALL)
    if match:
        return match.group()
    return "{}"
def fix_json(text):
    # fix booleans
    text = text.replace("TRUE", "true")
    text = text.replace("FALSE", "false")

    # fix single quotes → double quotes
    text = text.replace("'", '"')

    # remove trailing commas
    text = text.replace(",}", "}")
    text = text.replace(",]", "]")

    # 🔥 fix unquoted keys (basic fix)
    text = re.sub(r'(\w+):', r'"\1":', text)

    return text
def normalize(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() == "true"
    return False
# =========================================================
# MULTI-LLM EVALUATOR
# =========================================================
class MultiLLMEvaluator:

    MODELS = ["llama3:latest" , "mistral:latest"]# qwen2.5-coder
    #MODELS=["qwen2.5-coder:latest"]

    def run_single(self, model, prompt):
     try:
        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": model,
                "prompt": prompt + "\nReturn ONLY valid JSON. Use lowercase true/false.",
                "stream": False,
                "temperature": 0,
                "top_p": 1,
                "top_k": 1
            }
        )

        content = response.json().get("response", "")

        print(f"\n🔍 RAW RESPONSE ({model}):\n", content)

        json_text = extract_json(content)
        # Step 1: normalize booleans safely
      
        json_text = fix_json(json_text)
        
        #json_text = json_text.replace("TRUE", "true").replace("FALSE", "false")

        return json.loads(json_text)

     except Exception as e:
        print(f"⚠️ {model} ERROR:", e)
        return {}
    def aggregate(self, results_list):
     final = {}

     keys = set()
     for r in results_list:
        keys.update(r.keys())

     for key in keys:
        votes = [normalize(r.get(key)) for r in results_list if key in r]

        total = len(votes)
        true_count = votes.count(True)

        confidence = true_count / total if total > 0 else 0

        # Conservative decision
        value = True if true_count == total else False

        final[key] = {
            "value": value,
            "confidence": round(confidence, 2)
        }

     return final

    def run_prompt(self, prompt):

        key = hashlib.md5(prompt.encode()).hexdigest()

        if key in CACHE:
            return CACHE[key]

        results = []

        for model in self.MODELS:
            res = self.run_single(model, prompt)
            if res:
                results.append(res)

        if not results:
            return json.dumps({})

        final = self.aggregate(results)

        CACHE[key] = json.dumps(final)
        return CACHE[key]


# =========================================================
# PROMPTS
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
{clean_text(readme)}
"""
    return json.loads(evaluator.run_prompt(prompt))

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
{clean_text(str(issues))}
"""
    return json.loads(evaluator.run_prompt(prompt))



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
{clean_text(str(prs))}
"""
    return json.loads(evaluator.run_prompt(prompt))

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
{clean_text(str(releases))}
"""
    return json.loads(evaluator.run_prompt(prompt))


# =========================================================
# FINAL FUNCTION
# =========================================================
def get_spm_llm_practices(owner, repo):

    readme = GetSPMDataLLM.get_readme(owner, repo)
    issues=spmdata.get_issues(owner, repo)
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
                "File issues in an issue tracker": {
                    "value": results.get("file_issues_in_issue_tracker", {}).get("value", False),
                    "confidence": results.get("file_issues_in_issue_tracker", {}).get("confidence", 0)
                },
                "Act on feedback": {
                    "value": results.get("act_on_feedback", {}).get("value", False),
                    "confidence": results.get("act_on_feedback", {}).get("confidence", 0)
                },
                "Manage requirements explicitly": {
                    "value": results.get("manage_requirements_explicitly", {}).get("value", False),
                    "confidence": results.get("manage_requirements_explicitly", {}).get("confidence", 0)
                },
                "Perform release management": {
                    "value": results.get("perform_release_management", {}).get("value", False),
                    "confidence": results.get("perform_release_management", {}).get("confidence", 0)
                },
                "Communicate roadmap": {
                    "value": results.get("communicate_roadmap", {}).get("value", False),
                    "confidence": results.get("communicate_roadmap", {}).get("confidence", 0)
                }
            },
            
            "Code quality and security": {
                "Provide a coding standard": {
    "value": results.get("provide_coding_standard", {}).get("value", False),
    "confidence": results.get("provide_coding_standard", {}).get("confidence", 0)},
                "Conduct code reviews": {
    "value": results.get("conduct_code_reviews", {}).get("value", False),
    "confidence": results.get("conduct_code_reviews", {}).get("confidence", 0)},
                "Implement continuous integration": {
    "value": results.get("implement_continuous_integration", {}).get("value", False),
    "confidence": results.get("implement_continuous_integration", {}).get("confidence", 0)},
                "Provide executable tests": {
    "value": results.get("provide_executable_tests", {}).get("value", False),
    "confidence": results.get("provide_executable_tests", {}).get("confidence", 0)
},
                "Use crash reporting": {
    "value": results.get("use_crash_reporting", {}).get("value", False),
    "confidence": results.get("use_crash_reporting", {}).get("confidence", 0)
},
                "Conduct security reviews": {
    "value": results.get("conduct_security_reviews", {}).get("value", False),
    "confidence": results.get("conduct_security_reviews", {}).get("confidence", 0)
},
                
                "Measure project stability continuously": {
    "value": results.get("project_stability", {}).get("value", False),
    "confidence": results.get("project_stability", {}).get("confidence", 0)
},
                "Define code coverage targets": {
    "value": results.get("define_code_coverage_targets", {}).get("value", False),
    "confidence": results.get("define_code_coverage_targets", {}).get("confidence", 0)
},
                "Execute tests in a public workflow": {
    "value": results.get("execute_tests_in_public_workflow", {}).get("value", False),
    "confidence": results.get("execute_tests_in_public_workflow", {}).get("confidence", 0)
},
          
              "Follow an industry standard for security": {
    "value": results.get("industry_standard_security", {}).get("value", False),
    "confidence": results.get("industry_standard_security", {}).get("confidence", 0)
},

       },
            "Communication and collaboration": {
              "Use public communication platform": {
    "value": results.get("uses_public_communication", {}).get("value", False),
    "confidence": results.get("uses_public_communication", {}).get("confidence", 0)
},

"Provide newsletter": {
    "value": results.get("provides_newsletter", {}).get("value", False),
    "confidence": results.get("provides_newsletter", {}).get("confidence", 0)
},  
"Provide community website": {
    "value": results.get("provide_community_website", {}).get("value", False),
    "confidence": results.get("provide_community_website", {}).get("confidence", 0)
},
        }
    }}