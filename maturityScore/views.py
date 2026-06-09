from django.shortcuts import render
from .github_fetcher import Github_Fetcher
from django.http import JsonResponse
import pandas as pd
from .score import Score
from .descriptions import descriptions
from django.http import HttpResponse
from django.utils.html import format_html
from django.shortcuts import redirect
import json
from django.contrib import messages
from openpyxl import Workbook
from django.http import JsonResponse
from django.views.decorators.clickjacking import xframe_options_exempt
from collections import defaultdict
from django.utils import timezone
from .models import RepositoryScore
from django.shortcuts import redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.utils.safestring import mark_safe
import time
from django.contrib.auth.decorators import login_required

from datetime import timedelta
import copy
from django.shortcuts import render, redirect
from .models import RepositoryScore

def home(request):
    return render(request, "home.html")
def more_details(request):
    return render(request, "more_details.html")
def search_practices(request):
    search_term = request.POST.get("search_term", "")
    # Filter practices (example using your Score dict)
    filtered_practices = []
    for top_category, subcategories in Score.items():
        for subcategory_name, tasks_dict in subcategories.items():
            for number, description in tasks_dict.items():
                if search_term.lower() in description.lower():
                    filtered_practices.append({
                        "name": description,
                        "description": f"{subcategory_name} ({top_category})",
                        "keyword_method": "Method",
                        "files_searched": ["README.md", "main.py"],
                        "sources": ["1."],
                    })
    return render(request, "more_details.html", {"practices": filtered_practices})

# @login_required
# def submit_feedback(request):
#     if request.method == "POST":
#         user = request.user
#         repo_id = request.POST.get("repo_id")
#         category_name = request.POST.get("category_name")
#         subcategory_name = request.POST.get("subcategory_name")
#         task_name = request.POST.get("task_name")
#         agree = request.POST.get("agree") == "true"

#         repo = get_object_or_404(RepositoryScore, id=repo_id)

#         # Save user feedback
#         feedback, _ = Feedback.objects.update_or_create(
#             user=user,
#             repository=repo,
#             category_name=category_name,
#             subcategory_name=subcategory_name,
#             task_name=task_name,
#             defaults={"agree": agree}
#         )

#         # Update the score based on feedback
#         new_top_categories = repo.top_categories
#         for top_cat in new_top_categories:
#             if top_cat['name'] == category_name:
#                 if subcategory_name in top_cat['subcategories']:
#                     if task_name in top_cat['subcategories'][subcategory_name]:
#                         top_cat['subcategories'][subcategory_name][task_name] = agree
#                 top_cat['completed_count'] = sum(
#                     1 for sub in top_cat['subcategories'].values() for t in sub.values() if t
#                 )

#         # Versioning: within 30 minutes update last version; else create new
#         latest_version = repo.versions.order_by('-created_at').first()
#         now = timezone.now()
#         if latest_version and now - latest_version.created_at < timedelta(minutes=30):
#             latest_version.top_categories = new_top_categories
#             latest_version.score_data = repo.score_data
#             latest_version.save()
#             version_number = latest_version.version
#         else:
#             version_number = (latest_version.version + 0.1) if latest_version else 1.0
#             #RepositoryScoreVersion.objects.create(
#                # repository=repo,
#                 #top_categories=new_top_categories,
#                 #score_data=repo.score_data,
#                 #version=version_number
#             #)

#         # Update main repo score
#         repo.top_categories = new_top_categories
#         repo.last_updated = now
#         repo.save()

#         # Render updated result page
#         versions = repo.versions.order_by('-created_at')
#         return render(request, "result.html", {
#             "score": repo,
#             "repo_name": repo.repo_name,
#             "repo_url": repo.repo_url,
#             "versions": versions,
#             "new_version_created": True if not latest_version or version_number != latest_version.version else False
#         })

#     return redirect("home")

# @csrf_exempt
# def add_feedback(request):
#     if request.method == "POST":
#         category = request.POST.get("category")
#         subcategory = request.POST.get("subcategory")
#         task = request.POST.get("task")
#         response = request.POST.get("response")

#         # Store in session (simplest way for demo)
#         if "feedbacks" not in request.session:
#             request.session["feedbacks"] = {}
#         feedbacks = request.session["feedbacks"]
#         if task not in feedbacks:
#             feedbacks[task] = []
#         feedbacks[task].append(response)
#         request.session["feedbacks"] = feedbacks

#     return redirect(request.META.get('HTTP_REFERER', '/'))

# def download_version(request, repo_id, version):
#     repo = get_object_or_404(RepositoryScore, id=repo_id)
#     #version_obj = get_object_or_404(RepositoryScoreVersion, repository=repo, version=version)
    
#     #response = JsonResponse(version_obj.score_data)
#     #response['Content-Disposition'] = f'attachment; filename="{repo.repo_name}_v{version}.json"'
#     #return response

