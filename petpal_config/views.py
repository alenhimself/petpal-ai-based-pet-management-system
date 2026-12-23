from django.shortcuts import render


def home(request):
    """Public landing page for Petpal."""
    return render(request, 'home.html')
