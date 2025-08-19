import sys
from pathlib import Path

from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from bath_api_client import get_client


def index(request):
    client = get_client()
    current_data = client.get_status()

    if current_data:
        current_state = current_data.get("state", "Empty")
        recent_logs = client.get_logs(20) or []
    else:
        # サーバー接続失敗時のフォールバック
        current_state = "Empty"
        recent_logs = []

    context = {
        "current_state": current_state,
        "state_display": current_data.get(
            "state_display", client.get_state_display(current_state)
        )
        if current_data
        else client.get_state_display(current_state),
        "state_message": current_data.get(
            "state_message", client.get_state_message(current_state)
        )
        if current_data
        else client.get_state_message(current_state),
        "updated_at": current_data.get("updated_at", "") if current_data else "",
        "recent_logs": recent_logs,
        "can_start_filling": current_data.get(
            "can_start_filling", current_state == "Empty"
        )
        if current_data
        else (current_state == "Empty"),
        "can_drain": current_data.get("can_drain", current_state == "Ready")
        if current_data
        else (current_state == "Ready"),
        "server_connected": current_data is not None,
    }

    return render(request, "bath/index.html", context)


def status_api(request):
    client = get_client()
    current_data = client.get_status()

    if current_data:
        return JsonResponse(current_data)
    else:
        # サーバー接続失敗時のフォールバック
        return JsonResponse(
            {
                "state": "Empty",
                "state_display": "空",
                "state_message": "Simulatorサーバーに接続できません",
                "updated_at": "",
                "can_start_filling": False,
                "can_drain": False,
                "server_connected": False,
            }
        )


@csrf_exempt
@require_POST
def start_filling(request):
    client = get_client()

    if client.send_command("start_filling"):
        return JsonResponse({"success": True, "message": "給湯を開始しました"})
    else:
        return JsonResponse({"success": False, "message": "給湯できない状態です"})


@csrf_exempt
@require_POST
def start_draining(request):
    client = get_client()

    if client.send_command("start_draining"):
        return JsonResponse({"success": True, "message": "排水を開始しました"})
    else:
        return JsonResponse({"success": False, "message": "排水できない状態です"})


def logs_api(request):
    """状態変化履歴APIエンドポイント"""
    client = get_client()
    logs = client.get_logs(20) or []
    return JsonResponse({"logs": logs})
