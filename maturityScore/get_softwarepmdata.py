import aiohttp
import asyncio
import re
import os
import requests
from dotenv import load_dotenv
import base64
import yaml
import time
from openpyxl import Workbook

load_dotenv() 

class GetSPMData:
 
  
  token = os.getenv('GITHUB_TOKEN')
  headers = {
    "Accept": "application/vnd.github.v3+json",  
    "Authorization": f"token {token}"
               
}
  

  GITHUB_API_BASE= "https://api.github.com"
  def __init__(self):
        self.data = None
    
  '''@staticmethod
  def get_additional_content(owner, repo, filename):
    url = f"https://api.github.com/repos/{owner}/{repo}/contents/{filename}"
   
    response = requests.get(url, headers=GetSPMData.headers)
    return response.status_code == 200'''
  
  def communicates_roadmap(owner, repo):

    # 🔹 1. Check roadmap files (STRONG signal)
    roadmap_files = ["ROADMAP.md", "roadmap.md", "docs/roadmap.md"]
    for file in roadmap_files:
        content = GetSPMData.get_file_content(owner, repo, file)
        if content:
            return True

    # 🔹 2. Check README for roadmap (keywords + intent)
    readme_content = GetSPMData.get_file_content(owner, repo, "README.md")
    readme_content = readme_content.lower() if readme_content else ""
    if readme_content:
        text = readme_content

        keyword_matches = [
            "roadmap",
            "future plans",
            "future work",
            "planned features",
            "upcoming features",
            "next steps",
            "planned improvements"
        ]

        intent_phrases = [
            "we plan to",
            "we will add",
            "next release",
            "coming soon",
            "to be added"
        ]

      
        if "no roadmap" in text:
            return False

        if any(k in text for k in keyword_matches) or any(p in text for p in intent_phrases):
            return True

    # 🔹 3. Check Milestones (ONLY if future-oriented)
    milestones_url = f"https://api.github.com/repos/{owner}/{repo}/milestones"
    milestones_resp = requests.get(milestones_url, headers=GetSPMData.headers)

    if milestones_resp.ok:
        milestones = milestones_resp.json()

        future_keywords = ["future", "next", "planned", "upcoming", "v2", "v3"]

        for m in milestones:
            if m.get("state") != "open":
                continue  # ignore past milestones

            #text = (m.get("title", "") + " " + m.get("description", "")).lower()
            text = ((m.get("title") or "") + " " + (m.get("description") or "")).lower()

            if any(k in text for k in future_keywords):
                return True

    return False
  def is_bot_user(user):
    if not user:
        return True
    if user.get("type") == "Bot":
        return True
    
    #login = user.get("login", "").lower()
    login = (user.get("login") or "").lower()
    bot_keywords = ["bot", "dependabot", "github-actions"]
    
    return any(k in login for k in bot_keywords)
  def is_core_contributor(issue):
    """
    Determine if the issue author is a core contributor.

    Args:
        issue (dict): GitHub issue object

    Returns:
        bool: True if core contributor, False otherwise
    """
    association = issue.get("author_association") or ""

    return association in ["OWNER", "MEMBER", "COLLABORATOR"]
  

  
  # ------------------ GET ISSUES ------------------
  @staticmethod
  def get_issues(owner, repo, state="all", per_page=100, max_pages=3):
    issues = []
    page = 1
    
    while page <= max_pages:
        url = f"https://api.github.com/repos/{owner}/{repo}/issues"
        params = {
            "state": state,
            "per_page": per_page,
            "page": page
        }

        response = requests.get(url, headers=GetSPMData.headers, params=params)
        
        if response.status_code != 200:
        
            return []

        data = response.json()

        if not data:
            break

        # Remove PRs
        pure_issues = [item for item in data if "pull_request" not in item]

        issues.extend(pure_issues)
        page += 1

    return issues


