from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import psycopg2.pool
from contextlib import contextmanager
import os

# Pydantic models
class ComponentTypeCreate(BaseModel):
    type_name: str
    description: Optional[str] = None

class ComponentTypeResponse(BaseModel):
    id: int
    type_name: str
    description: Optional[str] = None

class FailureModeCreate(BaseModel):
    component_type_id: int
    failure_mode_name: str
    description: Optional[str] = None

class FailureModeResponse(BaseModel):
    id: int
    component_type_id: int
    failure_mode_name: str
    description: Optional[str] = None

class CauseCreate(BaseModel):
    failure_mode_id: int
    cause: str

class CauseResponse(BaseModel):
    id: int
    failure_mode_id: int
    cause: str

class FailureModeWithCauses(BaseModel):
    id: int
    component_type_id: int
    failure_mode_name: str
    description: Optional[str] = None
    causes: List[CauseResponse]

class ComponentWithFailureModes(BaseModel):
    id: int
    type_name: str
    description: Optional[str] = None
    failure_modes: List[FailureModeWithCauses]

# Database configuration - use environment variables first, fallback to hardcoded
DB_CONFIG = {
    'host': os.environ.get('PGHOST', 'postgres.railway.internal'),
    'port': int(os.environ.get('PGPORT', 5432)),
    'database': os.environ.get('PGDATABASE', 'railway'),
    'user': os.environ.get('PGUSER', 'postgres'),
    'password': os.environ.get('PGPASSWORD', 'fLQdsNJubSHoQYLqwioeRJbVPkckdouU')
}

# DB_CONFIG = {
#     'host': 'localhost',
#     'port': 5432,
#     'database': 'fmea_too_db',
#     'user': 'postgres',
#     'password': 'password'
# }

# Initialize connection pool as None
connection_pool = None

def initialize_db_pool():
    global connection_pool
    try:
        connection_pool = psycopg2.pool.SimpleConnectionPool(
            1, 20,
            **DB_CONFIG
        )
        print("Database connection pool initialized successfully")
    except Exception as e:
        print(f"Failed to initialize database connection pool: {e}")
        connection_pool = None

@contextmanager
def get_db_connection():
    if connection_pool is None:
        initialize_db_pool()
    
    if connection_pool is None:
        raise HTTPException(status_code=500, detail="Database connection pool not available")
    
    connection = connection_pool.getconn()
    try:
        yield connection
    finally:
        connection_pool.putconn(connection)

@contextmanager
def get_db_cursor(commit=False):
    with get_db_connection() as connection:
        cursor = connection.cursor(cursor_factory=RealDictCursor)
        try:
            yield cursor
            if commit:
                connection.commit()
        except Exception as e:
            connection.rollback()
            raise e
        finally:
            cursor.close()

# FastAPI app
app = FastAPI(title="FMEA Tool API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # Local development
        "http://localhost:5173",  # Vite dev server
        "https://components-fm-db-admin.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database pool on startup
@app.on_event("startup")
async def startup_event():
    initialize_db_pool()

# Component Types endpoints
@app.get("/api/component-types", response_model=List[ComponentTypeResponse])
async def get_component_types():
    with get_db_cursor() as cursor:
        cursor.execute("SELECT id, type_name, description FROM component_types ORDER BY id")
        return cursor.fetchall()

@app.post("/api/component-types", response_model=ComponentTypeResponse)
async def create_component_type(component_type: ComponentTypeCreate):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            "INSERT INTO component_types (type_name, description) VALUES (%s, %s) RETURNING id, type_name, description",
            (component_type.type_name, component_type.description)
        )
        return cursor.fetchone()

@app.put("/api/component-types/{component_type_id}", response_model=ComponentTypeResponse)
async def update_component_type(component_type_id: int, component_type: ComponentTypeCreate):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE component_types SET type_name = %s, description = %s WHERE id = %s RETURNING id, type_name, description",
            (component_type.type_name, component_type.description, component_type_id)
        )
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Component type not found")
        return result

@app.delete("/api/component-types/{component_type_id}")
async def delete_component_type(component_type_id: int):
    with get_db_cursor(commit=True) as cursor:
        # Delete failure modes first (CASCADE should handle this, but being explicit)
        cursor.execute("DELETE FROM failure_modes WHERE component_type_id = %s", (component_type_id,))
        
        # Delete component type
        cursor.execute("DELETE FROM component_types WHERE id = %s RETURNING id", (component_type_id,))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Component type not found")
        return {"message": "Component type deleted successfully"}

# Failure Modes endpoints
@app.get("/api/failure-modes", response_model=List[FailureModeResponse])
async def get_failure_modes():
    with get_db_cursor() as cursor:
        cursor.execute("SELECT id, component_type_id, failure_mode_name, description FROM failure_modes ORDER BY id")
        return cursor.fetchall()

@app.post("/api/failure-modes", response_model=FailureModeResponse)
async def create_failure_mode(failure_mode: FailureModeCreate):
    with get_db_cursor(commit=True) as cursor:
        # Check if component type exists
        cursor.execute("SELECT id FROM component_types WHERE id = %s", (failure_mode.component_type_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Component type not found")
        
        cursor.execute(
            "INSERT INTO failure_modes (component_type_id, failure_mode_name, description) VALUES (%s, %s, %s) RETURNING id, component_type_id, failure_mode_name, description",
            (failure_mode.component_type_id, failure_mode.failure_mode_name, failure_mode.description)
        )
        return cursor.fetchone()

@app.put("/api/failure-modes/{failure_mode_id}", response_model=FailureModeResponse)
async def update_failure_mode(failure_mode_id: int, failure_mode: FailureModeCreate):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE failure_modes SET component_type_id = %s, failure_mode_name = %s, description = %s WHERE id = %s RETURNING id, component_type_id, failure_mode_name, description",
            (failure_mode.component_type_id, failure_mode.failure_mode_name, failure_mode.description, failure_mode_id)
        )
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Failure mode not found")
        return result

@app.delete("/api/failure-modes/{failure_mode_id}")
async def delete_failure_mode(failure_mode_id: int):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM failure_modes WHERE id = %s RETURNING id", (failure_mode_id,))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Failure mode not found")
        return {"message": "Failure mode deleted successfully"}

