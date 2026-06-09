import os
import json
import re
import time
import requests
import base64
from dotenv import load_dotenv
from .gpt_spm import MultiLLMEvaluator
from .gpt_spm import GetSPMDataLLM

load_dotenv()

# =========================================================
# DATA FETCHING
# =========================================================
class GetCommunityDataLLM:

    token = os.getenv('GITHUB_TOKEN')

    headers = {
        "Accept": "application/vnd.github.v3+json",
        "Authorization": f"Bearer {token}" if token else ""
    }

    BASE = "https://api.github.com"

    

    

    


    @staticmethod
    def get_code_of_conduct(owner, repo):
     paths = [
        "CODE_OF_CONDUCT.md",
        ".github/CODE_OF_CONDUCT.md"
    ]

     for p in paths:
        r = requests.get(
            f"{GetCommunityDataLLM.BASE}/repos/{owner}/{repo}/contents/{p}",
            headers=GetCommunityDataLLM.headers
        )
        if r.status_code == 200:
            
            content = r.json().get("content", "")
          
            return base64.b64decode(content).decode("utf-8", errors="ignore")

     return ""
    @staticmethod
    def get_contributing(owner, repo):
     paths = [
        "CONTRIBUTING.md",
        "contributing.md",
        ".github/CONTRIBUTING.md",
        "docs/CONTRIBUTING.md"
    ]

     for p in paths:
        r = requests.get(
            f"{GetCommunityDataLLM.BASE}/repos/{owner}/{repo}/contents/{p}",
            headers=GetCommunityDataLLM.headers
        )

        if r.status_code == 200:
            content = r.json().get("content", "")
            try:
                return base64.b64decode(content).decode("utf-8", errors="ignore")
            except Exception:
                return ""

     return ""



# =========================================================
# CACHE
# =========================================================
CACHE = {}


# =========================================================
# SAFE JSON EXTRACTION
# =========================================================



# =========================================================
# PROMPT
# =========================================================
def evaluate_codeof_conduct(coc_text, evaluator):

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit and strong evidence in the README.
- Do NOT assume or infer.
- If unclear or missing → FALSE.


========================
Practices:


impose_community_norms:
TRUE if contribution rules or expected behaviors are defined.
develop_code_of_conduct:
TRUE if a code of conduct is mentioned or linked.

README:
{GetSPMDataLLM.clean_text(coc_text)}
Return only the output in this exact format (no explanation, no extra text).
Each field must be either true or false.
Output format:
{{
  
  "impose_community_norms": boolean,
  
  "develop_code_of_conduct": boolean,}}
  """

    return json.loads(evaluator.run_prompt(prompt))

def evaluate_codeof_conduct(contributing_text, evaluator):

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit and strong evidence in the README.
- Do NOT assume or infer.
- If unclear or missing → FALSE.


========================
Practices:


make_developer_names_public:
TRUE if contributors or developer names are listed and roles mentioned.

document_how_to_join_team:
TRUE if instructions for becoming a contributor/developer are provided.

README:
{GetSPMDataLLM.clean_text(contributing_text)}
Return only the output in this exact format (no explanation, no extra text).
Each field must be either true or false.
Output format:
{{
  
 "make_developer_names_public": boolean,
  "document_how_to_join_team": boolean}}
  """

    return json.loads(evaluator.run_prompt(prompt))

def evaluate_community(readme, evaluator):

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit and strong evidence in the README.
- Do NOT assume or infer.
- If unclear or missing → FALSE.


========================
Practices:


acknowledge_partners_on_website:
TRUE if collaborators, institutions, or partners are explicitly acknowledged.

develop_advanced_partnership_model:
TRUE if structured partnerships are described (e.g., formal collaborations, industry partnerships, consortiums).

------------------------




onboard_researchers_as_community:
TRUE if researchers/users are encouraged to join or contribute to the community.



appoint_support_team:
TRUE if maintainers, support team, or contact roles are clearly defined.

organize_community_events:
TRUE if events such as workshops, meetups, or community calls are mentioned.

provide_front_page_chat_support:
TRUE if real-time communication channels are provided (e.g., Slack, Discord, chat links).

