from datetime import datetime, timezone
from app import create_app

app = create_app()

@app.context_processor
def inject_globals():
    return {"now": datetime.now(timezone.utc), "enumerate": enumerate, "float": float}

if __name__ == "__main__":
    app.run(debug=True, port=5000)