def practices_details(request):
     practices = []

     for top_category, subcategories in Score.items():
        for subcategory_name, tasks_dict in subcategories.items():
            desc_dict = descriptions.get(subcategory_name, {})
            for number, description in tasks_dict.items():
                practices.append({
                    "name": description,
                    "description": desc_dict.get(number, f"{subcategory_name} ({top_category})"),
                    "keyword_method": "Collected from repo keywords",
                    "files_searched": ["README.md", "main.py"],
                    "top_sources": ["GitHub repo", "Documentation", "CI logs"],
                })

     return render(request, "more_details.html", {"practices": practices})

def upload_excel(request):
    if request.method == "POST":
        file = request.FILES.get("excel_file")

        if not file:
            return redirect("home")

        df = pd.read_excel(file)

        top_categories = {}

        for _, row in df.iterrows():
            category = row["Category"]
            subcategory = row["Subcategory"]
            task = row["Task"]
            status = str(row["Status"]).strip().lower() == "yes"

            top_categories.setdefault(category, {})
            top_categories[category].setdefault(subcategory, {})
            top_categories[category][subcategory][task] = status

        final_data = []

        for cat, subcats in top_categories.items():
            completed = sum(
                1 for tasks in subcats.values()
                for v in tasks.values() if v
            )
            total = sum(len(tasks) for tasks in subcats.values())

            final_data.append({
                "name": cat,
                "completed": completed,
                "total": total,
                "subcategories": subcats
            })

        repo_name = df.get("Repository", ["Uploaded"])[0]
        repo_url = "uploaded_from_excel"

        latest = RepositoryScore.objects.filter(
            repo_url=repo_url
        ).order_by('-version').first()

        new_version = latest.version + 1 if latest else 1

        new_obj = RepositoryScore.objects.create(
            repo_url=repo_url,
            repo_name=repo_name,
            version=new_version,
            version_name=f"v{new_version}",
            score_data={},
            top_categories=final_data
        )
        messages.success(request, "File uploaded and added to new version successfully!")
        # ✅ Redirect to view THIS version
        return redirect("load_version", version_id=new_obj.id)

    return redirect("home")
@login_required
def upload_excel_old(request):
    if request.method == "POST":
        file = request.FILES['file']
        repo_url = request.POST.get("repo_url")

        repo_obj = RepositoryScore.objects.get(
            user=request.user,
            repo_url=repo_url
        )

        df = pd.read_excel(file)

        data = df.to_dict(orient='records')

        # ⚠️ YOU must convert this back to your structure
        #result = convert_to_score_format(data)

        latest = repo_obj.versions.order_by('-version').first()
        new_version = latest.version + 1 if latest else 1

        #RepositoryScoreVersion.objects.create(
          #  repository=repo_obj,
           # version=new_version,
           # score_data=result,
           # top_categories=result.get("top_categories", [])
       # )

        return redirect("check_score")
def download_excel(request, version_id):
    obj = RepositoryScore.objects.get(id=version_id)

    wb = Workbook()
    ws = wb.active
    ws.title = "RSMM Results"

    # Header
    ws.append([
        "Repository",
        "Version",
        "Category",
        "Completed",
        "Total",
        "Subcategory",
        "Task",
        "Status"
    ])

    # Flatten your nested structure
    for category in obj.top_categories:
        category_name = category["name"]
        completed = category["completed"]
        total = category["total"]

        for subcategory_name, tasks in category["subcategories"].items():
            for task_name, done in tasks.items():
                ws.append([
                    obj.repo_name,
                    obj.version_name,
                    category_name,
                    completed,
                    total,
                    subcategory_name,
                    task_name,
                    "Yes" if done else "No"
                ])

    # Response
    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response['Content-Disposition'] = f'attachment; filename="{obj.repo_name}_v{obj.version}.xlsx"'

    wb.save(response)
    return response
#def download_excel(request, repo_url, version):
    #version_obj = RepositoryScoreVersion.objects.get(
      #  repository__repo_url=repo_url,
       # version=version
   # )

    #df = pd.json_normalize(version_obj.score_data)
#
    #response = HttpResponse(
      #  content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    #)
    #response['Content-Disposition'] = f'attachment; filename="score_v{version}.xlsx"'

    #df.to_excel(response, index=False)
    #return response
#@login_required



