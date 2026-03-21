from __future__ import annotations

from datetime import datetime
from typing import Any

import httpx


class MarzbanClientError(Exception):
    pass


class MarzbanClient:
    """
    Клиент опирается на актуальный Marzban REST API:
    /api/admin/token, /api/user, /api/user/{username}.
    Если в вашей сборке API отличается, поправьте endpoints ниже.
    """

    def __init__(self, base_url: str, username: str, password: str, inbound_tag: str = ''):
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.password = password
        self.inbound_tag = inbound_tag

        self._token: str | None = None
        self._client = httpx.AsyncClient(timeout=20)

    async def close(self) -> None:
        await self._client.aclose()

    async def _authorize(self) -> str:
        response = await self._client.post(
            f'{self.base_url}/api/admin/token',
            data={'username': self.username, 'password': self.password},
        )
        if response.status_code >= 400:
            raise MarzbanClientError(f'Ошибка авторизации Marzban: {response.status_code} {response.text}')
        token = response.json().get('access_token')
        if not token:
            raise MarzbanClientError('Marzban не вернул access_token')
        self._token = token
        return token

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        if not self._token:
            await self._authorize()

        headers = kwargs.pop('headers', {})
        headers['Authorization'] = f'Bearer {self._token}'

        response = await self._client.request(method, f'{self.base_url}{path}', headers=headers, **kwargs)
        if response.status_code == 401:
            await self._authorize()
            headers['Authorization'] = f'Bearer {self._token}'
            response = await self._client.request(method, f'{self.base_url}{path}', headers=headers, **kwargs)

        if response.status_code >= 400:
            raise MarzbanClientError(f'Marzban API error {response.status_code}: {response.text}')
        if response.content:
            return response.json()
        return {}

    async def create_user(self, username: str, expire_at: datetime, data_limit_bytes: int) -> dict[str, Any]:
        payload: dict[str, Any] = {
            'username': username,
            'status': 'active',
            'expire': int(expire_at.timestamp()),
            'data_limit': data_limit_bytes,
            'data_limit_reset_strategy': 'no_reset',
            'proxies': {'vless': {}},
            'inbounds': {},
            'note': 'created_by_lumoconnect_bot',
        }
        if self.inbound_tag:
            payload['inbounds'] = {'vless': [self.inbound_tag]}

        return await self._request('POST', '/api/user', json=payload)

    async def get_user(self, username: str) -> dict[str, Any]:
        return await self._request('GET', f'/api/user/{username}')

    async def modify_user(
        self,
        username: str,
        expire_at: datetime | None = None,
        data_limit_bytes: int | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {}
        if expire_at is not None:
            payload['expire'] = int(expire_at.timestamp())
        if data_limit_bytes is not None:
            payload['data_limit'] = data_limit_bytes
        if status is not None:
            payload['status'] = status
        return await self._request('PUT', f'/api/user/{username}', json=payload)

    async def get_subscription_link(self, username: str) -> str:
        user = await self.get_user(username)
        return user.get('subscription_url') or user.get('subscription_link') or ''

    async def get_usage_stats(self, username: str) -> dict[str, Any]:
        user = await self.get_user(username)
        return {
            'used_traffic': user.get('used_traffic', 0),
            'data_limit': user.get('data_limit', 0),
            'expire': user.get('expire'),
            'status': user.get('status', 'unknown'),
        }

    async def disable_user(self, username: str) -> dict[str, Any]:
        return await self.modify_user(username=username, status='disabled')

    async def enable_user(self, username: str) -> dict[str, Any]:
        return await self.modify_user(username=username, status='active')
