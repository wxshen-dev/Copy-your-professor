"""Graph transport routes."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.persistence.database import get_db
from app.contracts.graph import GroupInput, GroupPatch, RelationInput, RelationPatch, RouteInput, RoutePatch
from app.services import graph as use_case

router = APIRouter(prefix="/courses/{course_id}")


@router.get("/graph")
def get_graph(course_id: int, weeks: bool = False, limit: int = Query(250, ge=1, le=250), db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.get_graph(course_id, limit, db, weeks)


@router.post("/groups", status_code=201)
def create_group(course_id: int, payload: GroupInput, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.create_group(course_id, payload, db)


@router.patch("/groups/{group_id}")
def update_group(course_id: int, group_id: int, payload: GroupPatch, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.update_group(course_id, group_id, payload, db)


@router.post("/relations", status_code=201)
def create_relation(course_id: int, payload: RelationInput, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.create_relation(course_id, payload, db)


@router.patch("/relations/{relation_id}")
def update_relation(course_id: int, relation_id: int, payload: RelationPatch, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.update_relation(course_id, relation_id, payload, db)


@router.delete("/relations/{relation_id}", status_code=204)
def delete_relation(course_id: int, relation_id: int, db: Session = Depends(get_db)) -> None:
    return use_case.delete_relation(course_id, relation_id, db)


@router.post("/routes", status_code=201)
def create_route(course_id: int, payload: RouteInput, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.create_route(course_id, payload, db)


@router.patch("/routes/{route_id}")
def update_route(course_id: int, route_id: int, payload: RoutePatch, db: Session = Depends(get_db)) -> dict[str, object]:
    return use_case.update_route(course_id, route_id, payload, db)


@router.delete("/routes/{route_id}", status_code=204)
def delete_route(course_id: int, route_id: int, db: Session = Depends(get_db)) -> None:
    return use_case.delete_route(course_id, route_id, db)
