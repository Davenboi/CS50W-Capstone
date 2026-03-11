import json
from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.http import HttpResponseRedirect, JsonResponse
from django.shortcuts import render, get_object_or_404
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt 
from .models import User, Board, Column, Card, Row, ActivityLog, Announcement
from django.contrib.auth.hashers import check_password
from django.contrib.auth.decorators import login_required
import csv
from io import StringIO
from django.db import transaction
from django.db.models import Sum, Count, Q
from django.utils import timezone
from django.http import HttpResponse
from datetime import timedelta


def index(request):
    if not request.user.is_authenticated:
        return HttpResponseRedirect(reverse("login"))
    user_boards = Board.objects.filter(owner=request.user).order_by('-created_at')
    announcements = Announcement.objects.all().order_by('-timestamp')[:5]
    
    return render(request, "kanban/index.html", {
        "boards": user_boards,
        "announcements": announcements
    })

# --- ADD ANNOUNCEMENT API ---
@login_required
@csrf_exempt
def add_announcement(request):
    """
    Creates a new global announcement/comment.
    """
    if request.method == "POST":
        data = json.loads(request.body)
        content = data.get("content", "").strip()
        if content:
            Announcement.objects.create(author=request.user, content=content)
            return JsonResponse({"message": "Success"}, status=201)
        return JsonResponse({"error": "Empty content"}, status=400)
    return JsonResponse({"error": "Invalid method"}, status=405)


def create_board(request):
    if request.method == "POST" and request.user.is_authenticated:
        title = request.POST["title"].strip()
        if title:
            new_board = Board(title=title, owner=request.user)
            new_board.save()
    return HttpResponseRedirect(reverse("index"))

def login_view(request):
    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "kanban/login.html", {"message": "Invalid username and/or password."})
    return render(request, "kanban/login.html")

def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))

def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "kanban/register.html", {"message": "Passwords must match."})
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "kanban/register.html", {"message": "Username already taken."})
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "kanban/register.html")
    
def board_view(request, board_id):
    if not request.user.is_authenticated:
        return HttpResponseRedirect(reverse("login"))
    board = get_object_or_404(Board, pk=board_id)
    if request.user != board.owner and request.user not in board.collaborators.all():
         return HttpResponseRedirect(reverse("index"))
    return render(request, "kanban/board.html", {"board": board})

def api_board(request, board_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)
    
    board = get_object_or_404(Board, pk=board_id)
    
    if request.method == "POST":
        data = json.loads(request.body)
        title = data.get("title", "").strip()
        if title:
            column_count = Column.objects.filter(board=board).count()
            new_col = Column(board=board, title=title, order=column_count)
            new_col.save()
            return JsonResponse({"message": "Column created", "column": new_col.serialize()}, status=201)
        return JsonResponse({"error": "Title required"}, status=400)
    
    columns = Column.objects.filter(board=board).order_by('order')
    rows = Row.objects.filter(board=board).order_by('order')
    cards = Card.objects.filter(column__board=board)
    
    return JsonResponse({
        "columns": [col.serialize() for col in columns],
        "rows": [row.serialize() for row in rows],
        "cards": [card.serialize() for card in cards]
    })

# --- WORK CENTER (ROW) MANAGE ---
def api_create_row(request, board_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)
        
    board = get_object_or_404(Board, pk=board_id)
    
    if request.method == "POST":
        data = json.loads(request.body)
        title = data.get("title", "").strip()
        if title:
            row_count = Row.objects.filter(board=board).count()
            new_row = Row(board=board, title=title, order=row_count)
            new_row.save()
            return JsonResponse({"message": "Row created", "row": new_row.serialize()}, status=201)
        return JsonResponse({"error": "Title required"}, status=400)
    
    return JsonResponse({"error": "Invalid request method"}, status=405)


@csrf_exempt
def api_edit_row(request, row_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)
        
    if request.method == "PUT":
        try:
            data = json.loads(request.body)
            row = Row.objects.get(id=row_id)
            
            board = row.board
            if request.user != board.owner and request.user not in board.collaborators.all():
                return JsonResponse({"error": "Unauthorized"}, status=401)
            
            row.title = data.get("title", row.title)
            row.save()
            
            return JsonResponse({"status": "ok", "message": "Row updated successfully."})
        except Row.DoesNotExist:
            return JsonResponse({"error": "Row not found."}, status=404)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
            
    return JsonResponse({"error": "Method not allowed"}, status=405)
