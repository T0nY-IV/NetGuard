def android_permission_names() -> tuple:
    return (
        "android.permission.ACCESS_NETWORK_STATE",
        "android.permission.ACCESS_WIFI_STATE",
        "android.permission.ACCESS_FINE_LOCATION",
        "android.permission.NEARBY_WIFI_DEVICES",
    )


def request_android_network_permissions() -> bool:
    try:
        from android.permissions import Permission, request_permissions

        request_permissions([
            Permission.ACCESS_FINE_LOCATION,
            Permission.NEARBY_WIFI_DEVICES,
        ])
        return True
    except Exception:
        return False


def request_android_notification_permission() -> bool:
    try:
        from android.permissions import Permission, check_permission, request_permissions
        if hasattr(Permission, "POST_NOTIFICATIONS"):
            if check_permission(Permission.POST_NOTIFICATIONS):
                return True
            request_permissions([Permission.POST_NOTIFICATIONS])
            return True
        return True
    except Exception:
        return False
