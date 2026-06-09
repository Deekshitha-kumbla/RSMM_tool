
import os
from dotenv import load_dotenv
from .get_softwarepmdata import GetSPMData
from .get_communitydata import GetCommunityData
import requests
from datetime import datetime, timedelta

spmdata = GetSPMData()
communitydata=GetCommunityData()


load_dotenv()
class GetAdoptabilityData:
    
  
    SCI_WORKFLOW_TOOLS = ["jupyter", "notebook", "snakemake", "nextflow", "scipy", "numpy", "matplotlib", "pandas"]
    RELEVANCE_KEYWORDS = ["technology review", "evaluate tools", "periodic review", "tool relevance"]
    REPLICATION_KEYWORDS = [
        "replication package", "reproduce results", "reproducible research",
        "reproduce the study", "replicate the experiment"
    ]
    WORKFLOW_KEYWORDS = [
        "research workflow", "integration", "pipeline", "automated analysis",
        "how to use in research"
    ]
    STANDARDIZED_WORKFLOW_TOOLS = [
        "snakemake", "nextflow", "cwl", "galaxy", "airflow", "nf-core"
    ]
    EDUCATION_KEYWORDS = [
        "tutorial", "training", "education", "teaching", "learn", "examples"
    ]
    IN_PERSON_KEYWORDS = [
        "workshop", "bootcamp", "training event", "in-person", "seminar"
    ]
    CURRICULUM_KEYWORDS = [
        "university", "course", "class", "syllabus", "curriculum", "MOOC"
    ]
    DEPLOYMENT_FILES = [
    "Dockerfile", "docker-compose.yml", "Makefile",
    ".github/workflows/deploy.yml", "heroku.yml",
    "k8s/", "helm/", "terraform/", "ansible/"
]

    DISTRIBUTED_KEYWORDS = [
    "mpi", "ray", "dask", "airflow", "slurm", "cluster", "distributed", "nodes", "parallel workflow"
]

    SBOM_FILES = [
    "sbom.json", "cyclonedx.json", "spdx.json"
]

    SBOM_KEYWORDS = [
    "sbom", "cyclonedx", "spdx", "syft", "bom"
]
    @staticmethod
    def get_repo_file_paths(owner, repo):
      """
    Fetch all file paths in a GitHub repository using the tree API.
    Returns a list of file paths.
    """
      try:
        # Step 1: Get repo metadata (to know default branch)
        repo_url = f"https://api.github.com/repos/{owner}/{repo}"
        repo_resp = requests.get(repo_url, headers=GetSPMData.headers)

        if not repo_resp.ok:
            return []

        repo_data = repo_resp.json()
        default_branch = repo_data.get("default_branch", "main")

        # Step 2: Get full repo tree (recursive)
        tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{default_branch}?recursive=1"
        tree_resp = requests.get(tree_url, headers=GetSPMData.headers)

        if not tree_resp.ok:
            return []

        tree_data = tree_resp.json()

        # Step 3: Extract only file paths (ignore directories)
        file_paths = [
            item["path"]
            for item in tree_data.get("tree", [])
            if item.get("type") == "blob"
        ]

        return file_paths

      except Exception as e:
      
        # print(f"Error fetching file paths: {e}")
        return []
    
    @staticmethod
    def detect_easeofuse_practices(owner, repo):
      readme = communitydata.get_file_content_lower(owner, repo, "README.md")
      docs_index = communitydata.get_file_content_lower(owner, repo, "docs/index.md")

      combined_text = (readme or "") + (docs_index or "")

   
      file_paths = GetAdoptabilityData.get_repo_file_paths(owner, repo)

      return {
        "Provide a statement of purpose": any(keyword in combined_text for keyword in [
            "project purpose", "purpose of this project", "goal of this project",
            "objective", "objectives", "mission", "aim", "what this project does",
            "why this project exists", "overview", "summary", "about this project",
            "project description", "introduction"
        ]),

        "Provide a simple how to use": any(keyword in combined_text for keyword in [
            "how to use", "how do i use", "getting started", "quickstart",
            "usage", "basic usage", "example usage", "run this", "run the project",
            "installation", "install", "setup", "setup guide", "configure",
            "step by step", "how to run"
        ]),

        
        "Provide online tutorials": (
            # 1. keyword detection 
            any(keyword in combined_text for keyword in [
                "tutorial", "video tutorial", "walkthrough", "guide", "user guide",
                "documentation", "docs", "read the docs", "learn more",
                "example notebook", "jupyter notebook", "demo", "training material",
                "course", "youtube", "video guide", "getting started guide"
            ])

            # 2. folder detection
            or any(any(folder in path for folder in [
                "tutorial", "tutorials",
                "example", "examples",
                "demo", "demos",
                "notebook", "notebooks",
                "walkthrough",
                "getting-started",
                "docs"
            ]) for path in file_paths)

            # 3. file detection
            or any(
                path.endswith((".ipynb", ".md"))
                and any(k in path for k in ["tutorial", "example", "demo", "guide"])
                for path in file_paths
            )
        )
    }
    @staticmethod
    def has_documentation(owner, repo):
     # Check for main documentation files
     doc_exists = (
        communitydata.file_exists(owner, repo, "docs/index.md") or
        communitydata.file_exists(owner, repo, "mkdocs.yml")
     )
    
     # Check if the repository has a GitHub wiki enabled
     wiki_exists = False
     url = f"https://api.github.com/repos/{owner}/{repo}"
     response = requests.get(url, headers=GetSPMData.headers)
     if response.ok:
        repo_data = response.json()
        wiki_exists = repo_data.get("has_wiki", False)
    
     # Return True if either exists
     return doc_exists or wiki_exists

    @staticmethod
    def detect_documentation_practices(owner, repo):
      readme = communitydata.get_file_content_lower(owner, repo, "README.md")
      contributing = communitydata.get_file_content_lower(owner, repo, "CONTRIBUTING.md")
      docs_index = communitydata.get_file_content_lower(owner, repo, "docs/index.md")

      
      file_paths = GetAdoptabilityData.get_repo_file_paths(owner, repo)

      api_files = [
        "docs/api.md", "api.md", "openapi.yaml", "swagger.yaml",
        "docs/api-reference.md", "API_REFERENCE.md"
    ]

      return {
        "Provide a read me file with project explanation": any(keyword in readme for keyword in [
            "overview", "description", "about", "introduction",
            "goal", "purpose", "aim", "objective",
            "what this does", "what it does",
            "this repository", "we present", "we provide",
            "summary", "background"
        ]),

        "Provide a how-to guide": any(keyword in (readme + contributing + docs_index) for keyword in [
            "how to use", "how to run", "how to install", "getting started",
            "quickstart", "quick start", "installation", "install",
            "setup", "setup guide", "usage guide", "user guide",
            "run instructions", "step by step", "tutorial",
            "configuration", "configure"
        ]),

       
        "Provide a common example usage": (
            # 1. existing keyword logic
            any(keyword in readme for keyword in [
                "example usage", "usage example", "usage examples",
                "example", "examples", "sample usage",
                "demo", "demonstration",
                "run example", "command example",
                "cli example", "code example"
            ])

            # 2. NEW: folder detection
            or any(any(folder in path for folder in [
                "example", "examples",
                "demo", "demos",
                "sample", "samples"
            ]) for path in file_paths)

            # 3. NEW: file detection
            or any(
                path.endswith((".ipynb", ".md", ".py"))
                and any(k in path for k in ["example", "demo", "sample"])
                for path in file_paths
            )
        ),

        "Provide a documentation as repository/ documentation wiki": GetAdoptabilityData.has_documentation(owner, repo),

        "Provide API documentation": any(
            communitydata.file_exists(owner, repo, fname) for fname in api_files
        )
    }
    @staticmethod
    def uses_established_tech(owner, repo, main_language=None):
     """
     Detect if a repository uses common, non-exotic, established libraries/frameworks
    based on its main language and dependency files.
    Returns True if at least one common library/framework is found.
    """
     # Common libraries/frameworks per language
     common_libs = {
        "Python": ["numpy", "pandas", "requests", "flask", "django", "matplotlib", "scipy"],
        "JavaScript": ["react", "vue", "angular", "express", "lodash", "jquery"],
        "Java": ["spring", "hibernate", "guava", "log4j", "jackson"],
        "C#": ["dotnet", "entity framework", "nunit", "xunit", "asp.net"],
        "R": ["ggplot2", "dplyr", "tidyverse", "shiny"],
        "Go": ["gin", "gorilla/mux", "cobra"],
    }

     # Guess main language if not provided
     if not main_language:
        repo_data = GetSPMData.get_repo_metadata(owner, repo)
        main_language = repo_data.get("language", "Python")

     libs_to_check = common_libs.get(main_language, [])

     # Dependency files per language
     dep_files = {
        "Python": ["requirements.txt", "pyproject.toml", "Pipfile"],
        "JavaScript": ["package.json", "yarn.lock"],
        "Java": ["pom.xml", "build.gradle"],
        "C#": ["*.csproj", "packages.config"],
        "R": ["DESCRIPTION"],
        "Go": ["go.mod", "Gopkg.lock"],
    }

     files = dep_files.get(main_language, [])

     # Check each file for presence of common libraries
     for f in files:
       content = communitydata.get_file_content_lower(owner, repo, f)
       
       if not content:
        continue

       
       for lib in libs_to_check:
                if lib.lower() in content:
                    return True

     return False
   

    @staticmethod
    def facilitates_scientific_workflow(owner, repo):
     """
    Check if a project provides mechanisms for integration into scientific workflows:
    - Python: console_scripts entry points
    - R: Rscript-executable scripts or functions
    - Java: executable JARs or documented classes
    - Workflow-friendly: Docker/Singularity, CWL, Nextflow, Snakemake, Airflow, REST APIs
    """
     # Check for Python console scripts in setup.py or pyproject.toml
     python_files = ["setup.py", "pyproject.toml"]
     for f in python_files:
        content = communitydata.get_file_content_lower(owner, repo, f)
        if "console_scripts" in content:
            return True

     # Check for R scripts or Rpackage structure
     r_files = ["DESCRIPTION", "R/"]
     for f in r_files:
        exists, _ = GetSPMData.get_file_exists(owner, repo, f)
        if exists:
            return True

     # Check for Java executables
     java_files = ["pom.xml", "build.gradle", "target/"]
     for f in java_files:
        exists, _ = GetSPMData.get_file_exists(owner, repo, f)
        if exists:
            return True

     # Check for workflow-friendly files or containers
     workflow_files = [
        "Dockerfile", "Singularity", "CWL", "Snakefile", "nextflow.config",
        "airflow.cfg", "README.md"
    ]
     for f in workflow_files:
        content = communitydata.get_file_content_lower(owner, repo, f) or ""
        if any(keyword in content for keyword in ["docker", "singularity", "cwl", "snakemake", "nextflow", "airflow", "endpoint", "api"]):
            return True

     return False

    @staticmethod
    def evaluates_tech_relevance(owner, repo, months=12):
     """
     Return True if the project shows evidence of evaluating technology relevance
    in the last `months`. Considers dependency files, workflows/CI, and automated updates.
    """
     dep_files = ["requirements.txt", "pyproject.toml", "package.json", "Gemfile"]
     workflow_dirs = [".github/workflows", "Dockerfile"]
     time_limit = datetime.utcnow() - timedelta(days=months * 30)

    # Fetch repo creation date to handle young repos
     repo_url = f"{GetSPMData.GITHUB_API_BASE}/repos/{owner}/{repo}"
     repo_resp = requests.get(repo_url, headers=GetSPMData.headers)
     if repo_resp.ok:
        repo_data = repo_resp.json()
        created_at = datetime.strptime(repo_data["created_at"], "%Y-%m-%dT%H:%M:%SZ")
        if created_at > time_limit:
            # Repository is newer than the time window, so consider all commits
            time_limit = created_at

    # 1. Check dependency file updates
     for f in dep_files:
        exists, _ = GetSPMData.get_file_exists(owner, repo, f)
        if exists:
            commits_url = f"{GetSPMData.GITHUB_API_BASE}/repos/{owner}/{repo}/commits?path={f}&per_page=1"
            resp = requests.get(commits_url, headers=GetSPMData.headers)
            if resp.ok and len(resp.json()) > 0:
                commit_date = resp.json()[0]["commit"]["committer"]["date"]
                commit_dt = datetime.strptime(commit_date, "%Y-%m-%dT%H:%M:%SZ")
                if commit_dt > time_limit:
                    return True

    # 2. Check workflow/CI file updates
     for wf in workflow_dirs:
        exists, files = GetSPMData.get_file_exists(owner, repo, wf)
        if exists and isinstance(files, list):
            for file in files:
                commits_url = f"{GetSPMData.GITHUB_API_BASE}/repos/{owner}/{repo}/commits?path={file['path']}&per_page=1"
                resp = requests.get(commits_url, headers=GetSPMData.headers)
                if resp.ok and len(resp.json()) > 0:
                    commit_date = resp.json()[0]["commit"]["committer"]["date"]
                    commit_dt = datetime.strptime(commit_date, "%Y-%m-%dT%H:%M:%SZ")
                    if commit_dt > time_limit:
                        return True

    # 3. Check for automated dependency updates (Dependabot)
     dependabot_url = f"{GetSPMData.GITHUB_API_BASE}/repos/{owner}/{repo}/pulls?state=closed&per_page=5"
     resp = requests.get(dependabot_url, headers=GetSPMData.headers)
     if resp.ok:
        for pr in resp.json():
            if pr.get("user", {}).get("login") == "dependabot[bot]":
                merged_at = pr.get("merged_at")
                if merged_at:
                    merged_dt = datetime.strptime(merged_at, "%Y-%m-%dT%H:%M:%SZ")
                    if merged_dt > time_limit:
                        return True

     return False
    @staticmethod
    def detect_developer_practices(owner, repo, repo_data):
     
      
            

        
        return {
            "Use common non-exotic or established technology": GetAdoptabilityData.uses_established_tech(owner, repo),
            "Facilitate integration into scientific workflow": GetAdoptabilityData.facilitates_scientific_workflow(owner, repo),
            "Evaluate technology relevance regularly":GetAdoptabilityData.evaluates_tech_relevance(owner, repo),
        } 
        
        
    @staticmethod
    def detect_reproducibility_practices(owner, repo):
        combined_text = ""
        for file in ["README.md", "docs/README.md", "docs/index.md"]:
            combined_text += communitydata.get_file_content_lower(owner, repo, file)

        return {
            "Provide instructions on how to put into research workflow": any(k in combined_text for k in GetAdoptabilityData.WORKFLOW_KEYWORDS),
            "Provide instructions on how to make part of a replication package": any(k in combined_text for k in GetAdoptabilityData.REPLICATION_KEYWORDS),
            "Make part of standardized workflows": any(tool in combined_text for tool in GetAdoptabilityData.STANDARDIZED_WORKFLOW_TOOLS),
            "Make part of a replication package": any(fname in combined_text for fname in ["replication", "reproducibility", "replicate"])
        }
    @staticmethod
    def detect_educational_practices(owner, repo):
        files_to_check = [
            "README.md",
            "docs/README.md",
            "docs/tutorial.md",
            "docs/training.md",
            "education.md",
            "training.md"
        ]
        combined_text = ""
        for file in files_to_check:
            combined_text += communitydata.get_file_content_lower(owner, repo, file)

        return {
            "Develop generic educational materials": any(k in combined_text for k in GetAdoptabilityData.EDUCATION_KEYWORDS),
            "Organize training events in person": any(k in combined_text for k in GetAdoptabilityData.IN_PERSON_KEYWORDS),
            "Make project part of an educational program": any(k in combined_text for k in GetAdoptabilityData.CURRICULUM_KEYWORDS)
        }
    @staticmethod
    def detect_deployment_practices(owner, repo):
        # Check for deployment tool files
        deployment_tools = any(
            communitydata.file_exists(owner, repo, path)
            for path in [
                "Dockerfile", "docker-compose.yml", "Makefile",
                ".github/workflows/deploy.yml", "heroku.yml"
            ]
        )

        # Check for coordination/distributed workflow keywords
        content = ""
        for fname in ["README.md", "docs/deployment.md", "deployment.md"]:
            content += communitydata.get_file_content_lower(owner, repo, fname)

        coordination_mechanisms = any(word in content for word in [
            "mpi", "ray", "dask", "airflow", "slurm", "cluster", "distributed", "nodes"
        ])

        # SBOM file or mentions
        sbom_detected = any(
            communitydata.file_exists(owner, repo, sbom_file)
            for sbom_file in ["sbom.json", "cyclonedx.json", "spdx.json"]
        ) or any(word in content for word in ["sbom", "cyclonedx", "spdx", "syft", "software bill of materials"])

        # Multiple deployment configs 
        multiple_configs = sum([
            communitydata.file_exists(owner, repo, fname)
            for fname in ["Dockerfile", "heroku.yml", "k8s/deployment.yaml", "helm/values.yaml"]
        ]) >= 2

        return {
            "Provide with standard deployment tools": deployment_tools,
            "Enable deployment on a wide range of technology": multiple_configs,
            "Provide coordination mechanisms for  workflow distribution over different machines": coordination_mechanisms,
            "Generate SBOM": sbom_detected
        }