# -----------------------------------------------------------

def api_create_card(request, board_id):
    if request.method == "POST" and request.user.is_authenticated:
        board = get_object_or_404(Board, pk=board_id)
        if request.user != board.owner and request.user not in board.collaborators.all():
            return JsonResponse({"error": "Unauthorized"}, status=401)
            
        data = json.loads(request.body)
        column = get_object_or_404(Column, pk=data.get("column_id"), board=board)
        row = get_object_or_404(Row, pk=data.get("row_id"), board=board)
        
        try:
            card_count = Card.objects.filter(column=column).count()
            new_card = Card(
                column=column,
                row=row,
                order_number=data.get("order_number"),
                material_number=data.get("material_number"),
                description=data.get("description"),
                priority=data.get("priority", "MEDIUM"),
                deadline=data.get("deadline") if data.get("deadline") else None,
                barcode=data.get("barcode", ""),
                quantity=data.get("quantity", 1),
                order=card_count,
                created_by=request.user
            )
            new_card.save()
            return JsonResponse({"message": "Card created", "card": new_card.serialize()}, status=201)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=400)
            
    return JsonResponse({"error": "Invalid request"}, status=400)

def api_card_detail(request, card_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    card = get_object_or_404(Card, pk=card_id)
    board = card.column.board
    
    if request.user != board.owner and request.user not in board.collaborators.all():
        return JsonResponse({"error": "Unauthorized"}, status=401)

    if request.method == "GET":
        return JsonResponse(card.serialize())

    if request.method == "PUT":
        data = json.loads(request.body)
        card.order_number = data.get("order_number", card.order_number)
        card.material_number = data.get("material_number", card.material_number)
        card.description = data.get("description", card.description)
        card.priority = data.get("priority", card.priority)
        card.deadline = data.get("deadline") if data.get("deadline") else None
        card.barcode = data.get("barcode", card.barcode)
        card.quantity = data.get("quantity", card.quantity)
        card.save()
        return JsonResponse({"message": "Card updated"})

    if request.method == "DELETE":
        card.delete()
        return JsonResponse({"message": "Card deleted"})

    return JsonResponse({"error": "Method not allowed"}, status=405)


@csrf_exempt
def api_move_card(request, card_id):
    """
    Moves a card and records the action in the Activity Log.
    """
    if request.method == 'PUT':
        card = get_object_or_404(Card, pk=card_id)
        data = json.loads(request.body)
        
        # Store old location for the log message
        old_phase = card.column.title
        board = card.column.board
        
        # Update the card
        card.column_id = data.get('column_id')
        card.row_id = data.get('row_id')
        card.save()
        
        # Record the activity
        ActivityLog.objects.create(
            user=request.user,
            board=board,
            message=f"Order {card.order_number} moved from {old_phase} to {card.column.title}."
        )
        
        return JsonResponse({'status': 'ok'})

# --- BOARD DELETION ---
@csrf_exempt
def api_delete_board(request, board_id):
    """
    Securely delete a board after password verification.
    """
    if request.method == "POST" and request.user.is_authenticated:
        # Get board and check ownership
        board = get_object_or_404(Board, pk=board_id, owner=request.user)
        
        # Verify user password
        password_provided = request.POST.get("password")
        if request.user.check_password(password_provided):
            board.delete()
            return JsonResponse({"status": "ok", "message": "Board permanently deleted."})
        
        return JsonResponse({
            "status": "error", 
            "message": "Authentication failed. Incorrect password."
        }, status=403)

    return JsonResponse({"status": "error", "message": "Invalid request method."}, status=405)

# --- IMPORT LOGIC ---
def import_view(request):
    """
    Renders the import page with the list of available boards.
    """
    user_boards = Board.objects.filter(owner=request.user)
    
    return render(request, "kanban/import.html", {
        "user_boards": user_boards
    })

@csrf_exempt
@transaction.atomic
def api_import_cards(request, board_id):
    if request.method != 'POST' or not request.FILES.get('file'):
        return JsonResponse({'status': 'error', 'message': 'No file uploaded'}, status=400)

    board = get_object_or_404(Board, pk=board_id, owner=request.user)

    try:
        csv_file = request.FILES['file']
        raw_data = csv_file.read().decode('utf-8')
        dialect = ';' if ';' in raw_data.splitlines()[0] else ','
        reader = csv.DictReader(StringIO(raw_data), delimiter=dialect)

        count = 0
        for data in reader:
            # Clean keys and values
            clean_data = {k.strip(): v.strip() for k, v in data.items() if k}

            # 1. Row (Machine) logic
            r_title = clean_data.get('row_title', 'General Station')
            r_cap = clean_data.get('row_capacity', '1000')
            row_obj, _ = Row.objects.get_or_create(board=board, title=r_title)
            row_obj.capacity = int(r_cap) if r_cap.isdigit() else 1000
            row_obj.save()

            # 2. Column (Status/Phase) logic
            c_title = clean_data.get('column_title', 'Inbox') # Defaults to Inbox if missing
            col_obj, _ = Column.objects.get_or_create(board=board, title=c_title)

            # 3. Card creation
            Card.objects.create(
                row=row_obj,
                column=col_obj,
                order_number=clean_data.get('order_number', '00000000000'),
                material_number=clean_data.get('material_number', 'M00000000000'),
                description=clean_data.get('description', ''),
                priority=clean_data.get('priority', 'MEDIUM').upper(),
                quantity=int(clean_data.get('quantity', 1)) if clean_data.get('quantity', '').isdigit() else 1,
                deadline=clean_data.get('deadline') or None,
                created_by=request.user
            )
            count += 1

        # Record import activity
        ActivityLog.objects.create(
            user=request.user,
            board=board,
            message=f"Batch Import: Successfully injected {count} new cards from CSV."
        )

        return JsonResponse({'status': 'ok', 'count': count})

    except Exception as e:
        print(f"DEBUG: {str(e)}")
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    
def dashboard_view(request, board_id):
    board = get_object_or_404(Board, pk=board_id, owner=request.user)
    today = timezone.now().date()
    next_week = today + timedelta(days=7)

    # Fetch active (non-finished) cards
    # Exclude the 'Finished' column from the statistics
    active_cards = Card.objects.filter(row__board=board).exclude(column__title__icontains='Finished')
    total_active_count = active_cards.count()

    # 1. KPI STATISTICS
    late_cards_qs = active_cards.filter(deadline__lt=today).order_by('deadline')
    late_count = late_cards_qs.count()
    
    today_count = active_cards.filter(deadline=today).count()
    upcoming_count = active_cards.filter(deadline__range=[today + timedelta(days=1), next_week]).count()
    
    # Calculate efficiency
    efficiency = round(((total_active_count - late_count) / total_active_count * 100), 1) if total_active_count > 0 else 100

    stats = {
        'late_count': late_count,
        'today_count': today_count,
        'upcoming_count': upcoming_count,
        'total': total_active_count,
        'efficiency': efficiency
    }

    # 2. MACHINE LOAD (for progress bars)
    machine_load = []
    rows = Row.objects.filter(board=board).annotate(
        current_qty=Sum('cards__quantity')
    )
    for row in rows:
        qty = row.current_qty or 0
        cap = row.capacity or 1
        machine_load.append({
            'title': row.title,
            'qty': qty,
            'capacity': cap,
            'percent': min(round((qty / cap) * 100), 200) # Limit visual bar to 200%
        })

    # 3. CHART DATA (JSON format for Chart.js)
    workload_data = list(rows.values('title', 'current_qty'))
    
    priority_data = list(Card.objects.filter(row__board=board).values('priority').annotate(
        count=Count('id')
    ))

    # 4. LOGS & TABLES
    logs = ActivityLog.objects.filter(board=board).order_by('-timestamp')[:10]

    context = {
        'board': board,
        'stats': stats,
        'late_orders': late_cards_qs[:8], # For the table
        'machine_load': machine_load,     # For the progress bars
        'workload_json': workload_data,   # For the chart
        'priority_json': priority_data,   # For the chart
        'logs': logs
    }
    return render(request, 'kanban/dashboard.html', context)

def download_sample_csv(request):
    """
    Generates a sample CSV template for the user.
    """
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="nexus_template.csv"'

    writer = csv.writer(response)
    # The exact headers your system expects
    writer.writerow(['order_number', 'material_number', 'description', 'priority', 'quantity', 'deadline', 'row_title', 'row_capacity', 'column_title'])
    
    # One example row to show the data format
    writer.writerow(['20260000001', 'M10000000001', 'Sample Part Machining', 'HIGH', '100', '2026-03-25', 'CNC-01', '500', 'Inbox'])

    return response