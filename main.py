from fastapi import FastAPI
import os
import socket
import datetime

app = FastAPI(title="Cross-Cloud App", description="API showing current cloud environment")

@app.get("/")
def read_root():
    # Detect environment based on available typical metadata variables
    cloud_provider = os.getenv("CLOUD_PROVIDER", "Local/Unknown")
    hostname = socket.gethostname()
    
    return {
        "status": "active",
        "cloud_provider": cloud_provider,
        "hostname": hostname,
        "timestamp": datetime.datetime.utcnow().isoformat(),
        "message": "Serving traffic successfully"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}