def check_score(request):
    if request.method == "POST":
        repo_url = request.POST.get("repo_url")

        if not repo_url:
            return redirect("home")

        repo_name = repo_url.rstrip("/").split("/")[-1]

        try:
            start_time = time.time()

            # 🔹 Run analysis
            result = Github_Fetcher.analyze_repo(repo_url)
            

            # 🔹 Time formatting
            elapsed = time.time() - start_time
            minutes, seconds = divmod(int(elapsed), 60)
            elapsed_text = f"{minutes}m {seconds}s" if minutes else f"{seconds}s"

            # 🔹 Prepare top categories
            top_categories_data = []

            if "breakdown" in result:
                for top_category, subcategories in result["breakdown"].items():
                    completed_count = sum(
                        1 for tasks in subcategories.values()
                        for done in tasks.values() if done
                    )
                    total_tasks = sum(len(tasks) for tasks in subcategories.values())

                    top_categories_data.append({
                        "name": top_category,
                        "completed": completed_count,
                        "total": total_tasks,
                        "subcategories": subcategories
                    })
            print("Top Categories Data:", top_categories_data)  # 🔍 DEBUG
            # 🔹 Clean result for comparison
            clean_result = copy.deepcopy(result)

            # 🔹 VERSIONING (per user + repo)
            existing_versions = RepositoryScore.objects.filter(
                repo_url=repo_url,
                #user=request.user
            ).order_by('-version')

            latest = existing_versions.first()
            new_version_needed = True

            if latest:
                old_data = json.dumps(latest.score_data, sort_keys=True)
                new_data = json.dumps(clean_result, sort_keys=True)

                if old_data == new_data:
                    new_version_needed = False

            # 🔹 Create new version ONLY if changed
            if new_version_needed:
                new_version_number = latest.version + 1 if latest else 1

                RepositoryScore.objects.create(
                    #user=request.user,
                    repo_url=repo_url,
                    repo_name=repo_name,
                    version=new_version_number,
                    version_name=f"v{new_version_number}",
                    score_data=clean_result,
                    top_categories=top_categories_data,
                )

            # 🔹 Fetch all versions (IMPORTANT: filter by user!)
            all_versions = RepositoryScore.objects.filter(
                repo_url=repo_url,
                #user=request.user
            ).order_by('-version')
            auto_versions = all_versions.filter(source="auto") if hasattr(RepositoryScore, 'source') else all_versions
            uploaded_versions = all_versions.filter(source="excel") if hasattr(RepositoryScore, 'source') else []
            current = all_versions.first()

            # 🔹 Safety check
            if not current:
                return render(request, "result.html", {
                    "error": "No results found.",
                    "repo_name": repo_name
                })

            return render(request, "result.html", {
                "repo_name": repo_name,
                "repo_url": repo_url,
                "score": current.score_data,
                "top_categories": current.top_categories,
                "versions": all_versions,
                "current_version": current.version,
                "elapsed_time": elapsed_text,
                "auto_versions": auto_versions,          
             "uploaded_versions": uploaded_versions,  
                "llm_data": None
            })

        except Exception as e:
            return render(request, "result.html", {
                "error": str(e),
                "repo_name": repo_name
            })

    return redirect("home")

def check_scoreold(request):
    if request.method == "POST":
        repo_url = request.POST.get("repo_url")

        if not repo_url:
            return redirect("home")

        repo_name = repo_url.rstrip("/").split("/")[-1]

        try:
            start_time = time.time()

            # 🔹 Run analysis
            result = Github_Fetcher.analyze_repo(repo_url)

            elapsed = time.time() - start_time
            minutes, seconds = divmod(int(elapsed), 60)
            elapsed_text = f"{minutes}m {seconds}s" if minutes else f"{seconds}s"

            # 🔹 Build UI data
            breakdown = result.get("breakdown", {})
            top_categories_data = []

            if breakdown:
                for top_category, subcategories in breakdown.items():
                    completed_count = sum(
                        1 for tasks in subcategories.values()
                        for done in tasks.values() if done
                    )
                    total_tasks = sum(len(tasks) for tasks in subcategories.values())

                    top_categories_data.append({
                        "name": top_category,
                        "completed": completed_count,
                        "total": total_tasks,
                        "subcategories": subcategories
                    })

            # 🔹 Attach to result
            result["top_categories"] = top_categories_data
            result["elapsed_time"] = elapsed_text

            # 🔹 Save main repo
            repo_obj, _ = RepositoryScore.objects.get_or_create(
                repo_url=repo_url,
                defaults={"repo_name": repo_name}
            )

            repo_obj.score_data = result
            repo_obj.top_categories = top_categories_data
            repo_obj.last_updated = timezone.now()
            repo_obj.save()

            # 🔹 Version logic (CLEAN)
            latest = repo_obj.versions.order_by('-version').first()

            if not latest:
                new_version = 1

               

            else:
                if json.dumps(latest.score_data, sort_keys=True) != json.dumps(result, sort_keys=True):
                    new_version = latest.version + 1

                   
                else:
                    new_version = latest.version

            versions = repo_obj.versions.order_by('-version')

            return render(request, "result.html", {
                "score": result,
                "top_categories": top_categories_data,
                "repo_name": repo_name,
                "repo_url": repo_url,
                "elapsed_time": elapsed_text,
                "versions": versions,
                "current_version": new_version,
            })

        except Exception as e:
            return render(request, "result.html", {
                "error": str(e),
                "repo_name": repo_name
            })

    return redirect("home")



