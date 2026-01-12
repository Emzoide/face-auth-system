from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from api.services.db_service import get_db
from api.services.auth_service import (
    verify_password,
    create_access_token,
    create_refresh_token,
    get_current_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)
from api.models.db_models import Usuario

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/login")
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    try:
        print(f"Login attempt for: {form_data.username}")
        user = db.query(Usuario).filter(Usuario.username == form_data.username).first()
        print(f"User found: {user}")
        if not user or not verify_password(form_data.password, user.password_hash):
            print("Invalid credentials")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.activo:
            print("User inactive")
            raise HTTPException(status_code=400, detail="Inactive user")
            
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.username, "rol": user.rol, "centro_id": user.centro_id},
            expires_delta=access_token_expires
        )
        print("Token created successfully")
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "username": user.username,
                "rol": user.rol,
                "centro_id": user.centro_id
            }
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"LOGIN ERROR: {e}")
        raise e

@router.get("/me")
def read_users_me(current_user: Usuario = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "nombre_completo": current_user.nombre_completo,
        "rol": current_user.rol,
        "centro_id": current_user.centro_id
    }
