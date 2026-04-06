import uvicorn
import os
import sys

if __name__ == "__main__":
    # Add the current directory to sys.path to resolve any ModuleNotFoundError
    current_dir = os.path.dirname(os.path.abspath(__file__))
    if current_dir not in sys.path:
        sys.path.append(current_dir)
        
    print(f"Starting server from: {current_dir}")
    print("Web interface available at: http://127.0.0.1:8000/docs")
    
    # Run uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