def load_llm_data(request):
    repo_url = request.GET.get("repo_url")

    if not repo_url:
        return JsonResponse({
            "status": "error",
            "message": "Missing repo URL"
        })

    try:
        result = Github_Fetcher.analyze_repo_LLM(repo_url)
       
        print("FULL RESULT:", result)  # 🔍 DEBUG

        if not result:
            return JsonResponse({
                "status": "error",
                "message": "Empty LLM result"
            })

        # ✅ Handle both structures
        raw_llm = result.get("llm_data", result)

        # ✅ Fix nested issue
        if isinstance(raw_llm, dict) and "llm_data" in raw_llm:
            nested = raw_llm.pop("llm_data")
            raw_llm.update(nested)

        top_categories_data = []

        for category, subcategories in raw_llm.items():

            if not isinstance(subcategories, dict):
                continue

            completed_count = sum(
                1 for tasks in subcategories.values()
                if isinstance(tasks, dict)
                for done in tasks.values() if done is True
            )

            total_tasks = sum(
                len(tasks) for tasks in subcategories.values()
                if isinstance(tasks, dict)
            )

            top_categories_data.append({
                "name": category,
                "completed": completed_count,
                "total": total_tasks,
                "subcategories": subcategories
            })

        return JsonResponse({
            "status": "success",
            "llm_data": top_categories_data
        })

    except Exception as e:
        print("ERROR:", str(e))  # 🔍 DEBUG

        return JsonResponse({
            "status": "error",
            "message": str(e)
        })
def load_version(request, version_id):
    obj = RepositoryScore.objects.get(id=version_id)

    all_versions = RepositoryScore.objects.filter(
        repo_url=obj.repo_url
    ).order_by('-version')

    # 🔹 SPLIT HERE ALSO
    auto_versions = all_versions.filter(source="auto")
    uploaded_versions = all_versions.filter(source="excel")

    return render(request, "result.html", {
        "repo_name": obj.repo_name,
        "repo_url": obj.repo_url,
        "top_categories": obj.top_categories,
        "versions": all_versions,
        "auto_versions": auto_versions,        
        "uploaded_versions": uploaded_versions,  
        "current_version": obj.version,
    })
#@login_required(login_url='/accounts/login/')
def check_score_db(request):
    if request.method == "POST":
        repo_urls = [
            "https://github.com/wadpac/GGIR",
           "https://github.com/ESMValGroup/ESMValTool",
           "https://github.com/bridgedb/BridgeDb",
            "https://github.com/KernelTuner/kernel_tuner",
            "https://github.com/dianna-ai/dianna",
            "https://github.com/bacpop/PopPUNK",
            "https://github.com/WDscholia/scholia",
            "https://github.com/dalesteam/dales",
            "https://github.com/NLeSC/litstudy",
            "https://github.com/Slicer/Slicer",
            "https://github.com/neurogenomics/MAGMA_Celltyping",
            "https://github.com/OceanParcels/Parcels",
            "https://github.com/haddocking/haddock3",
            "https://github.com/multiscale/muscle3",
            "https://github.com/astra-toolbox/astra-toolbox",
            "https://github.com/eWaterCycle/ewatercycle",
            "https://github.com/oemof/oemof-solph",
            "https://github.com/glotaran/pyglotaran",
            "https://github.com/Open-MSS/MSS",
            "https://github.com/eclipse-sumo/sumo"
            
        ]
        all_results = {}
        repo_names = {}

        for repo_url in repo_urls:
            repo_name = repo_url.rstrip("/").split("/")[-1]

            try:
                # 🔹 Run fresh analysis
                result = Github_Fetcher.analyze_repo(repo_url)

                # 🔹 Prepare top categories
                top_categories_data = []

                for top_category, subcategories in result.get('breakdown', {}).items():
                    completed_count = sum(
                        1 for tasks in subcategories.values()
                        for done in tasks.values() if done
                    )
                    total_tasks = sum(len(tasks) for tasks in subcategories.values())

                    top_categories_data.append({
                        'name': top_category,
                        'completed': completed_count,
                        'total': total_tasks,
                        'subcategories': subcategories
                    })

                clean_result = copy.deepcopy(result)
                print("clean", clean_result)
                # 🔹 Get latest version
                latest = RepositoryScore.objects.filter(
                    repo_url=repo_url
                ).order_by('-version').first()

                new_version_needed = True

                if latest:
                    old_data = json.dumps(latest.score_data, sort_keys=True)
                    new_data = json.dumps(clean_result, sort_keys=True)

                    if old_data == new_data:
                        new_version_needed = False

                # 🔹 Create new version only if changed
                if new_version_needed:
                    new_version_number = latest.version + 1 if latest else 1

                    RepositoryScore.objects.create(
                        repo_url=repo_url,
                        repo_name=repo_name,
                        version=new_version_number,
                        version_name=f"v{new_version_number}",
                        score_data=clean_result,
                        top_categories=top_categories_data,
                        source="auto"
                    )

                # 🔹 Fetch latest (after possible insert)
                current = RepositoryScore.objects.filter(
                    repo_url=repo_url
                ).order_by('-version').first()

                result_to_show = copy.deepcopy(current.score_data)
                result_to_show['top_categories'] = current.top_categories

                all_results[repo_url] = result_to_show
                repo_names[repo_url] = repo_name

            except Exception as e:
                all_results[repo_url] = {"Error": str(e)}
                repo_names[repo_url] = repo_name

        return render(
            request,
            "all_reporesults.html",
            {
                "all_scores": all_results,
                "repo_names": repo_names
            }
        )

    return redirect("home")