# Cause endpoints
@app.get("/api/causes", response_model=List[CauseResponse])
async def get_causes():
    with get_db_cursor() as cursor:
        cursor.execute("SELECT id, failure_mode_id, cause FROM causes ORDER BY id")
        return cursor.fetchall()

@app.get("/api/causes/{failure_mode_id}", response_model=List[CauseResponse])
async def get_causes_by_failure_mode(failure_mode_id: int):
    with get_db_cursor() as cursor:
        cursor.execute("SELECT id, failure_mode_id, cause FROM causes WHERE failure_mode_id = %s ORDER BY id", (failure_mode_id,))
        return cursor.fetchall()

@app.post("/api/causes", response_model=CauseResponse)
async def create_cause(cause: CauseCreate):
    with get_db_cursor(commit=True) as cursor:
        # Check if failure mode exists
        cursor.execute("SELECT id FROM failure_modes WHERE id = %s", (cause.failure_mode_id,))
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Failure mode not found")
        
        cursor.execute(
            "INSERT INTO causes (failure_mode_id, cause) VALUES (%s, %s) RETURNING id, failure_mode_id, cause",
            (cause.failure_mode_id, cause.cause)
        )
        return cursor.fetchone()

@app.put("/api/causes/{cause_id}", response_model=CauseResponse)
async def update_cause(cause_id: int, cause: CauseCreate):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute(
            "UPDATE causes SET failure_mode_id = %s, cause = %s WHERE id = %s RETURNING id, failure_mode_id, cause",
            (cause.failure_mode_id, cause.cause, cause_id)
        )
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Cause not found")
        return result

@app.delete("/api/causes/{cause_id}")
async def delete_cause(cause_id: int):
    with get_db_cursor(commit=True) as cursor:
        cursor.execute("DELETE FROM causes WHERE id = %s RETURNING id", (cause_id,))
        result = cursor.fetchone()
        if not result:
            raise HTTPException(status_code=404, detail="Cause not found")
        return {"message": "Cause deleted successfully"}

# Combined endpoint for dashboard view
@app.get("/api/dashboard", response_model=List[ComponentWithFailureModes])
async def get_dashboard():
    with get_db_cursor() as cursor:
        # Get all component types
        cursor.execute("SELECT id, type_name, description FROM component_types ORDER BY type_name")
        component_types = cursor.fetchall()
        
        result = []
        for component_type in component_types:
            # Handle both tuple and dict responses
            if isinstance(component_type, dict):
                component_id = component_type['id']
                component_name = component_type['type_name']
                component_desc = component_type['description']
            else:
                component_id = component_type[0]
                component_name = component_type[1]
                component_desc = component_type[2]
            
            # Get failure modes for this component type
            cursor.execute(
                "SELECT id, component_type_id, failure_mode_name, description FROM failure_modes WHERE component_type_id = %s ORDER BY failure_mode_name",
                (component_id,)
            )
            failure_modes = cursor.fetchall()
            
            failure_modes_with_causes = []
            for failure_mode in failure_modes:
                # Handle both tuple and dict responses
                if isinstance(failure_mode, dict):
                    failure_mode_id = failure_mode['id']
                    failure_mode_component_id = failure_mode['component_type_id']
                    failure_mode_name = failure_mode['failure_mode_name']
                    failure_mode_desc = failure_mode['description']
                else:
                    failure_mode_id = failure_mode[0]
                    failure_mode_component_id = failure_mode[1]
                    failure_mode_name = failure_mode[2]
                    failure_mode_desc = failure_mode[3]
                
                # Get causes for this failure mode
                cursor.execute(
                    "SELECT id, failure_mode_id, cause FROM causes WHERE failure_mode_id = %s ORDER BY id",
                    (failure_mode_id,)
                )
                causes = cursor.fetchall()
                
                # Convert causes to proper format
                causes_list = []
                for cause in causes:
                    if isinstance(cause, dict):
                        causes_list.append({
                            "id": cause['id'],
                            "failure_mode_id": cause['failure_mode_id'],
                            "cause": cause['cause']
                        })
                    else:
                        causes_list.append({
                            "id": cause[0],
                            "failure_mode_id": cause[1],
                            "cause": cause[2]
                        })
                
                failure_modes_with_causes.append({
                    "id": failure_mode_id,
                    "component_type_id": failure_mode_component_id,
                    "failure_mode_name": failure_mode_name,
                    "description": failure_mode_desc,
                    "causes": causes_list
                })
            
            result.append({
                "id": component_id,
                "type_name": component_name,
                "description": component_desc,
                "failure_modes": failure_modes_with_causes
            })
        
        return result

# Health check
@app.get("/api/health")
async def health_check():
    try:
        with get_db_cursor() as cursor:
            cursor.execute("SELECT 1")
            return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "error": str(e)}

# Root endpoint
@app.get("/")
async def root():
    return {"message": "FMEA Tool API is running", "docs": "/docs"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)