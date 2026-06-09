import os
import json
import re
import requests
import base64
import hashlib
import numpy as np
import faiss

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI()

# =========================================================
# GITHUB DATA FETCHING
# =========================================================

class GitHubData:

    token = os.getenv("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github.v3+json"}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    BASE = "https://api.github.com"

    @staticmethod
    def get_readme(owner, repo):
        url = f"{GitHubData.BASE}/repos/{owner}/{repo}/readme"
        r = requests.get(url, headers=GitHubData.headers)
        if not r.ok:
            return ""
        content = r.json().get("content", "")
        return base64.b64decode(content).decode("utf-8", errors="ignore")

    @staticmethod
    def get_issues(owner, repo):
        url = f"{GitHubData.BASE}/repos/{owner}/{repo}/issues?state=all&per_page=10"
        r = requests.get(url, headers=GitHubData.headers)
        if not r.ok:
            return []
        return [i.get("title", "") for i in r.json() if "pull_request" not in i]

    @staticmethod
    def get_prs(owner, repo):
        url = f"{GitHubData.BASE}/repos/{owner}/{repo}/pulls?state=all&per_page=10"
        r = requests.get(url, headers=GitHubData.headers)
        if not r.ok:
            return []
        return [p.get("title", "") for p in r.json()]

# =========================================================
# CLEANING + CHUNKING
# =========================================================

def clean(text):
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def chunk_text(text, size=400):
    return [text[i:i+size] for i in range(0, len(text), size)]

# =========================================================
# EMBEDDINGS (RAG CORE)
# =========================================================

def embed(text):
    res = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    return np.array(res.data[0].embedding).astype("float32")

# =========================================================
# VECTOR STORE (FAISS)
# =========================================================

dimension = 1536
index = faiss.IndexFlatL2(dimension)
store = []

def add_chunks(chunks):
    global store
    for c in chunks:
        vec = embed(c)
        index.add(np.array([vec]))
        store.append(c)

def retrieve(query, k=5):
    qvec = embed(query)
    D, I = index.search(np.array([qvec]), k)

    results = []
    for i in I[0]:
        if i < len(store):
            results.append(store[i])
    return results

# =========================================================
# BUILD RAG DATABASE
# =========================================================

def build_rag(owner, repo):
    readme = clean(GitHubData.get_readme(owner, repo))
    issues = GitHubData.get_issues(owner, repo)
    prs = GitHubData.get_prs(owner, repo)

    docs = []

    docs.append(readme)
    docs.extend(issues)
    docs.extend(prs)

    chunks = []
    for d in docs:
        chunks.extend(chunk_text(str(d)))

    add_chunks(chunks)

# =========================================================
# LLM EVALUATOR
# =========================================================

class Evaluator:

    def run(self, prompt):
        cache_key = hashlib.md5(prompt.encode()).hexdigest()

        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {"role": "system", "content": "Return ONLY valid JSON true/false."},
                {"role": "user", "content": prompt}
            ],
            temperature=0
        )

        text = response.choices[0].message.content
        match = re.search(r"\{.*\}", text, re.S)
        return json.loads(match.group() if match else "{}")

# =========================================================
# RAG EVALUATION FUNCTIONS
# =========================================================

def evaluate_firstpart(evaluator):

    
    roadmap_chunks = retrieve("roadmap future plans milestones")
    security_chunks = retrieve("security SECURITY.md vulnerability audit encryption")
    ci_chunks = retrieve("github actions CI testing continuous integration")
    community_chunks = retrieve("discord slack mailing list communication website newsletter")

    context = "\n".join(
    roadmap_chunks +
    security_chunks +
    ci_chunks +
    community_chunks
)

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit evidence.
- Do NOT assume or infer.
- If unclear -> FALSE.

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

Return JSON:
{{
  "communicate_roadmap": true/false
  "provide_coding_standard": true/false
  "conduct_security_reviews": true/false
  "industry_standard_security": true/false
    "store_project_in_public_repository_with_version_control": true/false
    "uses_public_communication": true/false
    "provides_newsletter": true/false
    "provide_community_website": true/false
    

}}

Evidence:
{context}
"""

    return evaluator.run(prompt)


def evaluate_secondpart(evaluator):
    issues_usage = retrieve("github issues bug tracker")
    feedback = retrieve("issue comments discussion responses maintainer reply")
    requirements = retrieve("feature request task milestone backlog planning")

    ci_chunks = retrieve(
        "continuous integration github actions CI pipeline workflow build"
    )

    test_chunks = retrieve(
        "unit tests automated testing pytest test suite"
    )

    coverage_chunks = retrieve(
        "code coverage coverage report codecov coverage threshold"
    )

    workflow_chunks = retrieve(
        "github actions workflow CI public checks status build status"
    )

    review_chunks = retrieve(
        "pull request code review approval discussion review comments"
    )

    context = "\n".join(
        issues_usage +
        feedback +
        requirements +
        ci_chunks +
        test_chunks +
        coverage_chunks +
        workflow_chunks +
        review_chunks
    )

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit evidence.
- Do NOT assume or infer.
- If unclear -> FALSE.

Practices:
file_issues_in_issue_tracker:
TRUE if issues exist and are used.

act_on_feedback:
TRUE if issues have comments or responses.

manage_requirements_explicitly:
TRUE if issues describe features, tasks, or requirements.

conduct_code_reviews:
TRUE if pull requests show review comments, approvals, or discussion.

implement_continuous_integration:
TRUE if CI systems like GitHub Actions, Travis CI, or GitLab CI exist.

provide_executable_tests:
TRUE if automated tests exist and run.

define_code_coverage_targets:
TRUE if coverage tools or thresholds are defined.

execute_tests_in_public_workflow:
TRUE if CI runs publicly on commits or PRs.

Return JSON only:

{{
    "file_issues_in_issue_tracker": boolean,
  "act_on_feedback": boolean,
  "manage_requirements_explicitly": boolean
  "conduct_code_reviews": true/false,
  "implement_continuous_integration": true/false,
  "provide_executable_tests": true/false,
  "define_code_coverage_targets": true/false,
  "execute_tests_in_public_workflow": true/false
 
}}

Evidence:
{context}
"""

    return evaluator.run(prompt)

    return evaluator.run(prompt)

# =========================================================
# FINAL FUNCTION
# =========================================================

def run_rag(owner, repo):

    build_rag(owner, repo)

    evaluator = Evaluator()

    roadmap = evaluate_firstpart(evaluator)
    ci = evaluate_secondpart(evaluator)

    return {
        "roadmap": roadmap,
        "ci": ci
    }

# =========================================================
# RUN
# =========================================================

result = run_rag("wadpac", "GGIR")
print(result)