def load_llm_data_db(request):
    if request.method == "POST":

        repo_urls = [
           # "https://github.com/wadpac/GGIR",
          # "https://github.com/ESMValGroup/ESMValTool",
          # "https://github.com/bridgedb/BridgeDb",
           # "https://github.com/KernelTuner/kernel_tuner",
            #"https://github.com/dianna-ai/dianna",
            #"https://github.com/bacpop/PopPUNK",
            #"https://github.com/WDscholia/scholia",
            #"https://github.com/dalesteam/dales",
            #"https://github.com/NLeSC/litstudy",
            #"https://github.com/Slicer/Slicer",
            #"https://github.com/neurogenomics/MAGMA_Celltyping",
            #"https://github.com/OceanParcels/Parcels",
            #"https://github.com/haddocking/haddock3",
            #"https://github.com/multiscale/muscle3",
            #"https://github.com/astra-toolbox/astra-toolbox",
            "https://github.com/eWaterCycle/ewatercycle",
            "https://github.com/oemof/oemof-solph",
            "https://github.com/glotaran/pyglotaran",
            "https://github.com/Open-MSS/MSS",
            "https://github.com/eclipse-sumo/sumo"
        ]

        all_results = {}
        repo_names = {}

        for repo_url in repo_urls:
            repo_name = repo_url.rstrip("/").split("/")[-1]

            try:
                # 🔹 Run LLM analysis
                result = Github_Fetcher.analyze_repo_LLM(repo_url)

                if not result:
                    raise Exception("Empty LLM result")

                raw_llm = result.get("llm_data", result)

                # 🔹 Fix nested issue
                if isinstance(raw_llm, dict) and "llm_data" in raw_llm:
                    nested = raw_llm.pop("llm_data")
                    raw_llm.update(nested)

                # 🔹 Prepare top categories
                top_categories_data = []

                for category, subcategories in raw_llm.items():

                    if not isinstance(subcategories, dict):
                        continue
                    
                    completed_count = sum(
                        1 for tasks in subcategories.values()
                        if isinstance(tasks, dict)
                        for done in tasks.values() if done in [True, "true", "True", "TRUE", 1, "1"]
                    )

                    total_tasks = sum(
                        len(tasks) for tasks in subcategories.values()
                        if isinstance(tasks, dict)
                    )

                    top_categories_data.append({
                        "name": category,
                        "completed": completed_count,
                        "total": total_tasks,
                        "subcategories": subcategories
                    })

                clean_result = {
                    "llm_data": raw_llm
                }

                # 🔹 Versioning logic (same as your working code)
                latest = RepositoryScore.objects.filter(
                    repo_url=repo_url
                ).order_by('-version').first()

                new_version_needed = True

                if latest:
                    old_data = json.dumps(latest.score_data, sort_keys=True)
                    new_data = json.dumps(clean_result, sort_keys=True)

                    if old_data == new_data:
                        new_version_needed = False

                if new_version_needed:
                    new_version_number = latest.version + 1 if latest else 1

                    RepositoryScore.objects.create(
                        repo_url=repo_url,
                        repo_name=repo_name,
                        version=new_version_number,
                        version_name=f"v{new_version_number}",
                        score_data=clean_result,
                        top_categories=top_categories_data,
                        source="llm_auto"
                    )

                # 🔹 Get latest version
                current = RepositoryScore.objects.filter(
                    repo_url=repo_url
                ).order_by('-version').first()

                result_to_show = copy.deepcopy(current.score_data)
                result_to_show['top_categories'] = current.top_categories

                all_results[repo_url] = result_to_show
                repo_names[repo_url] = repo_name

            except Exception as e:
                all_results[repo_url] = {"error": str(e)}
                repo_names[repo_url] = repo_name

        return render(
            request,
            "all_reporesults.html",
            {
                "all_scores": all_results,
                "repo_names": repo_names
            }
        )

    return redirect("home")
