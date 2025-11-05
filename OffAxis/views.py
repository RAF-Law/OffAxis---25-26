from django.shortcuts import HttpResponse

def home(request):
    """GET / - Public home page placeholder. Swap to render ('home.html')."""
    return HttpResponse("Home")

def gigs(request):
    """GET /gigs/ - Events listing placeholder."""
    return HttpResponse("Gigs / Events")
    
def artists(request):
    """GET /artists/ - Artists directory placeholder."""
    return HttpResponse("Artists Directory")
    
def venues(request):
    """GET /venues/ - Venue Directory placeholder."""
    return HttpResponse("Venues Directory")

def about(request):
    """GET /about/ - About page placeholder."""
    return HttpResponse("About Off-Axis")

def contact(request):
    """GET /contact/ - Contact page placeholder."""
    return HttpResponse("Contact Page")

def signup(request):
    """GET /signup/ - Registration entry point."""
    return HttpResponse("Sign-Up Page")

def login_view(request):
    """GET /login/ - Login entry point."""
    return HttpResponse("Login Page")

def dashboard(request):
    """GET /dashboard/ - Post authorisation dashboard."""
    return HttpResponse("Dashboard")