# ------------------ GET FORKS LIST ------------------
  @staticmethod
  def get_forks_list(owner, repo, max_pages=2):
    forks = []
    page = 1

    while page <= max_pages:
        url = f"https://api.github.com/repos/{owner}/{repo}/forks"
        params = {"per_page": 100, "page": page}

        response = requests.get(url, headers=GetSPMData.headers, params=params)

        if response.status_code != 200:
            #print(f"Error fetching forks: {response.status_code}")
            return []

        data = response.json()

        if not data:
            break

        forks.extend(data)
        page += 1

    return forks


# ------------------ GET CORE CONTRIBUTORS ------------------
  @staticmethod
  def get_core_contributors(owner, repo, top_n=10, max_pages=2):
    contributors = []
    page = 1

    while page <= max_pages:
        url = f"https://api.github.com/repos/{owner}/{repo}/contributors"
        params = {"per_page": 100, "page": page}

        response = requests.get(url, headers=GetSPMData.headers, params=params)

        if response.status_code != 200:
            print(f"Error fetching contributors: {response.status_code}")
            return set()

        data = response.json()

        if not data:
            break

        contributors.extend(data)
        page += 1

    # Sort and take top contributors
    contributors_sorted = sorted(
        contributors,
        key=lambda x: x.get("contributions", 0),
        reverse=True
    )

    core = contributors_sorted[:top_n]

    return {user.get("login") for user in core if user.get("login")}

  def get_issue_comments(owner, repo, issue_number, token=None, max_comments=None):
    """
    Fetch comments for a GitHub issue with pagination and basic error handling.

    Args:
        owner (str): repo owner
        repo (str): repo name
        issue_number (int): issue number
        token (str): GitHub token 
        max_comments (int): optional limit to stop early

    Returns:
        list: list of comment objects
    """

    url = f"https://api.github.com/repos/{owner}/{repo}/issues/{issue_number}/comments"

    #headers = {
        #"Accept": "application/vnd.github+json"
    #}

    #if token:
       # headers["Authorization"] = f"Bearer {token}"

    comments = []
    page = 1

    while True:
        params = {
            "per_page": 100,
            "page": page
        }

        try:
            response = requests.get(url, headers=GetSPMData.headers, params=params)

            #  Handle rate limit
            if response.status_code == 403:
                print(" Rate limit hit. Sleeping for 60 seconds...")
                time.sleep(60)
                continue

            if response.status_code != 200:
                print(f" Error {response.status_code} while fetching comments")
                break

            data = response.json()

            if not data:
                break  # no more pages

            comments.extend(data)

            # 🔹 Optional early stop (performance)
            if max_comments and len(comments) >= max_comments:
                return comments[:max_comments]

            page += 1

        except requests.exceptions.RequestException as e:
            print(f" Request failed: {e}")
            break

    return comments
  @staticmethod
  def requirementsCapability(repo_data, owner, repo):
    capabilities = {
        "File issues in an issue tracker": False,
        "Act on feedback": False,
        "Manage requirements explicitly": False,
        "Perform release management": False,
        "Communicate roadmap": False
    }

   
    issues = []

# 1. Check if issues are enabled
    if repo_data.get("has_issues"):
      capabilities["File issues in an issue tracker"] = True

# 2. Fetch issues
    issues_url = f"https://api.github.com/repos/{owner}/{repo}/issues?state=all&per_page=30"
    issues_resp = requests.get(issues_url, headers=GetSPMData.headers)

    if issues_resp.ok:
       issues = issues_resp.json()
    else:
       print("⚠️ Failed to fetch issues")

    has_feedback_action = False

# 3. Loop through issues
    for issue in issues:
    # Skip pull requests
     if "pull_request" in issue:
        continue

     issue_author = issue.get("user")

    # Skip bot-created issues
     if GetSPMData.is_bot_user(issue_author):
        continue

    # 🔹 Get comments
     comments = GetSPMData.get_issue_comments(owner, repo, issue["number"])

     human_commenters = set()
     maintainer_participation = False

    # 🔹 Analyze comments
     for c in comments:
        user = c.get("user")
        if not user or GetSPMData.is_bot_user(user):
            continue

        # Track human discussion
        human_commenters.add(user.get("login"))

        # Correct maintainer detection using author_association
        association = c.get("author_association")

        if association in ["OWNER", "MEMBER", "COLLABORATOR", "CONTRIBUTOR"]:
            maintainer_participation = True

    # 🔹 Condition 1: real human discussion exists
     has_discussion = len(human_commenters) >= 1

    # 🔹 Condition 2: issue closed
     is_closed = issue.get("state") == "closed"

    # 🔹 Final decision logic
     if has_discussion and (is_closed or maintainer_participation):
        has_feedback_action = True
        break

