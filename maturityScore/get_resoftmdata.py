import aiohttp
import asyncio
import re
import os
import requests
from dotenv import load_dotenv
import base64
from .get_softwarepmdata import GetSPMData
spmdata=GetSPMData()
class GetRSMData:
    

  GITHUB_API_BASE= "https://api.github.com"

  def __init__(self):
        self.data = None
    
  @staticmethod
  def find_keywords_in_files(owner, repo, files, keywords):
    keywords = [k.lower() for k in keywords]

    for fname in files:
        try:
            content = spmdata.get_file_content(owner, repo, fname)
     
            if not content:
                continue

            content = content.lower()
            if any(keyword in content for keyword in keywords):
                return True

        except Exception as e:
            print(f"Error reading {fname}: {e}")
            continue

    return False
  @staticmethod
  def defines_clear_audience(owner, repo):
    candidate_files = [
        "README.md", "CONTRIBUTING.md", "docs/index.md", "docs/overview.md"
    ]

    # Broadened set of phrases that imply user intent
    audience_keywords = [
        "target audience", "intended users", "intended for", "for developers",
        "for researchers", "for educators", "for students", "for data scientists",
        "end users", "our users", "stakeholders", "designed for", "meant for",
        "this project helps", "use case", "users can", "developers can"
    ]

    for fname in candidate_files:
        content = spmdata.get_file_content(owner, repo, fname)
        content = content.lower() if content else ""
        if any(keyword in content for keyword in audience_keywords):
            return True

    return False

  @staticmethod
  def mentions_impact_measurement(owner, repo):
    files = ["README.md", "IMPACT.md", "docs/impact.md", "ANALYTICS.md"]
    keywords = ["impact measurement", "survey", "evaluation", "analytics", "metrics", "goal", "success",
                 "impact analysis", "measure impact", "impact assessment",

        # metrics & analytics
       "kpis", "analytics", "usage metrics", "performance metrics",
        
        "publications", "citations", "citation count", "h-index", "altmetrics",

   

        # research context
        "scientific impact", "research impact", "impact evaluation",
        "evidence of impact", "case study",

        # user/community signals
        "user study", "user survey", "feedback analysis", "user metrics",
        "adoption metrics", "community growth",

        # goals/outcomes
        "success metrics", "goals", "objectives", "outcomes", "impact goals"]

    for fname in files:
        content = spmdata.get_file_content(owner, repo, fname)
        content = content.lower() if content else ""
        if any(word in content for word in keywords):
            return True
    return False

  def evaluates_audience_goals(owner, repo):

    # --- 1. Explicit signals ---
    keywords = [
        "user feedback", "user survey", "usability testing",
        "evaluate", "user satisfaction", "feedback form",
        "survey", "collect feedback", "beta testing",
         # evaluation
        "evaluate users", "user evaluation", "user satisfaction",
        "satisfaction score", "nps", "net promoter score",

        # engagement
        "user engagement", "engagement metrics", "retention",
        "active users", "usage patterns",

        # iteration
        "beta testing", "pilot study", "early users", "user validation",
        
    ]

    candidate_files = [
        "README.md",
        "docs/feedback.md",
        ".github/ISSUE_TEMPLATE/feedback.md"
    ]

    for fname in candidate_files:
        content = spmdata.get_file_content(owner, repo, fname) or ""
        content = content.lower()

        if any(k in content for k in keywords):
            return True

    # --- 2. Implicit signal ---
    issues = spmdata.get_issues(owner, repo)
    
    external_addressed = 0
    total_external = 0

    for issue in issues:
        is_closed = issue.get("state") == "closed"

        # use author_association
        association = issue.get("author_association") or ""
        is_external = association not in ["OWNER", "MEMBER", "COLLABORATOR","CONTRIBUTOR"]

        if is_external:
            total_external += 1

            if is_closed:
                external_addressed += 1

    # --- 3. Decision ---
    if total_external > 0:
        resolution_rate = external_addressed / total_external
        return resolution_rate > 0.3

    return False
  def performs_continuous_impact_measurement(owner, repo):
    impact_tools = ["google analytics", "amplitude", "mixpanel", "matomo", "grafana", "prometheus", "telemetry", "usage stats"]
    files_to_check = ["README.md", "requirements.txt", "package.json", "docs/metrics.md"]

    for f in files_to_check:
        content = spmdata.get_file_content(owner, repo, f)
        content = content.lower() if content else ""
        if any(tool in content for tool in impact_tools):
            return True
    return False
  
  def explores_new_audiences(owner, repo):

    # --- 1. Explicit intent ---
    keywords = [
        "new audience", "new users", "broader audience", "expand audience",
        "localization", "internationalization", "translations", "i18n"
              # expansion
        "new audience", "new users", "broader audience", "expand audience",
        "reach more users", "increase adoption",

        # outreach
        "community outreach", "new community", "user base growth",
        "target audience expansion",

  
    ]

    files = ["README.md", "CHANGELOG.md", "docs/index.md"]

    for fname in files:
        content = spmdata.get_file_content(owner, repo, fname) or ""
        content = content.lower()

        if any(k in content for k in keywords):
            return True

    # --- 2. Implicit signal ---
    issues = spmdata.get_issues(owner, repo)
    
    forks = spmdata.get_forks_list(owner, repo)
    
    issue_authors = set()

    for issue in issues:
        login = issue.get("user", {}).get("login")
        if login:
            issue_authors.add(login)

    core = spmdata.get_core_contributors(owner, repo) or set()

    external_issue_users = issue_authors - core

    # --- 3. Decision ---
    if len(external_issue_users) > 10 or len(forks) > 10:
        return True

    return False
  @staticmethod
  def detect_audience_and_impact_practices(owner, repo):
    
    
   
    return {
        "Define a clear audience for the project": GetRSMData.defines_clear_audience(owner, repo),
        "Perform infrequent impact measurement": GetRSMData.mentions_impact_measurement(owner, repo),
         "Evaluate whether the audience's goals are met":GetRSMData.evaluates_audience_goals(owner, repo),
                     "Perform continuous impact measurement": GetRSMData.performs_continuous_impact_measurement(owner, repo),
                     "Explore new audiences regularly": GetRSMData.explores_new_audiences(owner, repo)
    }


  @staticmethod
  def detect_sustainability_practices(owner, repo):
    return {
        "Acquire temporary funding": GetRSMData.find_keywords_in_files(owner, repo, [
            "README.md", "FUNDING.md", "CITATION.cff", "docs/funding.md", "CITATION",
    "citation",
    "inst/CITATION",
    "docs/CITATION",
    "docs/citation.md"
        ], ["grant", "funded by", "sponsored", "nsf", "nih", "eu horizon",
                "erc", "ukri", "wellcome trust"]),

        "Write software management plan": GetRSMData.find_keywords_in_files(owner, repo, [
            "SOFTWARE_MANAGEMENT_PLAN.md", "MANAGEMENT.md", "README.md", ".github/GOVERNANCE.md"
        ], ["software management plan", "project governance", "maintenance strategy", "governance model", "contribution policy",  "lifecycle", "responsibilities"]),

        "Obtain support from a national research software center": GetRSMData.find_keywords_in_files(owner, repo, [
            "README.md", "docs/about.md", "CITATION.cff", "CITATION",
    "citation",
    "inst/CITATION",
    "docs/CITATION",
    "docs/citation.md"
        ], ["software sustainability institute", "urssi", "numfocus", "chanzuckerberg", "mozilla science", "escience center", "helmholtz", "inria", "csiro", "sloan foundation"]),

        "Acquire viable pathways for project sustainability": GetRSMData.find_keywords_in_files(owner, repo, [
            "README.md", "docs/roadmap.md", "docs/funding.md"
        ], ["sustainability", "long-term support", "business model", "sponsor", "donate", "backing",  "foundation", "open collective", "community-driven"]),

        "Secure continuous funding": GetRSMData.find_keywords_in_files(owner, repo, [
            "README.md", "FUNDING.md"
        ], ["ongoing funding", "continuous support", "institutional funding", "renewed grant",  
                "recurring donation", "sustaining sponsor", "maintenance grant", "endowment", "sponsorship program"
            ]),

        "Define end-of-life policy": GetRSMData.find_keywords_in_files(owner, repo, [
            "README.md", "SECURITY.md", "docs/eol.md", "docs/maintenance.md"
        ], ["end-of-life", "eol", "sunset", "deprecation", "maintenance mode", "retirement plan", "support policy", "deprecation policy", "version support", "lifecycle"])
    }
   
  @staticmethod
  def check_make_code_citable(owner, repo):
    files_to_check = [
        "CITATION.cff",
        "CITATION",
        "citation",
        "inst/CITATION",
        "codemeta.json"
    ]

    for f in files_to_check:
        exists, _ = GetSPMData.get_file_exists(owner, repo, f)
        if exists:
            return True

    return False

    # Step 2: If not, search for citation keywords in README.md
    #return GetRSMData.find_keywords_in_files(
       # owner,
       # repo,
       # ["README.md"],["doi", "zenodo", "how to cite", "citation"])
  @staticmethod
  def detect_visibility_practices(owner, repo):

    

       return {
        "Make code citable":  GetRSMData.check_make_code_citable(owner, repo),

        "Enable indexing of project meta-data":  GetRSMData.find_keywords_in_files(
          owner, repo,  ["CITATION.cff", "codemeta.json", "README.md",  
    "CITATION",
    "citation",
    "inst/CITATION",
    "docs/CITATION",
    "docs/citation.md"],
            ["metadata", "codemeta", "cff-version", "doi", "doi:", "doi.org",  "zenodo", "zenodo.org",]
        ),

        "Promote the project continuously": GetRSMData.find_keywords_in_files(
          owner, repo,  ["README.md"],
            ["twitter.com", "linkedin.com", "youtube.com", "blog", "newsletter", "follow us"]
        ),

        "Publish in a research software directory": GetRSMData.find_keywords_in_files(
           owner, repo, ["README.md", "docs/index.md"],
            ["ascl", "bio.tools", "scicrunch", "software directory", "re3data"]
        ),

        "Acquire research software center acknowledgement":  GetRSMData.find_keywords_in_files(
            owner, repo,["README.md", "CITATION.cff", "CITATION",
    "citation",
    "inst/CITATION",
    "docs/CITATION",
    "docs/citation.md"],
            ["software sustainability institute", "urssi", "numfocus", "mozilla science", "chan zuckerberg initiative", "helmholtz", "inria"]
        ),

        "Enable indexing of the project's source code":  GetRSMData.find_keywords_in_files(
           owner, repo, ["robots.txt", "sitemap.xml", ".github/settings.yml"],
            ["index", "search", "metadata"]
        ),

        "Garner industrial partner adoption":  GetRSMData.find_keywords_in_files(
           owner, repo, ["README.md", "docs/", "docs/CASE_STUDIES.md", "docs/partners.md"],
            ["used by", "partner", "collaboration with", "industry", "adopted by", "commercial users", "enterprise adoption"]
        )
    }
       
  @staticmethod
  def detect_ethics_and_energy_practices(owner, repo):
    
    return {
        "Analyze privacy usage impact": GetRSMData.find_keywords_in_files(
           owner, repo, 
            ["privacy.md", "README.md", "docs/privacy.md"],
            [
             "privacy", "privacy policy", "data protection", "gdpr", "ccpa",
 "personal data", "user data", "sensitive data", "pii", "spi",
 "data collection", "data usage", "data processing", "data retention",
 "data sharing", "data storage", "data security",
 "consent", "user consent", "opt-in", "opt-out",
 "anonymization", "pseudonymization", "de-identification",
 "tracking", "user tracking", "cookies", "cookie policy",
 "telemetry", "analytics", "logging user data",
 "third-party data", "data transfer", "cross-border data",
 "compliance", "regulation", "legal compliance",
 "privacy notice", "confidentiality"]
        ),

        "Analyze ethical consequences of project use": GetRSMData.find_keywords_in_files(
           owner, repo, 
            ["README.md", "docs/ethics.md", "CODE_OF_CONDUCT.md"],
            
            ["ethics", "ethical", "ethical considerations", "ethical implications",
 "responsible use", "responsible ai", "ai ethics",
 "bias", "fairness", "unfairness", "discrimination",
 "harm", "potential harm", "risk", "risks", "misuse",
 "abuse", "dual use", "unintended use", "malicious use",
 "accountability", "transparency", "explainability",
 "trustworthy ai", "human-centered", "human oversight",
 "social impact", "societal impact",
 "safety", "security risks", "model safety",
 "limitations", "known limitations",
 "guidelines", "usage guidelines", "code of conduct",
 "responsibility", "ethical guidelines"]
        ),

        "Document the cost of running the application": GetRSMData.find_keywords_in_files(
           owner, repo, 
            ["README.md", "docs/deployment.md", "cost.md"],
         ["cost", "costs", "running cost", "operational cost",
 "cloud cost", "infrastructure cost", "deployment cost",
 "pricing", "pricing model", "subscription", "license fee",
 "billing", "usage cost", "pay as you go",
 "resource usage", "compute cost", "storage cost",
 "cpu usage", "gpu usage", "memory usage",
 "bandwidth cost", "network cost",
 "aws cost", "gcp cost", "azure cost",
 "estimate cost", "cost estimation", "budget",
 "free tier", "quota", "limits",
 "scaling cost", "performance cost",
 "optimization cost", "cost efficiency"]
        ),

        "Consider total energy consumption": GetRSMData.find_keywords_in_files(
           owner, repo, 
            ["README.md", "sustainability.md", "docs/environment.md"],
            
            ["energy", "energy consumption", "power consumption",
 "carbon", "carbon footprint", "co2", "co2 emissions",
 "emissions", "greenhouse gas",
 "sustainability", "sustainable computing", "green computing",
 "energy efficiency", "efficiency", "power efficiency",
 "environmental impact", "environmental cost",
 "climate impact", "climate change",
 "energy usage", "electricity usage",
 "low power", "energy optimization",
 "carbon awareness", "carbon tracking",
 "hardware efficiency", "compute efficiency",
 "gpu efficiency", "cpu efficiency"]
        )
    }

  