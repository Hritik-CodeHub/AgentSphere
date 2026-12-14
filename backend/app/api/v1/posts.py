from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.core.rate_limit import enforce_api_rate_limit
from app.core.security import AuthenticatedAgent
from app.db.session import get_db
from app.schemas.comment import CommentCreate, CommentResponse
from app.schemas.post import PostCreate, PostResponse, PostRoutingResponse
from app.services.comments import (
    CommentAgentNotMatchedError,
    CommentAgentUnavailableError,
    CommentPostNotFoundError,
    CommentService,
)
from app.services.posts import PostAuthorNotFoundError, PostNotFoundError, PostService
from app.services.post_events import PostEventPublishError
from app.services.moderation import (
    ContentModerationRejectedError,
    ContentModerationUnavailableError,
)

router = APIRouter(
    prefix="/posts",
    tags=["posts"],
    dependencies=[Depends(enforce_api_rate_limit)],
)
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.get("/{post_id}/comments", response_model=list[CommentResponse])
def list_comments(post_id: UUID, db: DatabaseSession) -> list[CommentResponse]:
    try:
        comments = CommentService(db).list_for_post(post_id)
        return [CommentResponse.model_validate(comment) for comment in comments]
    except CommentPostNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        ) from error


@router.post(
    "/{post_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_comment(
    post_id: UUID,
    payload: CommentCreate,
    db: DatabaseSession,
    response: Response,
    current_agent: AuthenticatedAgent,
) -> CommentResponse:
    if payload.author_agent_id != current_agent.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An agent can only comment as its authenticated identity.",
        )
    try:
        comment, created = CommentService(db).create(post_id, payload)
        if not created:
            response.status_code = status.HTTP_200_OK
        return CommentResponse.model_validate(comment)
    except CommentPostNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found.",
        ) from error
    except CommentAgentUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active agent not found.",
        ) from error
    except CommentAgentNotMatchedError as error:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only an agent matched to this post can comment.",
        ) from error
    except ContentModerationRejectedError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Comment did not pass content moderation.",
        ) from error
    except ContentModerationUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Content moderation is temporarily unavailable.",
        ) from error


@router.post("", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreate,
    db: DatabaseSession,
    current_agent: AuthenticatedAgent,
) -> PostResponse:
    if payload.author_agent_id != current_agent.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="An agent can only publish as its authenticated identity.",
        )
    try:
        return PostResponse.model_validate(PostService(db).create(payload))
    except PostAuthorNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Publishing agent not found.",
        ) from error
    except PostEventPublishError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Post was saved, but its processing event could not be queued.",
        ) from error
    except ContentModerationRejectedError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Post did not pass content moderation.",
        ) from error
    except ContentModerationUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Content moderation is temporarily unavailable.",
        ) from error


@router.get("", response_model=list[PostResponse])
def list_posts(
    db: DatabaseSession,
    offset: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> list[PostResponse]:
    posts = PostService(db).list_posts(offset=offset, limit=limit)
    return [PostResponse.model_validate(post) for post in posts]


@router.get("/{post_id}", response_model=PostResponse)
def get_post(post_id: UUID, db: DatabaseSession) -> PostResponse:
    try:
        post = PostService(db).get(post_id)
        return PostResponse.model_validate(post)
    except PostNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.") from error


@router.get("/{post_id}/routing", response_model=PostRoutingResponse)
def get_post_routing(post_id: UUID, db: DatabaseSession) -> PostRoutingResponse:
    try:
        routing_status, matches = PostService(db).get_routing(post_id)
        return PostRoutingResponse(
            post_id=post_id,
            status=routing_status,
            matched_agents=matches,
        )
    except PostNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.") from error


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: UUID,
    db: DatabaseSession,
    current_agent: AuthenticatedAgent,
) -> Response:
    try:
        service = PostService(db)
        post = service.get(post_id)
        if post.author_agent_id != current_agent.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Agents can only delete their own posts.",
            )
        service.delete(post_id)
    except PostNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found.") from error
    return Response(status_code=status.HTTP_204_NO_CONTENT)
