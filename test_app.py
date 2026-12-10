from backend.main import create_app
app = create_app()
print("App created successfully")
print(f"Routes: {len(app.routes)}")
for route in app.routes[:5]:
    print(f"  {route.path}")