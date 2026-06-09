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
class GetRSPMDataLLM:

    token = os.getenv('GITHUB_TOKEN')

    headers = {
        "Accept": "application/vnd.github.v3+json",
        "Authorization": f"Bearer {token}" if token else ""
    }

    BASE = "https://api.github.com"



    

# =========================================================
# PROMPT 
# =========================================================
def evaluate_rspm(readme, evaluator):

    prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit evidence in the release data.
- Do NOT assume or infer.
- If unclear or missing → FALSE.

========================
Practices:

audience_defined:
TRUE if target users are clearly specified (e.g., researchers, developers, clinicians).

infrequent_impact_measurement:
TRUE if occasional impact evidence is mentioned (e.g., reports, case studies).

evaluates_audience_goals:
TRUE if the project evaluates or gathers feedback to check whether user or audience needs/goals are met (e.g., surveys, feedback forms, user studies).

continuous_impact_measurement:
TRUE if ongoing tracking is mentioned (e.g., analytics, dashboards).

explores_new_audiences:
TRUE if the project mentions outreach activities aimed at attracting new users or communities (e.g., workshops, collaborations, dissemination).

------------------------

acquire_temporary_funding:
TRUE if short-term funding (e.g., grants) is mentioned.

write_software_management_plan:
TRUE if a project or software management plan is described.

obtain_support_from_national_center:
TRUE if supported by recognized institutions or national centers.

acquire_viable_sustainability_pathways:
TRUE if long-term sustainability strategy is described.

secure_continuous_funding:
TRUE if ongoing funding sources are mentioned.

define_end_of_life_policy:
TRUE if deprecation or end-of-life is described.

------------------------

make_code_citable:
TRUE if the project provides citation information (e.g., CITATION.cff, DOI, or instructions on how to cite the software).


enable_indexing_of_project_metadata:
TRUE if metadata is structured for discovery (e.g., DOI, registries).

promote_project_continuously:
TRUE if ongoing outreach is mentioned (blogs, talks, social media).

publish_in_research_software_directory:
TRUE if listed in research software directories.

acquire_research_software_center_acknowledgement:
TRUE if recognized by research software organizations.

enable_indexing_of_source_code:
TRUE if code is made discoverable (e.g., GitHub, package registry).

garner_industrial_partner_adoption:
TRUE if industry usage or partnerships are mentioned.

------------------------


privacy_usage_impact_analyzed:
TRUE if privacy implications are discussed.

ethical_consequences_analyzed:
TRUE if ethical considerations are mentioned.

cost_of_running_documented:
TRUE if operational or infrastructure cost is described.

energy_consumption_considered:
TRUE if energy or environmental impact is discussed.

========================

README:
{GetSPMDataLLM.clean_text(readme)}

========================

Return only the output in this exact format (no explanation, no extra text).
Each field must be either true or false.
Output format:
{{
"audience_defined": boolean,
  "infrequent_impact_measurement": boolean,
    "evaluates_audience_goals": boolean,
  "continuous_impact_measurement": boolean,
    "explores_new_audiences": boolean,
  "acquire_temporary_funding": boolean,
  "write_software_management_plan": boolean,
  "obtain_support_from_national_center": boolean,
  "acquire_viable_sustainability_pathways": boolean,
  "secure_continuous_funding": boolean,
  "define_end_of_life_policy": boolean,
    "make_code_citable": boolean,
  "enable_indexing_of_project_metadata": boolean,
  "promote_project_continuously": boolean,
  "publish_in_research_software_directory": boolean,
  "acquire_research_software_center_acknowledgement": boolean,
  "enable_indexing_of_source_code": boolean,
  "garner_industrial_partner_adoption": boolean,
  "privacy_usage_impact_analyzed": boolean,
  "ethical_consequences_analyzed": boolean,
  "cost_of_running_documented": boolean,
  "energy_consumption_considered": boolean}}
"""
  
    return json.loads(evaluator.run_prompt(prompt))


# =========================================================
# FINAL FUNCTION
# =========================================================
def get_rspm_llm_practices(owner, repo):


    readme = GetSPMDataLLM.get_readme(owner, repo)
    

    

    evaluator = MultiLLMEvaluator()
    results = evaluate_rspm(readme, evaluator)
    print(results)
    return {
 
    "Research Software Management": {

        "Impact Measurement": {
         "Define a clear audience for the project": GetSPMDataLLM.get_val(results, "audience_defined"),
            
          
            "Perform infrequent impact measurement": GetSPMDataLLM.get_val(results, "infrequent_impact_measurement"), 
            
            "Evaluate whether the audience's goals are met":GetSPMDataLLM.get_val(results, "evaluates_audience_goals"), 
            
              "Perform continuous impact measurement": GetSPMDataLLM.get_val(results, "continuous_impact_measurement"), 
            
             "Explore new audiences regularly": GetSPMDataLLM.get_val(results, "explores_new_audiences"), 
            
                },

        "Sustainability": {
            "Acquire temporary funding": GetSPMDataLLM.get_val(results,"acquire_temporary_funding"),
            "Write software management plan": GetSPMDataLLM.get_val(results, "write_software_management_plan"),
            "Obtain support from a national research software center": GetSPMDataLLM.get_val(results, "obtain_support_from_national_center"),
            "Acquire viable pathways for project sustainability": GetSPMDataLLM.get_val(results, "acquire_viable_sustainability_pathways"),
            "Secure continuous funding": GetSPMDataLLM.get_val(results, "secure_continuous_funding"),
            "Define end-of-life policy": GetSPMDataLLM.get_val(results, "define_end_of_life_policy"),
        },

        "Visibility": {
            "Make code citable":  GetSPMDataLLM.get_val(results,"make_code_citable"),
            "Enable indexing of project meta-data": GetSPMDataLLM.get_val(results, "enable_indexing_of_project_metadata"),
            "Promote the project continuously": GetSPMDataLLM.get_val(results, "promote_project_continuously"),
            "Publish in a research software directory": GetSPMDataLLM.get_val(results, "publish_in_research_software_directory"),
            "Acquire research software center acknowledgement": GetSPMDataLLM.get_val(results, "acquire_research_software_center_acknowledgement"),
            "Enable indexing of the project's source code": GetSPMDataLLM.get_val(results, "enable_indexing_of_source_code"),
            "Garner industrial partner adoption":  GetSPMDataLLM.get_val(results,"garner_industrial_partner_adoption"),
        },

        "Usage costs & Ethics": {
            "Analyze privacy usage impact": GetSPMDataLLM.get_val(results, "privacy_usage_impact_analyzed"),
            "Analyze ethical consequences of project use": GetSPMDataLLM.get_val(results, "ethical_consequences_analyzed"),
            "Document the cost of running the application": GetSPMDataLLM.get_val(results, "cost_of_running_documented"),
            "Consider total energy consumption": GetSPMDataLLM.get_val(results, "energy_consumption_considered"),
        }
    }
}
      