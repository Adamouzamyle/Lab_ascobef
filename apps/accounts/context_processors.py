def modules_menu(request):
    if request.user.is_authenticated:
        return {"user_modules": request.user.allowed_modules()}
    return {}