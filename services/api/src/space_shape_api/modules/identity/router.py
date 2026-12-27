import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from space_shape_api.db import get_session
from space_shape_api.errors import AppError
from space_shape_api.modules.identity.deps import current_profile
from space_shape_api.modules.identity.models import Organization, OrgMember, Profile
from space_shape_api.modules.identity.schemas import (
    OrganizationCreate,
    OrganizationOut,
    ProfileOut,
    ProfileUpdate,
)
from space_shape_api.modules.reference.models import Market
from space_shape_api.slugs import slugify

router = APIRouter(tags=["identity"])


@router.get("/me", response_model=ProfileOut)
async def get_me(profile: Profile = Depends(current_profile)) -> Profile:
    return profile


@router.patch("/me", response_model=ProfileOut)
async def update_me(
    data: ProfileUpdate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Profile:
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(profile, field, value)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise AppError(409, "username_taken", "That username is already taken.") from None
    return profile


@router.post("/organizations", response_model=OrganizationOut, status_code=201)
async def create_organization(
    data: OrganizationCreate,
    profile: Profile = Depends(current_profile),
    session: AsyncSession = Depends(get_session),
) -> Organization:
    country = data.country_code.upper() if data.country_code else None
    if country and await session.get(Market, country) is None:
        raise AppError(422, "unknown_market", "That country is not a supported market.")
    org_id = uuid.uuid4()
    org = Organization(
        id=org_id,
        kind=data.kind,
        name=data.name,
        slug=f"{slugify(data.name, 'org')}-{org_id.hex[:8]}",
        country_code=country,
        created_by=profile.id,
    )  # verification_status is server-controlled: new organizations are always unverified
    session.add(org)
    await session.flush()
    session.add(OrgMember(org_id=org.id, user_id=profile.id, role="owner"))
    await session.commit()
    await session.refresh(org)
    return org


@router.get("/organizations/{org_id}", response_model=OrganizationOut)
async def get_organization(
    org_id: uuid.UUID, session: AsyncSession = Depends(get_session)
) -> Organization:
    org = await session.scalar(select(Organization).where(Organization.id == org_id))
    if org is None:
        raise AppError(404, "organization_not_found", "Organization not found.")
    return org
