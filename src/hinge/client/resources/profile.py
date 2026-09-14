"""Self-profile, preferences, photos, and public profile lookup resource."""

from typing import Any

from hinge.client.resources._base import BaseResource
from hinge.models import (
    AnswerContentPayload,
    Preferences,
    ProfileContent,
    SelfContentResponse,
    SelfProfileResponse,
    UserProfile,
    UserProfileV2,
)


class ProfileResource(BaseResource):
    """The authenticated user's profile plus public profile lookups."""

    async def me(self) -> SelfProfileResponse:
        """Fetch the authenticated user's own profile data."""
        response = await self._client.client.get(
            "/user/v3",
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return SelfProfileResponse.model_validate(response.json())

    async def my_content(self) -> SelfContentResponse:
        """Fetch the authenticated user's own content (GET /content/v2).

        Reverted from POST back to GET: verified against the official
        client's current network layer that this specific bare endpoint
        (not the ``/public`` ones) is still ``GET`` - this module's
        ``CLAUDE.md`` table entry for it doesn't match the real behavior.
        """
        response = await self._client.client.get(
            "/content/v2",
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return SelfContentResponse.model_validate(response.json())

    async def state(self) -> dict[str, Any]:
        """Fetch profile completion state (GET /profilestate/profile)."""
        response = await self._client.client.get(
            "/profilestate/profile",
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return response.json()

    async def basics_missing(self) -> dict[str, Any]:
        """Fetch missing profile basics (GET /profilestate/basics/missing)."""
        response = await self._client.client.get(
            "/profilestate/basics/missing",
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return response.json()

    async def preferences(self) -> Preferences:
        """Fetch the authenticated user's preferences."""
        response = await self._client.client.get(
            "/preference/v2/selected",
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return Preferences.model_validate(response.json())

    async def update_preferences(self, payload: Preferences) -> dict[str, Any]:
        """Update the authenticated user's preferences."""
        _payload = [payload.model_dump(by_alias=True, exclude_none=True)]
        response = await self._client.client.patch(
            "/preference/v2/selected",
            json=_payload,
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return response.json()

    async def update(
        self,
        profile_updates: dict[str, Any],
    ) -> dict[str, Any]:
        """Update the authenticated user's profile."""
        payload = [{"profile": profile_updates}]
        response = await self._client.client.patch(
            "/user/v2",
            json=payload,
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return response.json()

    async def update_answers(
        self,
        answers: list[AnswerContentPayload],
    ) -> dict[str, Any]:
        """Update the authenticated user's prompt answers."""
        payload = [
            answer.model_dump(by_alias=True, exclude_none=True) for answer in answers
        ]
        response = await self._client.client.put(
            "/content/v1/answers",
            json=payload,
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return response.json()

    async def put_photos(
        self,
        photos: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Replace all photos (PUT /content/v1/photos).

        The upstream API is full-replacement: the ordered list you send
        becomes the new photo set. Omit a photo to delete it, reorder
        the list to reorder photos.
        """
        response = await self._client.client.put(
            "/content/v1/photos",
            json={"photos": photos},
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return response.json()

    async def cdn_token(
        self,
        tags: str = "",
        folder: str = "",
    ) -> dict[str, Any]:
        """Get a Cloudinary upload token (POST /cdn/token)."""
        response = await self._client.client.post(
            "/cdn/token",
            json={"params": {"tags": tags, "phash": "true", "folder": folder}},
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return response.json()

    async def get(
        self,
        user_ids: list[str],
        *,
        view_token: str | None = None,
        location: str | None = None,
    ) -> list[UserProfile]:
        """Fetch public profile data for a list of user IDs (v3, demographics only).

        POST, not GET - confirmed live that GET now returns 405 with an
        ``Allow: POST`` header. Body confirmed against the official
        client's own request-building code: ``{"ids": [...], "viewToken":
        ...}`` (ground truth for the wire format, not inferred from
        property names).

        This endpoint also takes a ``location`` query parameter in the
        official client, whose expected value/format could not be
        determined from static analysis - no accessible call site shows
        what's passed. Passing ``location=None`` (the default) omits it
        entirely, which most likely still 412s until that value is found.
        """
        params = {"location": location} if location is not None else None
        response = await self._client.client.post(
            "/user/v3/public",
            params=params,
            json={"ids": user_ids, "viewToken": view_token},
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return [UserProfile.model_validate(user) for user in response.json()]

    async def get_v2(self, user_ids: list[str]) -> list[UserProfileV2]:
        """Fetch profile + content in one call (v2, no pHash/waveform/poll).

        Confirmed dead, not just 404-on-GET: the official client's
        current network layer doesn't reference ``/user/v2/public``
        anywhere at all - it no longer calls this endpoint under any
        method/body, superseded by ``get()`` (``/user/v3/public``). No
        POST body fix is possible here; this always 404s regardless.
        """
        response = await self._client.client.post(
            "/user/v2/public",
            json={"ids": user_ids},
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return [UserProfileV2.model_validate(user) for user in response.json()]

    async def content(
        self, user_ids: list[str], *, view_token: str | None = None
    ) -> list[ProfileContent]:
        """Fetch content (photos, prompts) for a list of user IDs.

        POST, not GET - see ``get()``'s docstring for the shared
        method-fix evidence. Body confirmed against the official client's
        own request-building code: ``{"ids": [...], "viewToken": ...}``
        (same two keys, ground truth). Unlike ``get()``, this endpoint
        takes no extra query parameter in the official client - this one
        should be a complete fix.
        """
        response = await self._client.client.post(
            "/content/v2/public",
            json={"ids": user_ids, "viewToken": view_token},
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        data = response.json()
        if not data:
            return []
        return [ProfileContent.model_validate(c) for c in data]

    async def traits(self) -> dict[str, Any]:
        """Fetch user traits (GET /user/v2/traits)."""
        response = await self._client.client.get(
            "/user/v2/traits",
            headers=self._client._get_default_headers(),
        )
        response.raise_for_status()
        return response.json()
