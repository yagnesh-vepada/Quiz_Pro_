from django.shortcuts import render
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.decorators import login_required
from .models import Quiz, Question, UserQuizAttempt, UserAnswer, UserStreak


# signup view
def signup(request):
    if request.method == "POST":
        full_name = request.POST["fullname"]
        email = request.POST["email"]
        username = request.POST["username"]
        password = request.POST["password1"]
        confirm_password = request.POST["confirm_password"]

        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return render(request, "signup.html")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return render(request, "signup.html")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return render(request, "signup.html")

        # Create user
        first_name, *last_name = full_name.split(" ", 1)
        last_name = last_name[0] if last_name else ""

        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=first_name,
            last_name=last_name
        )
        user.save()

        messages.success(request, "Account created successfully! Please login.")
        return redirect("login")

    return render(request, "signup.html")


# login view
def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("dashboard")
        else:
            messages.error(request, "Invalid username or password")
            return render(request, "login.html")

    return render(request, "login.html")




def logout_view(request):
    if request.method == "POST":
        logout(request)
        return redirect('login_view')



from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import render, redirect

@login_required
def update_profile(request):
    user = request.user
    profile = user.profile  # Access related Profile

    if request.method == "POST":
        # Update built-in User fields
        user.first_name = request.POST.get("first_name", user.first_name)
        user.last_name = request.POST.get("last_name", user.last_name)
        user.email = request.POST.get("email", user.email)
        user.save()

        # Update Profile fields
        profile.bio = request.POST.get("bio", profile.bio)
        profile.location = request.POST.get("location", profile.location)
        profile.theme = request.POST.get("theme", profile.theme)
        profile.gender = request.POST.get("gender", getattr(profile, "gender", None))
        profile.birthday = request.POST.get("birthday", getattr(profile, "birthday", None))

        # Handle avatar upload
        if "avatar" in request.FILES:
            profile.avatar = request.FILES["avatar"]

        profile.save()

        messages.success(request, "Profile updated successfully!")
        return redirect("dashboard")

    return render(request, "update_profile.html", {"user": user, "profile": profile})

def dashboard(request):
    profile = request.user.profile  # now this works
    streak,created = UserStreak.objects.get_or_create(user=request.user)
    return render(request, "dashboard.html", {
        "profile": profile,
        "streak": streak.display_streak,
    })


from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .utils import generate_categories, fetch_questions
from .models import Quiz, Question, UserQuizAttempt, UserAnswer

@login_required
def quiz_home(request):
    categories_data = generate_categories()
    request.session["categories_data"] = categories_data
    return render(request, "quiz_home.html", {"categories": categories_data["categories"]})

@login_required
def get_subcategories(request):
    category_name = request.GET.get("category")
    categories_data = request.session.get("categories_data", {})
    subcategories = []
    if "categories" in categories_data:
        for cat in categories_data["categories"]:
            if cat["name"] == category_name:
                subcategories = cat["subcategories"]
                break
    return JsonResponse({"subcategories": subcategories})

@login_required
def start_quiz(request):
    if request.method == "POST":
        category = request.POST.get("category")
        subcategory = request.POST.get("subcategory")
        difficulty = request.POST.get("difficulty")

        quiz_data = fetch_questions(category, subcategory, difficulty)
                # --- ADD THIS LINE FOR DEBUGGING ---
        print("---------- QUIZ DATA FROM FETCH ----------")
        print(quiz_data)
        print("----------------------------------------")
        # ----------------------------------------

        quiz = Quiz.objects.create(
            title=f"{category} - {subcategory}",
            category=category,
            subcategory=subcategory,
            difficulty=difficulty,
            generated_by_ai=True
        )

        for q in quiz_data["mcqs"]:
            Question.objects.create(
                quiz=quiz,
                text=q["mcq"],
                option_a=q["options"]["a"],
                option_b=q["options"]["b"],
                option_c=q["options"]["c"],
                option_d=q["options"]["d"],
                correct_answer=q["correct"].upper(),
                explanation=q.get("explanation", ""),
                generated_by_ai=True
            )

        request.session["quiz_id"] = quiz.id
        return redirect("take_quiz")
    return redirect("quiz_home")

@login_required
def take_quiz(request):
    quiz_id = request.session.get("quiz_id")
    if not quiz_id:
        return redirect("quiz_home")
    quiz = Quiz.objects.get(id=quiz_id)
    # --- ADD THIS LINE FOR DEBUGGING ---
    print(f"--- START_QUIZ ---")
    print(f"Quiz created with ID: {quiz.id}. It has {quiz.questions.count()} questions.")
    print(f"------------------")
    # ----------------------------------
    questions = quiz.questions.all()
    print(questions)
    return render(request, "take_quiz.html", {"quiz": quiz, "questions": questions})

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from .models import Quiz, UserQuizAttempt, UserAnswer