'''

def load_llm_data_db(request):
    if request.method != "POST":
        return redirect("home")

    repo_urls = [
          "https://github.com/oemof/oemof-solph",
       
    ]

    all_results = {}
    repo_names = {}

    def is_true(val):
        return str(val).strip().lower() in {
            "true", "1", "yes", "y", "completed", "done"
        }

    for repo_url in repo_urls:
        repo_name = repo_url.rstrip("/").split("/")[-1]

        try:
            # =========================
            # 1. LLM ANALYSIS
            # =========================
            result = Github_Fetcher.analyze_repo_LLM(repo_url)

            if not result:
                raise Exception("Empty LLM result")

            raw_llm = result.get("llm_data", result)

            # FIX nested llm_data issue safely
            if isinstance(raw_llm, dict) and isinstance(raw_llm.get("llm_data"), dict):
                raw_llm = raw_llm["llm_data"]

            # =========================
            # 2. SCORE CALCULATION
            # =========================
            top_categories_data = []

            if isinstance(raw_llm, dict):

                for category, subcategories in raw_llm.items():

                    completed_count = 0
                    total_tasks = 0

                    if isinstance(subcategories, dict):

                        for _, tasks in subcategories.items():

                            # CASE: nested dict of tasks
                            if isinstance(tasks, dict):
                                for _, done in tasks.items():
                                    total_tasks += 1
                                    if is_true(done):
                                        completed_count += 1

                            # CASE: list of tasks
                            elif isinstance(tasks, list):
                                for done in tasks:
                                    total_tasks += 1
                                    if is_true(done):
                                        completed_count += 1

                            # CASE: single boolean
                            else:
                                total_tasks += 1
                                if is_true(tasks):
                                    completed_count += 1

                    top_categories_data.append({
                        "name": category,
                        "completed": completed_count,
                        "total": total_tasks,
                        "subcategories": subcategories
                    })

            clean_result = {
                "llm_data": raw_llm
            }

            # =========================
            # 3. VERSIONING
            # =========================
            latest = RepositoryScore.objects.filter(
                repo_url=repo_url
            ).order_by('-version').first()

            new_version_needed = True

            if latest:
                old_data = json.dumps(latest.score_data, sort_keys=True)
                new_data = json.dumps(clean_result, sort_keys=True)

                if old_data == new_data:
                    new_version_needed = False

            if new_version_needed:
                new_version_number = latest.version + 1 if latest else 1

                RepositoryScore.objects.create(
                    repo_url=repo_url,
                    repo_name=repo_name,
                    version=new_version_number,
                    version_name=f"v{new_version_number}",
                    score_data=clean_result,
                    top_categories=top_categories_data,
                    source="llm_auto"
                )

            # =========================
            # 4. FETCH LATEST
            # =========================
            current = RepositoryScore.objects.filter(
                repo_url=repo_url
            ).order_by('-version').first()

            result_to_show = copy.deepcopy(current.score_data)
            result_to_show["top_categories"] = current.top_categories

            all_results[repo_url] = result_to_show
            repo_names[repo_url] = repo_name

        except Exception as e:
            all_results[repo_url] = {"error": str(e)}
            repo_names[repo_url] = repo_name

    return render(
        request,
        "all_reporesults.html",
        {
            "all_scores": all_results,
            "repo_names": repo_names
        }
    ) '''
def export_to_excel(request):
    records = RepositoryScore.objects.all().order_by('repo_url', '-version')

    data = []

    for r in records:
        row = {
            "Repo Name": r.repo_name,
            "Repo URL": r.repo_url,
            "Version": r.version_name,
            "Source": r.source,
            "Created At": r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }

        breakdown = r.score_data.get("breakdown", {})

        for top_cat, subcats in breakdown.items():
            for subcat, tasks in subcats.items():
                for task, value in tasks.items():
                    column_name = f"{task}"
                    row[column_name] = 1 if value else 0   # True/False → 1/0

        data.append(row)

    df = pd.DataFrame(data)

    # Fill missing columns (important for consistency)
    df = df.fillna(0)

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="full_repository_scores.xlsx"'

    df.to_excel(response, index=False)

    return response  