# 4. Store result
    capabilities["Act on feedback"] = has_feedback_action
    
    

    # 🔹 Releases
    # 🔹 Check GitHub Releases first (preferred signal)
    releases_url = f"https://api.github.com/repos/{owner}/{repo}/releases"
    resp = requests.get(releases_url, headers=GetSPMData.headers)

    if resp.ok and len(resp.json()) > 0:
       capabilities["Perform release management"] = True

    else:
    # 🔹 Only check tags if releases are NOT found
       tags_url = f"https://api.github.com/repos/{owner}/{repo}/tags"
       tags_resp = requests.get(tags_url, headers=GetSPMData.headers)

       if tags_resp.ok and len(tags_resp.json()) > 0:
        capabilities["Perform release management"] = True

    
    has_requirements = False

    # 🔹 1. Check requirement-specific files (NOT generic docs)
    requirement_files = [
    "requirements.md",
    "spec.md",
    "specification.md",
    
]

    for file in requirement_files:
      exists, _ = GetSPMData.get_file_exists(owner, repo, file)
      if exists:
        has_requirements = True
        break


# 🔹 2. Check issues for requirement-like content
    requirements_in_issues = False

    for issue in issues[:20]:  # limit for performance
     if "pull_request" in issue:
        continue

     title = (issue.get("title") or "").lower()
     body = (issue.get("body") or "").lower()
     text = title + " " + body

     if any(keyword in text for keyword in [
        "feature",
        "enhancement",
        "feature request",
        "new feature",
        "request"
    ]):
        requirements_in_issues = True
        break


# 🔹 3. Final decision
    if has_requirements or requirements_in_issues:
        capabilities["Manage requirements explicitly"] = True
    

    # 🔹 Roadmap
    capabilities["Communicate roadmap"] = GetSPMData.communicates_roadmap(owner, repo)

    return capabilities
    
  @staticmethod

  def get_file_exists(owner, repo, path):
    url = f"{GetSPMData.GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}"
    response = requests.get(url, headers=GetSPMData.headers)
    if response.status_code == 200:
        return True, response.json() 
    return False, None


  @staticmethod
  def get_file_content(owner, repo, filename):
    url = f"https://api.github.com/repos/{owner}/{repo}/contents/{filename}"
    response = requests.get(url, headers=GetSPMData.headers)

    if response.status_code != 200:
        return None

    data = response.json()

    #  handle directory case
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
        except Exception:
            return None

    return content
  def list_files_in_dir(owner, repo, path):
    exists, data = GetSPMData.get_file_exists(owner, repo, path)
    if exists and isinstance(data, list):
        return data  # list of files in the folder
    return []

  def list_github_workflow_files(owner, repo):
        url = f"{GetSPMData.GITHUB_API_BASE}/repos/{owner}/{repo}/contents/.github/workflows"
        response = requests.get(url, headers=GetSPMData.headers)
        if response.status_code == 200:
           return [item["name"] for item in response.json() if item["name"].endswith(".yml")]
        return []