@login_required
def submit_quiz(request):
    if request.method != "POST":
        return redirect("quiz_home")

    quiz_id = request.session.get("quiz_id")
    if not quiz_id:
        return redirect("quiz_home")

    quiz = Quiz.objects.get(id=quiz_id)
    questions = list(quiz.questions.all())

    attempt = UserQuizAttempt.objects.create(user=request.user, quiz=quiz)
    score = 0
    results = []

    for idx, question in enumerate(questions):
        qid = f"q{idx}"
        selected_key = request.POST.get(qid)  # may be None or 'A'/'B' etc.

        # Normalize selected_key to uppercase letter if present
        if selected_key:
            selected_key = selected_key.strip().upper()

        # Normalize saved correct answer as uppercase as well
        correct_key = (question.correct_answer or "").strip().upper()

        is_correct = bool(selected_key and selected_key == correct_key)
        if is_correct:
            score += 1

        # Save UserAnswer with uppercase letter (if any)
        UserAnswer.objects.create(
            attempt=attempt,
            question=question,
            selected_answer=selected_key if selected_key else None,
            is_correct=is_correct
        )

        # Get textual representations (use lowercase field names)
        selected_text = "(Not answered)"
        if selected_key:
            selected_text = getattr(question, f'option_{selected_key.lower()}', "(Not answered)")

        correct_text = getattr(question, f'option_{correct_key.lower()}', "Error")

        results.append({
            'question': question,
            'selected_text': selected_text,
            'correct_text': correct_text,
            'is_correct': is_correct
        })

    attempt.score = score
    attempt.save()

    streak, _ = UserStreak.objects.get_or_create(user=request.user)
    streak.update_streak()

    return render(request, "result.html", {
        "score": score,
        "total": len(questions),
        "results": results
    })


@login_required
def profile(request):
    attempts = UserQuizAttempt.objects.filter(user=request.user).order_by("-attempted_at")
    return render(request, "profile.html", {"attempts": attempts})


from django.contrib.auth.decorators import login_required
from .models import UserQuizAttempt, UserAnswer

@login_required
def quiz_history(request):
    """
    Shows all past quiz attempts for the logged-in user,
    including selected answers, correct answers, and explanations.
    """
    attempts = (
        UserQuizAttempt.objects
        .filter(user=request.user)
        .select_related("quiz")
        .prefetch_related("answers__question")
        .order_by("-attempted_at")
    )

    # Prepare context with nested data
    quiz_data = []
    for attempt in attempts:
        answers_data = []
        for ans in attempt.answers.all():
            q = ans.question
            answers_data.append({
                "question_text": q.text,
                "options": {
                    "A": q.option_a,
                    "B": q.option_b,
                    "C": q.option_c,
                    "D": q.option_d,
                },
                "selected_answer": ans.selected_answer,
                "selected_text": getattr(q, f"option_{ans.selected_answer.lower()}", "Not answered") if ans.selected_answer else "(Not answered)",
                "correct_answer": q.correct_answer,
                "correct_text": getattr(q, f"option_{q.correct_answer.lower()}", "Error"),
                "is_correct": ans.is_correct,
                "explanation": q.explanation or "No explanation provided.",
            })
        quiz_data.append({
            "quiz_id": attempt.quiz.id,
            "quiz_title": attempt.quiz.title,
            "score": attempt.score,
            "total": attempt.quiz.questions.count(),
            "attempted_at": attempt.attempted_at,
            "answers": answers_data,
        })

    return render(request, "quiz_history.html", {"quiz_data": quiz_data})


from django.db.models import Max, F
from .models import Quiz, UserQuizAttempt

from django.shortcuts import render
from django.db.models import Max
from .models import Quiz, UserQuizAttempt

def leaderboard(request):
    category = request.GET.get('category')
    subcategory = request.GET.get('subcategory')

    categories = Quiz.objects.values_list('category', flat=True).distinct()
    subcategories = (
        Quiz.objects.filter(category=category)
        .values_list('subcategory', flat=True)
        .distinct()
        if category else []
    )

    leaderboard_data = []

    if category and subcategory:
        quizzes = Quiz.objects.filter(category=category, subcategory=subcategory)

        # ✅ Fetch top scorers per quiz, including quiz title and user details
        leaderboard_data = (
            UserQuizAttempt.objects.filter(quiz__in=quizzes)
            .select_related('user', 'quiz')
            .order_by('-score', 'attempted_at')[:10]
        )

    context = {
        'categories': categories,
        'subcategories': subcategories,
        'selected_category': category,
        'selected_subcategory': subcategory,
        'leaderboard_data': leaderboard_data,
    }

    return render(request, 'leaderboard.html', context)


from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.db.models import Avg, Max, Count
from .models import UserQuizAttempt, Quiz

@login_required
def profile_summary(request):
    """
    Shows summary of all quizzes attempted by the logged-in user:
    total attempts, total quizzes, average score, highest score, etc.
    """
    attempts = UserQuizAttempt.objects.filter(user=request.user).select_related('quiz')

    total_attempts = attempts.count()
    total_quizzes = attempts.values('quiz').distinct().count()
    average_score = attempts.aggregate(avg_score=Avg('score'))['avg_score'] or 0
    highest_score = attempts.aggregate(max_score=Max('score'))['max_score'] or 0

    # Optional: latest 5 attempts for preview
    latest_attempts = attempts.order_by('-attempted_at')[:5]

    # Prepare context for latest attempts
    latest_attempts_data = []
    for attempt in latest_attempts:
        latest_attempts_data.append({
            "quiz_title": attempt.quiz.title,
            "score": attempt.score,
            "total": attempt.quiz.questions.count(),
            "attempted_at": attempt.attempted_at,
        })

    context = {
        'total_attempts': total_attempts,
        'total_quizzes': total_quizzes,
        'average_score': round(average_score, 2),
        'highest_score': highest_score,
        'latest_attempts': latest_attempts_data,
    }

    return render(request, 'profile_summary.html', context)

@login_required
def retake_quiz(request, quiz_id):
    try:
        quiz = Quiz.objects.get(id=quiz_id)
    except Quiz.DoesNotExist:
        messages.error(request, "Quiz not found.")
        return redirect("quiz_history")

    # Store quiz in session and redirect to the same take_quiz flow
    request.session["quiz_id"] = quiz.id
    return redirect("take_quiz")
