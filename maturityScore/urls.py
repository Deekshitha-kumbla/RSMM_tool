from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('', views.home, name='home'),
    path('/home', views.home, name='home'),
    path('index/', views.index, name='index'),
    path('userinputs/', views.userinputs, name='userinputs'),  # Yes/No form
    path('result/', views.calculate_score, name='calculate_score'),  # JSON response
     path('check-score/', views.check_score, name='check_score'),
      #path('score/<int:repo_id>/', views.score_result, name='score_result'),
    #path('submit_feedback/', views.submit_feedback, name='submit_feedback'),
    path("load-llm/", views.load_llm_data, name="load_llm"),
     path('check-score-db', views.check_score_db, name='check_score_db'),
    path("generate-table/", views.generate_table, name="generate_table"),
    path("rsmm/", views.rsmm_focus_view, name="rsmm_focus_view"),
   path('more-details/', views.practices_details, name='more_details'),
   path("compare/", views.compare_results, name="compare_results"),
     path('accounts/login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('accounts/logout/', auth_views.LogoutView.as_view(), name='logout'),
 path('admin/', admin.site.urls),
 path("load-version/<int:version_id>/", views.load_version, name="load_version"),
 path('download/<int:version_id>/', views.download_excel, name='download_excel'),
 #path('download/<int:repo_id>/<str:version>/', views.download_version, name='download_version'),
    path('accounts/', include('allauth.urls')),  # 👈 This line is key
 #path('download-excel/<path:repo_url>/<int:version>/', views.download_excel, name='download_excel'),
 # path('search-practices/', views.search_practices, name='search_practices'),
path('upload-excel/', views.upload_excel, name='upload_excel'),

    path('export-excel/', views.export_to_excel, name='export_excel'),
path('run-llm/', views.load_llm_data_db, name='load_llm_data_db'),
path('export-llm-excel/', views.export_llm_to_excel, name='export_llm_excel'),
]