def export_llm_to_excel(request):

    # ✅ Get only latest version per repo
    records = (
        RepositoryScore.objects
        .order_by('repo_url', '-version')
        .distinct('repo_url')
    )

    data = []

    for r in records:
        row = {
            "Repo Name": r.repo_name,
            "Repo URL": r.repo_url,
            "Version": r.version_name,
            "Source": r.source,
            "Created At": r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        }

        score_data = r.score_data

        # 🔹 CASE 1: Multi-LLM structure
        if "llms" in score_data:
            for llm_name, llm_data in score_data["llms"].items():
                for top_cat, subcats in llm_data.items():
                    for subcat, tasks in subcats.items():
                        for task, value in tasks.items():
                            column_name = f"{llm_name}_{task}"
                            row[column_name] = 1 if value else 0

        # 🔹 CASE 2: Single LLM
        elif "llm_data" in score_data:
            llm_data = score_data["llm_data"]

            for top_cat, subcats in llm_data.items():
                for subcat, tasks in subcats.items():
                    for task, value in tasks.items():
                        column_name = f"{task}"
                        row[column_name] = 1 if value else 0

        else:
            row["Error"] = "No LLM data"

        data.append(row)

    df = pd.DataFrame(data)

    # ✅ Fill missing columns
    df = df.fillna(0)

    # ✅ Create response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = 'attachment; filename="llm_results.xlsx"'

    df.to_excel(response, index=False)

    return response 
def compare_results(request):
    repo_urls = request.GET.getlist("repos")
    if len(repo_urls) < 2:
        return render(request, "compare_results.html", {"error": "Select at least two repositories to compare."})

    repos_data = {}
    for repo_url in repo_urls:
        repo = RepositoryScore.objects.filter(repo_url=repo_url).first()
        if repo:
            repos_data[repo.repo_name] = repo.top_categories
        else:
            repos_data[repo_url] = []

    # Radar chart data (per repo)
    all_categories = sorted({cat["name"] for categories in repos_data.values() for cat in categories})
    chart_data = {"labels": all_categories, "datasets": []}
    category_details = {}

    for repo_name, categories in repos_data.items():
        data_points = []
        category_details[repo_name] = {}
        for cat_name in all_categories:
            cat = next((c for c in categories if c["name"] == cat_name), None)
            if cat:
                data_points.append(cat["completed"])  # number of practices
                category_details[repo_name][cat_name] = cat["subcategories"]
            else:
                data_points.append(0)
                category_details[repo_name][cat_name] = {}
        chart_data["datasets"].append({
            "label": repo_name,
            "data": data_points,
            "fill": True
        })

    # Aggregated "Most Followed Practices" data
    practice_counts = defaultdict(int)
    for repo_name, categories in repos_data.items():
        for cat in categories:
            for subcat_name, tasks in cat['subcategories'].items():
                for task_name, done in tasks.items():
                    if done:
                        practice_counts[task_name] += 1

    popular_practices = sorted(practice_counts.items(), key=lambda x: x[1], reverse=True)
    practice_labels = [p[0] for p in popular_practices]
    practice_values = [p[1] for p in popular_practices]

    return render(request, "compare_results.html", {
        "chart_data": mark_safe(json.dumps(chart_data)),
        "repos": list(repos_data.keys()),
        "categories": all_categories,
        "category_details": mark_safe(json.dumps(category_details)),
        "practice_labels": mark_safe(json.dumps(practice_labels)),
        "practice_values": mark_safe(json.dumps(practice_values))
    })
    
@xframe_options_exempt
def rsmm_focus_view(request):
    def build_hierarchy(name, node):
        if isinstance(node, dict):
            return {
                "name": name,
                "children": [build_hierarchy(k, v) for k, v in node.items()]
            }
        else:
            # Leaf node (practice string)
            return {"name": f"{node}"}

    rsmm_data = build_hierarchy("RSMM", Score)

    return render(request, "rsmm_visual.html", {
        "focus_json": json.dumps(rsmm_data)
    })
    
def generate_true_false_matrix(score_definition, analysis_result):
    rows = []
    breakdown = analysis_result.get("breakdown", {})  

    for focus_area, capabilities in score_definition.items():
        focus_data = breakdown.get(focus_area, {}) 

        for capability, col_map in capabilities.items():
            analysis_values = focus_data.get(capability, {})

            
            
            
            # Normalize keys in analysis values
            normalized_analysis = {k.strip().lower(): v for k, v in analysis_values.items()}

            row = {
                "Focus Area": focus_area,
                "Capability": capability
            }

            for col in range(1, 11):
                col_str = str(col)
                practice = col_map.get(col_str)
                if not practice:
                    row[col_str] = ""
                else:
                    normalized_practice = practice.strip().lower()
                    is_passed = normalized_analysis.get(normalized_practice, False)
                    row[str(col)] = "✔" if is_passed else "✖"
            rows.append(row)

    return rows


