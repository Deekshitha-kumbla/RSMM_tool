import os
from dotenv import load_dotenv
from .get_softwarepmdata import GetSPMData
from .get_resoftmdata import GetRSMData
import pandas as pd
from datetime import datetime
import requests

spmdata = GetSPMData()
rsmm=GetRSMData()


class GetCommunityData:
    

    @staticmethod
    def get_file_content_lower(owner, repo, fname):
     try:
        content = spmdata.get_file_content(owner, repo, fname)

        if not content:
            return ""

        if not isinstance(content, str):
            content = str(content)

        return content.lower()

     except Exception:
        return ""


    @staticmethod
    def file_exists(owner, repo, fname):
        try:
            return spmdata.get_file_content(owner, repo, fname) is not None
        except:
            return False
        
    def imposes_community_norms_keywords(owner, repo):
     doc_files = ["README.md", "docs/index.md",  "CODE_OF_CONDUCT.md",
        "CONTRIBUTING.md"]
     keywords = [
        "community norms", "code of conduct", "contribution guidelines",
        "behaviour rules", "report misconduct", "responsibilities"
    ]
     for doc in doc_files:
        content = GetSPMData.get_file_content(owner, repo, doc)
        content = content.lower() if content else ""
        if any(word in content for word in keywords):
            return True
     return False
   

    def pr_response_time_ok(owner, repo, max_hours=24, max_prs=50):
     """
    Check if all merged PRs were closed within max_hours.
    Returns True if all PRs are within the threshold, False otherwise.
    """
     url = f"https://api.github.com/repos/{owner}/{repo}/pulls?state=closed&per_page={max_prs}"
     resp = requests.get(url, headers=GetSPMData.headers)
     if not resp.ok:
        return False

     prs = resp.json()
     for pr in prs:
        if pr.get("merged_at"):
            created = pd.to_datetime(pr["created_at"])
            closed = pd.to_datetime(pr["closed_at"])
            delta_hours = (closed - created).total_seconds() / 3600
            if delta_hours > max_hours:
                return False  # Found a PR exceeding threshold

     return True  # All PRs are within the max_hours limit

    @staticmethod
    def detect_partnership_practices(owner, repo):
      return {
        "Acknowledge partners and funding agencies on website": rsmm.find_keywords_in_files(
           owner, repo, 
            ["README.md", "FUNDING.yml", "docs/funding.md", "docs/partners.md"],
            ["funding", "supported by", "sponsored", "grant", "funder", "acknowledgement", "donor", "backer", "nsf", "eu", "nih"]
        ),

        "Develop advanced partnership model": rsmm.find_keywords_in_files(
           owner, repo, 
            ["README.md", "docs/partners.md", "docs/governance.md"],
            ["strategic partner", "consortium", "joint development", "collaboration model", "partnership framework", "mou", "industry partnership"]
        ),
        #"Impose community norms": GetCommunityData.imposes_community_norms_keywords(owner, repo),
        
    }


    @staticmethod
    def detect_community_practices(owner, repo):
        return {
            "Impose community norms": GetCommunityData.file_exists(owner, repo, "CONTRIBUTING.md") or
                GetCommunityData.imposes_community_norms_keywords(owner, repo),
            "Onboard researchers as part of the community": rsmm.find_keywords_in_files(owner, repo,
                ["CONTRIBUTING.md", "GETTING_STARTED.md", "README.md"],
                ["researcher onboarding", "first time contributor", "new contributor", "how to start"]),
            "Develop code of conduct": GetCommunityData.file_exists(owner, repo, "CODE_OF_CONDUCT.md") or
                GetCommunityData.file_exists(owner, repo, ".github/CODE_OF_CONDUCT.md"),
            "Appoint support team": rsmm.find_keywords_in_files(owner, repo,
                ["README.md", "docs/support.md"],
                ["support team", "maintainers", "triage team"]),
            "Organize community events": rsmm.find_keywords_in_files(owner, repo,
                ["README.md", "docs/events.md"],
                ["event", "hackathon", "webinar", "conference", "community meeting", "meetup"]),
            "Provide front page chat support": rsmm.find_keywords_in_files(owner, repo,
                ["README.md"],
                ["gitter", "slack", "discord", "chat"]),
            "Focus on diversity and inclusion": rsmm.find_keywords_in_files(owner, repo,
                ["CODE_OF_CONDUCT.md", "README.md", "DIVERSITY.md"],
                ["diversity", "inclusion", "inclusive", "equity", "underrepresented"])
        }

    @staticmethod
    def detect_developer_practices(owner, repo):
        return {
            "Make developer names and roles publicly available": any([
                GetCommunityData.file_exists(owner, repo, "MAINTAINERS.md"),
                GetCommunityData.file_exists(owner, repo, "CONTRIBUTORS.md"),
                GetCommunityData.file_exists(owner, repo, ".github/CODEOWNERS"),
                rsmm.find_keywords_in_files(owner, repo,
                    ["README.md", ".github/MAINTAINERS.md", ".github/CONTRIBUTORS.md", ".github/CODEOWNERS"],
                    ["maintainers", "core team", "lead developer", "developer", "contributors"])
            ]),
            "Document how to join the team": GetCommunityData.file_exists(owner, repo, "CONTRIBUTING.md") or
                rsmm.find_keywords_in_files(owner, repo,
                    ["README.md", "CONTRIBUTING.md", "docs/join.md"],
                    ["how to join", "become a maintainer", "join us", "contribute", "application process"]),
            "Set maximum response time for pull requests": rsmm.find_keywords_in_files(owner, repo,
                ["CONTRIBUTING.md", "README.md"],
                ["respond within", "response time", "we review", "pull request turnaround",  "respond within",
 
    "within 24 hours",
    "within 48 hours",
    "sla",
    "turnaround time",
    "review time",
    "we aim to respond",
    "expected response time"]),
            "Provide access to developer training and skill development": rsmm.find_keywords_in_files(owner, repo,
                ["README.md", "docs/TRAINING.md", "TRAINING.md", "onboarding.md"],
                ["developer training", "mentorship", "onboarding", "learning", "skill development", "tutorials"])
        }
    def evaluate_license_regularly(owner, repo):
     # Check README.md for relevant keywords
     #content = GetSPMData.get_file_content(owner, repo, "README.md").lower()
     #readme_exists, readme_data = GetSPMData.get_file_exists(owner, repo, "README.md")
     keywords = ["license review", "annually reviewed", "license update", "re-evaluated"]
     content = GetSPMData.get_file_content(owner, repo, "README.md")

     if not content:
        return False

     content = content.lower() if content else ""

     if any(k in content for k in keywords):
        return True
     

     # Check LICENSE file last updated date
     license_exists, license_data = GetSPMData.get_file_exists(owner, repo, "LICENSE")
     if license_exists and license_data:
        # GitHub returns last modified date in 'git_url' object or via commits API
        license_path = license_data.get("path")
        commits_url = f"https://api.github.com/repos/{owner}/{repo}/commits?path={license_path}&per_page=1"
        resp = requests.get(commits_url, headers=GetSPMData.headers)
        if resp.ok:
            commit = resp.json()[0]
            last_update = commit["commit"]["committer"]["date"]
            last_update_year = datetime.strptime(last_update, "%Y-%m-%dT%H:%M:%SZ").year
            current_year = datetime.utcnow().year
            if current_year - last_update_year <= 1:
                return True  # LICENSE updated within last year

     return False
    @staticmethod
    def detect_license_practices(owner, repo):
        license_file = GetCommunityData.get_file_content_lower(owner, repo, "LICENSE")
        readme_file = GetCommunityData.get_file_content_lower(owner, repo, "README.md")

        return {
            "Select a license": GetCommunityData.file_exists(owner, repo, "LICENSE"),
            
            "Get institutional support for license choice": any(keyword in license_file + readme_file for keyword in [
                "institution", "university", "legal team", "tech transfer", "corporate counsel"
            ]),
            
            "Evaluate license policy regularly": GetCommunityData.evaluate_license_regularly(owner, repo)
        }
        
    