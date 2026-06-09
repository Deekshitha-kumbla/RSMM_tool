import requests
from urllib.parse import urlparse
import os
import aiohttp
from dotenv import load_dotenv
from .gpt_adoptability import get_adoptability_llm_practices
from .gemini_softwarepm import GetSPMDataLLM
from  .gpt_spm import get_spm_llm_practices


from .gpt_rspm import get_rspm_llm_practices

from .gpt_community import get_community_llm_practices
from .get_resoftmdata import GetRSMData
from .get_readme import GetReadme
from  .get_softwarepmdata import GetSPMData
from .get_communitydata import GetCommunityData
from .get_adoptabilitydata import GetAdoptabilityData
import json 

GITHUB_API = "https://api.github.com"
load_dotenv()
readme=GetReadme()
spmdata=GetSPMData()
rsmdata=GetRSMData()
communitydata=GetCommunityData()
adoptabilitydata=GetAdoptabilityData()

class Github_Fetcher:
    
    def __init__(self):
        self.data=None
        
    @staticmethod
    def extract_repo_details(repo_url):
     parts = urlparse(repo_url).path.strip("/").split("/")
     if len(parts) >= 2:
        return parts[0], parts[1]
     raise ValueError("Invalid GitHub URL format.")
 
    @staticmethod
    def analyze_repo(repo_url):
      owner, repo = Github_Fetcher.extract_repo_details(repo_url)
    
      token = os.getenv('GITHUB_TOKEN')
      headers = {
    "Accept": "application/vnd.github.v3+json", 
    "Authorization": f"Bearer {token}"           
}

      repo_data = requests.get(f"{GITHUB_API}/repos/{owner}/{repo}", headers=headers).json()
      #print(repo_data, owner)
      #commits = requests.get(f"{GITHUB_API}/repos/{owner}/{repo}/commits", headers=headers).json()
      #contributors = requests.get(f"{GITHUB_API}/repos/{owner}/{repo}/contributors", headers=headers).json()
      #print(requirementsCapability(repo_data, owner, repo))
      
      
      #print(rsmdata.detect_audience_and_impact_practices(owner, repo))
      #print(rsmdata.detect_sustainability_practices(owner, repo))
    
      #print(rsmdata.detect_ethics_and_energy_practices(owner, repo))
   
      
      
      breakdown = {
        #"README Present":  True if readme.get_readmefile(owner, repo, None) else False,
        #"Recent Commits": 10 if isinstance(commits, list) and len(commits) >= 5 else 0,
        #"Contributors": min(len(contributors), 10),
       # "License": 10 if repo_data.get("license") else 0,
       # "Stars": min(repo_data.get("stargazers_count", 0), 10),
        "Software Project Management":{
        "Requirements":spmdata.requirementsCapability(repo_data, owner, repo),
        "Code quality and security":spmdata.get_codeQualitysecuritycapability(owner, repo),
        "Communication and collaboration": spmdata.get_communityCapability(owner, repo)
        },
        "Research Software Management":{
        "Impact measurement":rsmdata.detect_audience_and_impact_practices(owner, repo),
        "Sustainability": rsmdata.detect_sustainability_practices(owner, repo),
        "Visibility": rsmdata.detect_visibility_practices(owner, repo),
        "Ethics and Energy":rsmdata.detect_ethics_and_energy_practices(owner, repo),
        },
        "Community Engagement":{
        "Partnership":communitydata.detect_partnership_practices(owner, repo),
        "Community": communitydata.detect_community_practices(owner, repo),
        "Developers":communitydata.detect_developer_practices(owner, repo),
        "Licensing":communitydata.detect_license_practices(owner, repo),
        },
        "Software Adoptability":{
        "Ease of use":adoptabilitydata.detect_easeofuse_practices(owner, repo),
        "Documentation":adoptabilitydata.detect_documentation_practices(owner, repo),
        "Technology":adoptabilitydata.detect_developer_practices(owner, repo, repo_data),
        "Reproducibility":adoptabilitydata.detect_reproducibility_practices(owner, repo),
        "Education":adoptabilitydata.detect_educational_practices(owner, repo),
        "Deployment":adoptabilitydata.detect_deployment_practices(owner, repo),}
           }
      
      
      return {"breakdown": breakdown}
      #return repo_data
  
    @staticmethod
    def analyze_repo_LLM(repo_url):
      owner, repo = Github_Fetcher.extract_repo_details(repo_url)

      try:
        # 🔹 Call BOTH LLM evaluators
        spm_result = get_spm_llm_practices(owner, repo) #multillm
       
        
        rspm_result = get_rspm_llm_practices(owner, repo)
      
        community_result = get_community_llm_practices(owner, repo)
        adoptability_result = get_adoptability_llm_practices(owner, repo)

        # 🔹 Extract data safely
      
       # rspm_data = rspm_result.get("llm_data", {})
       # community_data = community_result.get("llm_data", {})
        # 🔹 Merge dictionaries (IMPORTANT)
        combined_llm_data = {
            **spm_result,
           **rspm_result,
           **community_result,
           **adoptability_result
        }
        print(repo)
        print("✅ COMBINED LLM DATA:",combined_llm_data)

        return {
            "llm_data": combined_llm_data
        }

      except Exception as e:
        print(" LLM ERROR:", str(e))
        return {
            "llm_data": {}
        }