def compute_maturity_levels(rows):
    focus_area_to_capabilities = defaultdict(list)

    for row in rows:
        focus_area = row["Focus Area"]
        practice_levels = [row.get(str(col), "") or "" for col in range(1, 11)]
        focus_area_to_capabilities[focus_area].append(practice_levels)
       
    maturity_levels = {}

    for area, capability_rows in focus_area_to_capabilities.items():
        max_level = 0
        for level in range(10):  # Level 1–10
            all_pass = all(
                (cap_row[level] == "✔" or cap_row[level] == "")
                for cap_row in capability_rows
            )
           
            if all_pass:
                max_level += 1
            else:
                break
        maturity_levels[area] = max_level

    return maturity_levels





def generate_html_table(df):
    """Generate compact HTML table with fixed layout"""

    html = '''
    <div style="overflow-x:auto;">
    <table class="table table-bordered table-sm"
           style="border-collapse: collapse; width: 100%; table-layout: fixed;">
    '''

    # =========================
    # HEADER (VERY IMPORTANT)
    # =========================
    html += "<thead><tr>"
    for i, col in enumerate(df.columns):
        if i == 0:
            width = "140px"   # Focus Area
        elif i == 1:
            width = "220px"   # Capability
        else:
            width = "40px"    # Score columns (1–10)

        html += f"""
        <th style='
            border:1px solid #ccc;
            text-align:center;
            padding:6px;
            width:{width};
            font-size:13px;
        '>{col}</th>
        """
    html += "</tr></thead><tbody>"

    # =========================
    # BODY
    # =========================
    previous_focus_area = None
    focus_area_counts = df["Focus Area"].value_counts()

    for _, row in df.iterrows():
        html += "<tr>"

        # -------- Focus Area (rowspan)
        focus_area = row["Focus Area"]
        if focus_area != previous_focus_area:
            rowspan = focus_area_counts[focus_area]
            html += f"""
            <td rowspan="{rowspan}" style="
                border:1px solid #ccc;
                vertical-align: middle;
                padding:6px;
                background-color:#f9f9f9;
                width:100px;
                word-break: break-word;
                white-space: normal;
                font-size:13px;
            ">
                {focus_area}
            </td>
            """
            previous_focus_area = focus_area

        # -------- Capability
        html += f"""
        <td style="
            border:1px solid #ccc;
            padding:6px;
            width:100px;
            word-break: break-word;
            white-space: normal;
            font-size:13px;
        ">
            {row['Capability']}
        </td>
        """

        # -------- Score columns (✔ / ✖)
        for col in df.columns[2:]:
            cell_value = row[col]

            bg = "#e6ffe6" if cell_value == "✔" else "#ffe6e6" if cell_value == "✖" else "#fff"

            html += f"""
            <td style="
                border:1px solid #ccc;
                text-align:center;
                padding:2px;
                background-color:{bg};
                width:30px;
                font-size:13px;
                white-space:nowrap;
            ">
                {cell_value}
            </td>
            """

        html += "</tr>"

    html += "</tbody></table></div>"

    return html




def generate_table(request):
    if request.method == "POST":
        selected_repos = json.loads(request.POST.get("selected_repos", "[]"))
        if not selected_repos:
            return redirect("check_score")

        # Ensure score_definition is available
        score_definition = request.session.get("score_definition")
        if not score_definition:
            # Fallback to default Score dict if session key missing
            from .score import Score
            score_definition = Score
            request.session['score_definition'] = Score

        tables = []
        
        for repo_url in selected_repos:
            repo = RepositoryScore.objects.filter(repo_url=repo_url).order_by("-version").first()
            print(repo)
            repo_url = repo_url.rstrip("/") 
            table_data = generate_true_false_matrix(score_definition, repo.score_data)
            df = pd.DataFrame(table_data).reset_index(drop=True)
            html = generate_html_table(df)
            tables.append({
                "repo": repo_url,
                "repo_name": repo.repo_name,
                "html_table": html,
                "maturity_levels": compute_maturity_levels(table_data),
            })

        return render(request, "table_result.html", {"tables": tables})

    return redirect("check_score")






def index(request):
    return render(request, 'index.html')

def userinputs(request):
    return render(request, 'userinputs.html')

def calculate_score(request):
    if request.method == 'POST':
        user_answers = {
            'has_tests': request.POST.get('has_tests') == 'yes',
            'has_ci': request.POST.get('has_ci') == 'yes',
            'has_docs': request.POST.get('has_docs') == 'yes',
        }

        score = 0
        breakdown = {}

        if user_answers['has_tests']:
            breakdown['Test Coverage'] = 10
            score += 10
        else:
            breakdown['Test Coverage'] = 0

        if user_answers['has_ci']:
            breakdown['CI/CD Setup'] = 10
            score += 10
        else:
            breakdown['CI/CD Setup'] = 0

        if user_answers['has_docs']:
            breakdown['Developer Docs'] = 10
            score += 10
        else:
            breakdown['Developer Docs'] = 0

        return JsonResponse({'total': score, 'breakdown': breakdown})
    return JsonResponse({'error': 'POST required'}, status=405)


