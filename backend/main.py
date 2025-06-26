from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
from psycopg2.extras import RealDictCursor
import psycopg2.pool
from contextlib import contextmanager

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

class ComponentWithFailureModes(BaseModel):
    id: int
    type_name: str
    description: Optional[str] = None
    failure_modes: List[FailureModeResponse]

# Database configuration - hardcoded as requested
DB_CONFIG = {
    'host': 'postgres.railway.internal',
    'port': 5432,
    'database': 'railway',
    'user': 'postgres',
    'password': 'fLQdsNJubSHoQYLqwioeRJbVPkckdouU'
}
# Create connection pool
connection_pool = psycopg2.pool.SimpleConnectionPool(
    1, 20,
    **DB_CONFIG
)

@contextmanager
def get_db_connection():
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
    allow_origins=["https://components-fm-db-admin.vercel.app/", "http://localhost:3000"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

# Combined endpoint for dashboard view
@app.get("/api/dashboard", response_model=List[ComponentWithFailureModes])
async def get_dashboard_data():
    with get_db_cursor() as cursor:
        # Get all component types
        cursor.execute("SELECT id, type_name, description FROM component_types ORDER BY id")
        component_types = cursor.fetchall()
        
        result = []
        for component_type in component_types:
            # Get failure modes for this component type
            cursor.execute(
                "SELECT id, component_type_id, failure_mode_name, description FROM failure_modes WHERE component_type_id = %s ORDER BY id",
                (component_type['id'],)
            )
            failure_modes = cursor.fetchall()
            
            result.append({
                "id": component_type['id'],
                "type_name": component_type['type_name'],
                "description": component_type['description'],
                "failure_modes": failure_modes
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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)