# -------------------- Feature Detection --------------------

  def has_coding_standard(owner, repo):
    # Check for standard config files (automated linting/formatting)
    config_files = [
        ".pylintrc", ".flake8", ".editorconfig", ".eslintrc.json",
        ".prettierrc", "setup.cfg", ".stylelintrc", "tslint.json"
    ]
    if any(GetSPMData.get_file_exists(owner, repo, f) for f in config_files):
        return True

    # Check for documentation mentioning coding style
    doc_files = ["CONTRIBUTING.md", "README.md", "CODE_STYLE.md"]
    keywords = ["code style", "coding standard", "lint", "formatting", "pep8", "naming convention"]

    for doc in doc_files:
        content = GetSPMData.get_file_content(owner, repo, doc)
        content = content.lower() if content else ""
        if any(word in content for word in keywords):
            return True

    return False


  def pr_has_reviews(owner, repo, pr_number):
    """Check if a PR has at least one actual review."""
    reviews_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}/reviews"
    resp = requests.get(reviews_url, headers=GetSPMData.headers)
    if resp.ok:
        reviews = resp.json()
        return len(reviews) > 0
    return False

  def conducts_code_reviews(owner, repo):
    """Return True if at least one merged PR has an actual review."""
    page = 1
    per_page = 30  # GitHub default
    while True:
        url = f"{GetSPMData.GITHUB_API_BASE}/repos/{owner}/{repo}/pulls?state=closed&per_page={per_page}&page={page}"
        response = requests.get(url, headers=GetSPMData.headers)
        if not response.ok:
            break

        prs = response.json()
        if not prs:
            break  # no more PRs

        for pr in prs:
            if pr.get("merged_at"):  # only consider merged PRs
                pr_number = pr["number"]
                if GetSPMData.pr_has_reviews(owner, repo, pr_number):
                    return True  # found at least one reviewed PR

        page += 1  # next page

    return False

  # -------------------- CI / Crash / Security Checks --------------------

  def has_ci(owner, repo):
    """
    Detect if the repository has a CI setup in GitHub workflows
    and includes build/test commands.
    """
    workflow_files = GetSPMData.list_files_in_dir(owner, repo, ".github/workflows")
    for wf in workflow_files:
        if isinstance(wf, dict):
            name = wf.get("name", "")
            if name.endswith((".yml", ".yaml")):
                content = requests.get(wf["download_url"]).text
                
                try:
                    workflow = yaml.safe_load(content)
                except Exception:
                    continue
                jobs = workflow.get("jobs", {})
                for job in jobs.values():
                    for step in job.get("steps", []):
                        if "run" in step:
                            command = step["run"].lower()
                            if any(word in command for word in ["test", "build", "compile", "lint"]):
                                return True
    return False


  def uses_crash_reporting(owner, repo):
    """
    Detect if the repository uses crash reporting tools
    like Sentry, Rollbar, Bugsnag in files or workflows.
    """
    crash_tools = ["sentry", "rollbar", "bugsnag"]

    files_to_check = ["requirements.txt", "README.md", "package.json"]
    for file in files_to_check:
        content = GetSPMData.get_file_content(owner, repo, file)
        content = content.lower() if content else ""
        if any(tool in content for tool in crash_tools):
            return True

    # Also check workflows
    workflow_files = GetSPMData.list_files_in_dir(owner, repo, ".github/workflows")
    for wf in workflow_files:
        if isinstance(wf, dict):
            name = wf.get("name", "")
            if name.endswith((".yml", ".yaml")):
                content = GetSPMData.get_file_content(owner, repo, f".github/workflows/{name}")
                content = content.lower() if content else ""
                if any(tool in content for tool in crash_tools):
                    return True

    return False


  def conducts_security_reviews(owner, repo):
    """
    Detect if the repository has security reviews or uses security tools.
    """
    security_tools = ["bandit", "safety", "snyk", "dependabot", "codeql"]

    # Check SECURITY.md
    exists, _ = GetSPMData.get_file_exists(owner, repo, "SECURITY.md")
    if exists:
        return True

    # Check dependency files
    dep_files = ["requirements.txt", "pyproject.toml", "package.json"]
    for file in dep_files:
        content = GetSPMData.get_file_content(owner, repo, file)
        content = content.lower() if content else ""
        if any(tool in content for tool in security_tools):
            return True

    # Check GitHub workflows
    workflow_files = GetSPMData.list_files_in_dir(owner, repo, ".github/workflows")
    for wf in workflow_files:
        if isinstance(wf, dict):
            name = wf.get("name", "")
            if name.endswith((".yml", ".yaml")):
                content = GetSPMData.get_file_content(owner, repo, f".github/workflows/{name}")
                content = content.lower() if content else ""
                if any(tool in content for tool in security_tools):
                    return True

    return False



  def defines_coverage_targets(owner, repo):
       files = [".coveragerc", ".codecov.yml", ".github/codecov.yml"]
       return any(GetSPMData.get_file_exists(owner, repo, f) for f in files)
     
  def measures_project_stability(owner, repo):
    # Check CI configuration files
    ci_files = [
        ".github/workflows", ".travis.yml", "circle.yml",
        "azure-pipelines.yml", ".gitlab-ci.yml"
    ]
    for path in ci_files:
        if GetSPMData.get_file_exists(owner, repo, path):
            return True

    # Check README for stability badges
    readme = GetSPMData.get_file_content(owner, repo, "README.md")
    content = content.lower() if content else ""
    stability_keywords = [
        "build status", "ci", "actions", "travis", "circleci",
        "codecov", "coveralls", "coverage"
    ]
    if any(k in readme for k in stability_keywords):
        return True

    # Check for test tools in dependency files
    dep_files = ["requirements.txt", "pyproject.toml", "package.json"]
    test_tools = ["pytest", "unittest", "jest", "mocha", "nose", "tox"]
    for dep in dep_files:
        content = GetSPMData.get_file_content(owner, repo, dep)
        content = content.lower() if content else ""
        if any(t in content for t in test_tools):
            return True

    # Check for dependabot or code analysis workflows
    extra_files = [".github/dependabot.yml", "codeql-analysis.yml", "sonar-project.properties"]
    for f in extra_files:
        if GetSPMData.get_file_exists(owner, repo, f):
            return True

    return False
  def get_workflow_runs(owner, repo):
    url = f"{GetSPMData.GITHUB_API_BASE}/repos/{owner}/{repo}/actions/runs"
    
    response = requests.get(url, headers=GetSPMData.headers)

    if response.status_code != 200:
        return []

    return response.json().get("workflow_runs", [])
  def runs_tests_in_workflow(owner, repo):
    test_keywords = [
        "test", "pytest", "ctest", "unittest",
        "tox", "nox", "jest", "mocha",
        "cargo test", "go test", "gradle test",
         "vitest",
        "mvn", "gradle",
      
        "ctest", "make",
        "check-r-package", "testthat"
    ]

    runs = GetSPMData.get_workflow_runs(owner, repo)

    workflow_files = set()
    for run in runs:
        path = run.get("path")
        if path:
            workflow_files.add(path.split("/")[-1])

    for wf in workflow_files:
        content = GetSPMData.get_file_content(
            owner, repo, f".github/workflows/{wf}"
        )

        if not content:
            continue

        
        content_lower = content.lower() if content else ""
        for line in content_lower.splitlines():
            if "run:" in line:
                if any(k in line for k in test_keywords):
                    return True

    return False
  
  
  
  
  def follows_industry_security_standards(owner, repo):
    """Check if a repo follows common industry security standards."""

    # Look for common security framework references in documentation
    doc_files = ["README.md", "SECURITY.md", "CONTRIBUTING.md"]
    keywords = [
        "owasp", "iso 27001", "nist", "cwe", "cvss", "cve", 
        "asvs", "mitre", "ssdf", "gdpr", "soc2"
    ]

    for doc in doc_files:
        content = GetSPMData.get_file_content(owner, repo, doc)
        content = content.lower() if content else ""
        if any(word in content for word in keywords):
            return True

    # Also check for automated security tools or configs in workflows
    security_tools = ["codeql", "dependabot", "snyk", "bandit", "safety"]
    workflows = GetSPMData.list_files_in_dir(owner, repo, ".github/workflows")

    if not isinstance(workflows, list):
        return False  # unexpected format

    for wf_obj in workflows:
        # Ensure wf_obj is a dict with required keys
        if not isinstance(wf_obj, dict):
            continue

        name = wf_obj.get("name")
        download_url = wf_obj.get("download_url")
        if not name or not download_url:
            continue

        if not isinstance(name, str) or not name.endswith((".yml", ".yaml")):
            continue

        try:
            content = requests.get(download_url).text.lower()
        except Exception:
            continue

        if any(tool in content for tool in security_tools):
            return True

    return False

  def has_executable_tests(owner, repo):
    test_dirs = ["tests", "test", "src/test/java"]
    #test_patterns = ["test_", "_test", ".spec", ".test"] #not all repo follows this
    for path in test_dirs:
        exists, files = GetSPMData.get_file_exists(owner, repo, path)

        if exists:
            return True 
    #for path in test_dirs:
        #exists, files = GetSPMData.get_file_exists(owner, repo, path)
        #if not exists or not isinstance(files, list):
            #continue

        #for f in files:
            #fname = f["name"].lower()
           # if any(pattern in fname for pattern in test_patterns):
               # return True  # Found at least one executable test file

    return False 

  

