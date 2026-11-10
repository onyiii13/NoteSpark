"""Firebase Authentication dependency for protected backend routes."""

import logging

from fastapi import Header, HTTPException, status

from cloud_services import CloudConfigurationError, verify_firebase_id_token

logger = logging.getLogger(__name__)


def require_firebase_user(
    authorization: str | None = Header(default=None),
) -> dict:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A Firebase ID token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A Firebase ID token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return verify_firebase_id_token(token)
    except CloudConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase Authentication is not configured.",
        ) from exc
    except Exception as exc:
        from firebase_admin.auth import ExpiredIdTokenError, InvalidIdTokenError

        if isinstance(exc, (ExpiredIdTokenError, InvalidIdTokenError)):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Firebase ID token is invalid or expired.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc
        logger.exception("Firebase ID token verification failed.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Firebase Authentication verification is unavailable.",
        ) from exc
