import os
import json
import re
import requests
import base64
import hashlib


import os



# =========================================================
# DATA FETCHING
# =========================================================
class GetSPMDataLLM:

     

    headers = {
        "Accept": "application/vnd.github.v3+json"
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    BASE = "https://api.github.com"

    @staticmethod
    def get_readme(owner, repo):
        r = requests.get(f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/readme", headers=GetSPMDataLLM.headers)
        if not r.ok:
            return ""
        content = r.json().get("content", "")
        return base64.b64decode(content).decode("utf-8", errors="ignore")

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
            "comments": p.get("comments"),
            "review_comments": p.get("review_comments")
        } for p in r.json()]

    @staticmethod
    def get_releases(owner, repo):
        BASE = "https://api.github.com"
        r = requests.get(f"{GetSPMDataLLM.BASE}/repos/{owner}/{repo}/releases",
                         headers=GetSPMDataLLM.headers)
        return r.json() if r.ok else []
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
# JSON HANDLING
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


# =========================================================
# SINGLE LLM EVALUATOR (NO AGGREGATION)
# =========================================================
class SingleLLMEvaluator:

    MODEL = "llama3"   # change to "mistral" for comparison

    def run_prompt(self, prompt):
        try:
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": self.MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": 0.2
                }
            )

            content = response.json().get("response", "")
            print(f"\n🔍 RAW RESPONSE ({self.MODEL}):\n", content)

            json_text = fix_json(extract_json(content))
            return json.loads(json_text)

        except Exception as e:
            print("⚠️ ERROR:", e)
            return {}


# =========================================================
# PROMPTS (IMPROVED FOR RECALL)
# =========================================================
def evaluate_readme(readme, evaluator):

    prompt = f"""
You are a research software evaluator.

Evaluation rules:
- Return TRUE if there is clear OR reasonable evidence
- Even partial evidence → TRUE
- Only return FALSE if completely missing

Return JSON with value + confidence (0 to 1)

Format:
{{
 "communicate_roadmap": {{"value": true, "confidence": 0.8}},
 "provide_coding_standard": {{"value": false, "confidence": 0.2}},
 "uses_public_communication": {{"value": true, "confidence": 0.7}}
}}

README:
{clean_text(readme)}
"""

    return evaluator.run_prompt(prompt)


def evaluate_issues(issues, evaluator):

    issues_text = "\n".join([
        f"{i['title']} (comments: {i['comments']})"
        for i in issues
    ])

    prompt = f"""
Check issue usage.

Return TRUE if:
- issues exist OR
- comments exist OR
- tasks/features described

Return JSON:
{{
 "file_issues_in_issue_tracker": {{"value": true, "confidence": 0.9}},
 "act_on_feedback": {{"value": true, "confidence": 0.7}},
 "manage_requirements_explicitly": {{"value": false, "confidence": 0.3}}
}}

Issues:
{issues_text}
"""

    return evaluator.run_prompt(prompt)


def evaluate_prs(prs, evaluator):

    prs_text = "\n".join([
        f"{p['title']} (comments: {p['comments']}, reviews: {p['review_comments']})"
        for p in prs
    ])

    prompt = f"""
Check pull request practices.

Return TRUE if any evidence exists.

JSON format:
{{
 "conduct_code_reviews": {{"value": true, "confidence": 0.8}},
 "implement_continuous_integration": {{"value": true, "confidence": 0.6}}
}}

PRs:
{prs_text}
"""

    return evaluator.run_prompt(prompt)


# =========================================================
# FINAL FUNCTION
# =========================================================
def get_spm_llm_practices(owner, repo):
    print("running")
    readme = GetSPMDataLLM.get_readme(owner, repo)
    issues = GetSPMDataLLM.get_issues(owner, repo)
    prs = GetSPMDataLLM.get_pull_requests(owner, repo)

    evaluator = SingleLLMEvaluator()
    print("hi")
    readme_res = evaluate_readme(readme, evaluator)
    issues_res = evaluate_issues(issues, evaluator)
    pr_res = evaluate_prs(prs, evaluator)

    results = {**readme_res, **issues_res, **pr_res}

    print("\n✅ FINAL RESULTS:", results)
    return results


res= get_spm_llm_practices("oemof", "oemof-solph")