# -------------------- Analyzer Function --------------------
  @staticmethod
  def get_codeQualitysecuritycapability(owner, repo):
     

      results = {
        "Provide a coding standard": GetSPMData.has_coding_standard(owner, repo),
        "Conduct code reviews": GetSPMData.conducts_code_reviews(owner, repo),
       "Implement continuous integration": GetSPMData.has_ci(owner, repo),
        "Provide executable tests": GetSPMData.has_executable_tests(owner, repo),
       "Use crash reporting": GetSPMData.uses_crash_reporting(owner, repo),
       "Conduct security reviews": GetSPMData.conducts_security_reviews(owner, repo),
        "Measure project stability continuously": GetSPMData.measures_project_stability(owner, repo),
        "Define code coverage targets": GetSPMData.defines_coverage_targets(owner, repo),
       "Execute tests in a public workflow": GetSPMData.runs_tests_in_workflow(owner, repo),
        "Follow an industry standard for security": GetSPMData.follows_industry_security_standards(owner, repo)
       }

      return results
  def get_repo_metadata(owner, repo):
    url = f"https://api.github.com/repos/{owner}/{repo}"
    response = requests.get(url, headers=GetSPMData.headers)
    return response.json() if response.ok else {}


# ----------- Feature Detectors -----------

  def is_public_repo(repo_data):
    return not repo_data.get("private", True) #if repo is "private" (true) returns false , 'not' boolean operator is used


  def uses_public_communication(owner, repo):
    keywords = ["discord", "slack", "gitter", "zulip", "matrix", "forum", "discussions"]
    for file in ["README.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md"]:
        content = GetSPMData.get_file_content(owner, repo, file)
        content = content.lower() if content else ""
        if any(word in content for word in keywords):
            return True
    return False


  def provides_newsletter(owner, repo):
    content = GetSPMData.get_file_content(owner, repo, "README.md")
    content = content.lower() if content else ""
    return any(term in content for term in ["newsletter", "subscribe", "mailchimp", "substack"])


  def has_community_platform(repo_data, owner, repo):

    # 1. GitHub Discussions
    if repo_data.get("has_discussions"):
        return True

    # 2. README content
    readme = GetSPMData.get_file_content(owner, repo, "README.md") or ""
    readme = readme.lower()

    community_platforms = [
        "discord.gg",
        "slack.com",
        "gitter.im",
        "discourse",
        "groups.google.com",
        "reddit.com",
        "stackoverflow.com"
    ]

    if any(platform in readme for platform in community_platforms):
        return True

    # 3. Generic fallback (community + link)
    if "community" in readme and "http" in readme:
        return True

    return False


# ----------- Main Analyzer -----------
  @staticmethod
  def get_communityCapability(owner, repo):
    repo_data = GetSPMData.get_repo_metadata(owner, repo)

    results = {
        "Store project in public repository with version control": GetSPMData.is_public_repo(repo_data),
        "Use public communication platform": GetSPMData.uses_public_communication(owner, repo),
        "Provide news letter": GetSPMData.provides_newsletter(owner, repo),
        "Provide community website": GetSPMData.has_community_platform(repo_data, owner, repo)
    }

    return results