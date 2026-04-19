import os
import uuid
import json
from datetime import datetime
from django.shortcuts import render, redirect
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .utils import process_multiple_files, merge_responses, chat_without_files
from .models import User, Chat

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin"

admin_sessions = {}


def register(request):
    if request.method == "POST":
        name = request.POST.get("name")
        username = request.POST.get("username")
        email = request.POST.get("email")
        mobile = request.POST.get("mobile")
        password = request.POST.get("password")

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return render(request, "register.html")

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already exists")
            return render(request, "register.html")

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=name,
            mobile=mobile,
        )
        login(request, user)
        return redirect("home")

    return render(request, "register.html")


def login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect("home")
        else:
            messages.error(request, "Invalid credentials")
            return render(request, "login.html")
    return render(request, "login.html")


def logout_view(request):
    logout(request)
    return redirect("landing")


def forgot_password(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        confirm_password = request.POST.get("confirm_password")

        if not password and not confirm_password:
            try:
                user = User.objects.get(username=username)
            except User.DoesNotExist:
                messages.error(request, "Username not found")
                return render(request, "forgotpassword.html")
            return render(
                request,
                "forgotpassword.html",
                {"username": username, "show_form": True},
            )

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            messages.error(request, "Username not found")
            return render(request, "forgotpassword.html")

        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            return render(
                request,
                "forgotpassword.html",
                {"username": username, "show_form": True},
            )

        if not password or len(password) < 6:
            messages.error(request, "Password must be at least 6 characters")
            return render(
                request,
                "forgotpassword.html",
                {"username": username, "show_form": True},
            )

        user.set_password(password)
        user.save()
        messages.success(
            request,
            "Password updated successfully. Please login with your new password.",
        )
        return redirect("login")

    return render(request, "forgotpassword.html")


def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session_key = request.session.session_key or request.session.create()
            admin_sessions[session_key] = True
            return redirect("admin_home")
        else:
            messages.error(request, "Invalid admin credentials")
            return render(request, "admin_login.html")
    return render(request, "admin_login.html")


def admin_logout(request):
    session_key = request.session.session_key
    if session_key in admin_sessions:
        del admin_sessions[session_key]
    return redirect("landing")


def admin_home(request):
    session_key = request.session.session_key
    if not admin_sessions.get(session_key):
        return redirect("admin_login")

    total_users = User.objects.count()
    total_chats = Chat.objects.count()
    users = User.objects.all().order_by("-date_joined")

    return render(
        request,
        "admin_home.html",
        {
            "active_tab": "home",
            "total_users": total_users,
            "total_chats": total_chats,
            "total_files": 0,
            "users": users,
        },
    )


def admin_users(request):
    session_key = request.session.session_key
    if not admin_sessions.get(session_key):
        return redirect("admin_login")

    users = User.objects.all().order_by("-date_joined")
    return render(
        request,
        "user_list.html",
        {
            "active_tab": "userlist",
            "users": users,
        },
    )


def landing(request):
    return render(request, "landing.html")


@login_required
def index(request):
    return render(request, "index.html")


@login_required
@csrf_exempt
def get_chats(request):
    chats = Chat.objects.filter(user=request.user).order_by("-updated_at")
    chat_data = [
        {
            "id": str(chat.id),
            "title": chat.title,
            "messages": chat.messages,
            "created_at": chat.created_at.isoformat(),
            "updated_at": chat.updated_at.isoformat(),
        }
        for chat in chats
    ]
    return JsonResponse({"chats": chat_data})


@login_required
@csrf_exempt
def save_chat(request):
    if request.method == "POST":
        data = json.loads(request.body)
        chat_id = data.get("id")
        title = data.get("title", "New Chat")
        messages = data.get("messages", [])

        if chat_id:
            try:
                chat = Chat.objects.get(id=chat_id, user=request.user)
                chat.title = title
                chat.messages = messages
                chat.save()
            except Chat.DoesNotExist:
                return JsonResponse({"error": "Chat not found"}, status=404)
        else:
            chat = Chat.objects.create(
                user=request.user,
                title=title[:50] + "..." if len(title) > 50 else title,
                messages=messages,
            )
            chat_id = chat.id

        return JsonResponse({"success": True, "chat_id": str(chat_id)})

    return JsonResponse({"error": "Invalid method"}, status=405)


@login_required
@csrf_exempt
def delete_chat(request):
    if request.method == "POST":
        data = json.loads(request.body)
        chat_id = data.get("id")

        try:
            chat = Chat.objects.get(id=chat_id, user=request.user)
            chat.delete()
            return JsonResponse({"success": True})
        except Chat.DoesNotExist:
            return JsonResponse({"error": "Chat not found"}, status=404)

    return JsonResponse({"error": "Invalid method"}, status=405)


@login_required
@csrf_exempt
def upload_and_query(request):
    if request.method != "POST":
        return JsonResponse({"error": "Only POST method is allowed"}, status=405)

    files = request.FILES.getlist("files")
    question = request.POST.get("question", "").strip()
    chat_history = request.POST.get("chat_history", "[]")

    try:
        chat_history_list = json.loads(chat_history) if chat_history else []
    except:
        chat_history_list = []

    if not question:
        return JsonResponse({"error": "Please enter a question"}, status=400)

    uploaded_files = []
    response_text = ""

    try:
        if files:
            for uploaded_file in files:
                file_extension = os.path.splitext(uploaded_file.name)[1].lower()

                if file_extension not in [
                    ".jpg",
                    ".jpeg",
                    ".png",
                    ".pdf",
                    ".docx",
                    ".txt",
                ]:
                    return JsonResponse(
                        {
                            "error": f"Unsupported file type: {uploaded_file.name}. Supported types: JPG, JPEG, PNG, PDF, DOCX, TXT"
                        },
                        status=400,
                    )

                unique_filename = f"{uuid.uuid4().hex}_{uploaded_file.name}"
                file_path = os.path.join(settings.MEDIA_ROOT, unique_filename)

                with open(file_path, "wb") as f:
                    for chunk in uploaded_file.chunks():
                        f.write(chunk)

                uploaded_files.append(file_path)

            results = process_multiple_files(uploaded_files, question)

            for msg in chat_history_list:
                if msg.get("with_files"):
                    chat_history_list = []
                    break

            response_text = merge_responses(results, question)
        else:
            response_text = chat_without_files(question, chat_history_list)

        for file_path in uploaded_files:
            if os.path.exists(file_path):
                os.remove(file_path)

        return JsonResponse(
            {
                "success": True,
                "response": response_text,
                "files_processed": len(uploaded_files) if files else 0,
            }
        )

    except Exception as e:
        for file_path in uploaded_files:
            if os.path.exists(file_path):
                os.remove(file_path)

        return JsonResponse(
            {"error": f"An error occurred while processing your request: {str(e)}"},
            status=500,
        )
