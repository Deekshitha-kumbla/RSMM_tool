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




def evaluate_adoptability(readme, evaluator):

   prompt = f"""
You are a strict research software auditor.

Evaluation rules:
- Return TRUE only if there is explicit and strong evidence.
- Do NOT assume or infer.
- If unclear or missing → FALSE.


========================
Practices:

statement_of_purpose_provided:
TRUE if the README clearly explains the purpose or goal of the project.

simple_how_to_use_provided:
TRUE if basic usage instructions are provided (e.g., quick start, basic commands).

online_tutorials_provided:
TRUE if external tutorials (videos, blogs, courses) are linked.

readme_with_explanation:
TRUE if the README provides a clear explanation of the project (not just code or minimal text).

how_to_guide_provided:
TRUE if step-by-step guides or detailed usage instructions are provided.

common_example_usage_provided:
TRUE if example commands, scripts, or use cases are shown.

documentation_as_repo_provided:
TRUE if the project provides documentation within the repository (e.g., docs/ folder, README sections, or wiki links).

api_documentation_provided:
TRUE if API documentation is available (e.g., endpoints, usage examples, or links to API docs like Swagger, Sphinx, or similar tools).

------------------------

uses_common_technology:
TRUE if widely used technologies/frameworks are mentioned (e.g., Python, Docker).

facilitates_integration_into_scientific_workflow:
TRUE if integration into research workflows or pipelines is described.

evaluates_technology_relevance:
TRUE if justification or reasoning for chosen technologies is discussed.

instructions_for_research_workflow:
TRUE if instructions describe how the tool fits into a research workflow.

instructions_for_replication_package:
TRUE if instructions for reproducing results are provided.

part_of_standardized_workflows:
TRUE if integration with known workflows/pipelines is mentioned.

part_of_replication_package:
TRUE if explicitly stated as part of a replication/reproducibility package.

------------------------

generic_educational_materials:
TRUE if general learning resources (docs, tutorials, guides) are provided.

organizes_training_events:
TRUE if workshops, training sessions, or tutorials are mentioned.

part_of_educational_program:
TRUE if used in courses, curricula, or academic programs.

------------------------

provides_standard_deployment_tools:
TRUE if standard deployment methods are provided (e.g., Docker, pip, conda).

enables_wide_range_deployment:
TRUE if multiple deployment environments are supported (e.g., cloud, local).

coordinates_workflow_distribution:
TRUE if workflows or pipelines are distributed/shared with users.

generates_sbom:
TRUE if the project generates or provides a Software Bill of Materials (SBOM) (e.g., SBOM files, dependency reports, or tools like CycloneDX, SPDX).

========================

README:
{GetSPMDataLLM.clean_text(readme)}

========================

Return only the output in this exact format (no explanation, no extra text).
Each field must be either true or false.
Output format:
{{
  "statement_of_purpose_provided": boolean,
  "simple_how_to_use_provided": boolean,
  "online_tutorials_provided": boolean,
  "readme_with_explanation": boolean,
  "how_to_guide_provided": boolean,
  "common_example_usage_provided": boolean,
    "documentation_as_repo_provided": boolean,
    "api_documentation_provided": boolean,
  "uses_common_technology": boolean,
  "facilitates_integration_into_scientific_workflow": boolean,
  "evaluates_technology_relevance": boolean,
  "instructions_for_research_workflow": boolean,
  "instructions_for_replication_package": boolean,
  "part_of_standardized_workflows": boolean,
  "part_of_replication_package": boolean,
  "generic_educational_materials": boolean,
  "organizes_training_events": boolean,
  "part_of_educational_program": boolean,
  "provides_standard_deployment_tools": boolean,
  "enables_wide_range_deployment": boolean,
  "coordinates_workflow_distribution": boolean,
    "generates_sbom": boolean
}}
"""
   return json.loads(evaluator.run_prompt(prompt))


# =========================================================
# MAIN FUNCTION
# =========================================================
def get_adoptability_llm_practices(owner, repo):

    #meta = GetSPMDataLLM.get_repo_metadata(owner, repo)
    #issues = GetSPMDataLLM.get_issues(owner, repo)
    readme = GetSPMDataLLM.get_readme(owner, repo)
    #has_docs = GetSPMDataLLM.has_docs(owner, repo)

    evaluator = MultiLLMEvaluator()

    
    adopt_res = evaluate_adoptability(readme, evaluator)

    results = {**adopt_res}

    return {
        "llm_data": {
            
            "Software Adoptability": {
                "Ease of use": {
                    "Provide a statement of purpose": GetSPMDataLLM.get_val(results,"statement_of_purpose_provided"),
                    "Provide a simple how to use": GetSPMDataLLM.get_val(results,"simple_how_to_use_provided"),
                    "Provide online tutorials": GetSPMDataLLM.get_val(results,"online_tutorials_provided")
                },
                "Documentation": {
                    "Provide a read me file with project explanation": GetSPMDataLLM.get_val(results,"readme_with_explanation"),
                    "Provide a how-to guide": GetSPMDataLLM.get_val(results,"how_to_guide_provided"),
                    "Provide a common example usage": GetSPMDataLLM.get_val(results,"common_example_usage_provided"),
                    "Provide a documentation as repository/ documentation wiki": GetSPMDataLLM.get_val(results,"documentation_as_repo_provided"),
                    "Provide API documentation": GetSPMDataLLM.get_val(results,"api_documentation_provided")
                },
                "Technology": {
                    "Use common non-exotic or established technology": GetSPMDataLLM.get_val(results,"uses_common_technology"),
                    "Facilitate integration into scientific workflow": GetSPMDataLLM.get_val(results,"facilitates_integration_into_scientific_workflow"),
                    "Evaluate technology relevance regularly": GetSPMDataLLM.get_val(results,"evaluates_technology_relevance")
                },
                "Reproducibility": {
                    "Provide instructions on how to put into research workflow": GetSPMDataLLM.get_val(results,"instructions_for_research_workflow"),
                    "Provide instructions on how to make part of a replication package": GetSPMDataLLM.get_val(results,"instructions_for_replication_package"),
                    "Make part of standardized workflows": GetSPMDataLLM.get_val(results,"part_of_standardized_workflows"),
                    "Make part of a replication package": GetSPMDataLLM.get_val(results,"part_of_replication_package")
                },
                "Education": {
                    "Develop generic educational materials": GetSPMDataLLM.get_val(results,"generic_educational_materials"),
                    "Organize training events in person": GetSPMDataLLM.get_val(results,"organizes_training_events"),
                    "Make project part of an educational program": GetSPMDataLLM.get_val(results,"part_of_educational_program")
                },
                "Deployment": {
                    "Provide with standard deployment tools": GetSPMDataLLM.get_val(results,"provides_standard_deployment_tools"),
                    "Enable deployment on a wide range of technology": GetSPMDataLLM.get_val(results,"enables_wide_range_deployment"),
                    "Provide coordination mechanisms for  workflow distribution over different machines": GetSPMDataLLM.get_val(results,"coordinates_workflow_distribution"),
                    "Generate SBOM": GetSPMDataLLM.get_val(results,"generates_sbom")
                }
            }
        }
    }