focus_on_diversity_and_inclusion:
TRUE if diversity, inclusion, or welcoming language is explicitly mentioned.

------------------------





set_max_response_time_for_prs:
TRUE if a response time expectation for pull requests is explicitly stated (e.g., "we respond within 48 hours").

provide_developer_training:
TRUE if training materials, tutorials, or onboarding resources for developers are mentioned.

------------------------

select_license:
TRUE if a specific license is clearly stated (e.g., MIT, GPL) or linked.


get_institutional_support_for_license:
TRUE if licensing is backed or endorsed by an institution or organization.
evaluate_license_policy_regularly:
TRUE if there is mention of periodic review or updates to the licensing policy.
========================

README:
{GetSPMDataLLM.clean_text(readme)}

========================

Return only the output in this exact format (no explanation, no extra text).
Each field must be either true or false.
Output format:
{{
  "acknowledge_partners_on_website": boolean,
  "develop_advanced_partnership_model": boolean,
  
  "onboard_researchers_as_community": boolean,
 
  "appoint_support_team": boolean,
  "organize_community_events": boolean,
  "provide_front_page_chat_support": boolean,
  "focus_on_diversity_and_inclusion": boolean,
  
  "set_max_response_time_for_prs": boolean,
  "provide_developer_training": boolean,
  "select_license": boolean,
  "get_institutional_support_for_license": boolean,
  "evaluate_license_policy_regularly": boolean
}}
"""

    return json.loads(evaluator.run_prompt(prompt))


# =========================================================
# FINAL FUNCTION
# =========================================================
def get_community_llm_practices(owner, repo):


    readme = GetSPMDataLLM.get_readme(owner, repo)
    coc_text= GetCommunityDataLLM.get_code_of_conduct(owner, repo)

    contributing_text= GetCommunityDataLLM.get_contributing(owner, repo)
    

    evaluator = MultiLLMEvaluator()
    result = evaluate_community(readme, evaluator)
    coc_result = evaluate_codeof_conduct(coc_text, evaluator)
    contributing_res= evaluate_codeof_conduct(contributing_text, evaluator)
    results = {**result, **coc_result, **contributing_res}
    print(results)

    return {
        "Community Engagement": {

            "Partnership": {
             
                "Acknowledge partners and funding agencies on website": GetSPMDataLLM.get_val(results,"acknowledge_partners_on_website"),
                "Develop advanced partnership model": GetSPMDataLLM.get_val(results,"develop_advanced_partnership_model"),
            },
            "Community": {
                "Impose community norms": GetSPMDataLLM.get_val(results,"impose_community_norms"),
                "Onboard researchers as part of the community": GetSPMDataLLM.get_val(results,"onboard_researchers_as_community"),
                "Develop code of conduct": GetSPMDataLLM.get_val(results,"develop_code_of_conduct"),
                "Appoint support team": GetSPMDataLLM.get_val(results,"appoint_support_team"),
                "Organize community events": GetSPMDataLLM.get_val(results,"organize_community_events"),
                "Provide front page chat support": GetSPMDataLLM.get_val(results,"provide_front_page_chat_support"),
                "Focus on diversity and inclusion": GetSPMDataLLM.get_val(results,"focus_on_diversity_and_inclusion"),
            },

            "Developers": {
                "Make developer names and roles publicly available": GetSPMDataLLM.get_val(results,"make_developer_names_public"),
                "Document how to join the team": GetSPMDataLLM.get_val(results,"document_how_to_join_team"),
                "Set maximum response time for pull requests": GetSPMDataLLM.get_val(results,"set_max_response_time_for_prs"),
                "Provide access to developer training and skill development": GetSPMDataLLM.get_val(results,"provide_developer_training"),
            },

            "Licensing": {
              "Select a license": GetSPMDataLLM.get_val(results,"select_license"),
                "Get institutional support for license choice": GetSPMDataLLM.get_val(results,"get_institutional_support_for_license"),
               "Evaluate license policy regularly": GetSPMDataLLM.get_val(results,"evaluate_license_policy_regularly"),
            }
        }
    }