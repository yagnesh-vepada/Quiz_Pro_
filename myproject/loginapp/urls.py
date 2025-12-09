
from django.contrib import admin
from django.urls import path,include
from . import views
from django.conf import settings
from django.conf.urls.static import static


# urlpatterns = [
#     path('',views.login_view,name='login'),
#     path("signup/", views.signup, name="signup"),
#     path("dashboard/", views.dashboard, name="dashboard"),
#     path('logout/', views.logout_view, name='logout'), 
#     path('update-profile/', views.update_profile, name='update_profile'),
#     path('login/', views.login_view, name='login_view'),
#     path('logout/', views.logout_view, name='logout'),
# ] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


# from django.urls import path
# from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path("signup/", views.signup, name="signup"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path('logout/', views.logout_view, name='logout'), 
    path('update-profile/', views.update_profile, name='update_profile'),
    path('login/', views.login_view, name='login_view'),

    # Quiz URLs
    path('quiz/', views.quiz_home, name='quiz_home'),
    path('quiz/subcategories/', views.get_subcategories, name='get_subcategories'),
    path('quiz/start/', views.start_quiz, name='start_quiz'),
    path('quiz/take/', views.take_quiz, name='take_quiz'),
    path('quiz/submit/', views.submit_quiz, name='submit_quiz'),
    path('profile/', views.profile, name='profile'),
    path('quiz-history/', views.quiz_history, name='quiz_history'),
    path('leaderboard/', views.leaderboard, name='leaderboard'),
    path('profile_summary/', views.profile_summary, name='profile_summary'),
    path("retake_quiz/<int:quiz_id>/", views.retake_quiz, name="retake_quiz"),

]
