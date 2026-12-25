"""Azure Cosmos DB adapter for memory items.

Enable with ECOSPHERE_STORE=cosmos. The SDK import is lazy so the local mode and
tests do not need azure-cosmos installed.

Container contract (see infra/bicep/modules/cosmos.bicep):
- database: ecosphere
- container: memory
- partition key path: /tenant_id
- authentication: managed identity (DefaultAzureCredential). Local auth is off.

The data-plane role assignment (Cosmos DB Built-in Data Contributor) and the
vector index policy live in infra/bicep/modules/cosmos.bicep. content_vector
is filled by app/embeddings.py when a Foundry embedding deployment is set.
"""

from __future__ import annotations

from typing import Any

from .models import MemoryItem


class CosmosMemoryStore:
    """Cosmos DB implementation of the MemoryStore protocol."""

    def __init__(
        self,
        endpoint: str,
        database: str,
        container: str,
        credential: Any | None = None,
    ) -> None:
        if not endpoint:
            raise ValueError("ECOSPHERE_COSMOS_ENDPOINT is required when ECOSPHERE_STORE=cosmos")
        try:
            from azure.cosmos import CosmosClient
            from azure.identity import DefaultAzureCredential
        except ImportError as exc:  # pragma: no cover - depends on optional packages
            raise RuntimeError(
                "Install the Azure extras first: pip install -r requirements-azure.txt"
            ) from exc

        self._client = CosmosClient(endpoint, credential=credential or DefaultAzureCredential())
        self._container = (
            self._client.get_database_client(database).get_container_client(container)
        )

    @staticmethod
    def _to_item(item: MemoryItem) -> dict[str, Any]:
        return item.model_dump(mode="json")

    @staticmethod
    def _from_item(data: dict[str, Any]) -> MemoryItem:
        return MemoryItem.model_validate(data)

    def put(self, item: MemoryItem) -> None:
        self._container.upsert_item(self._to_item(item))

    def get(self, tenant_id: str, item_id: str) -> MemoryItem | None:
        try:
            data = self._container.read_item(item=item_id, partition_key=tenant_id)
        except Exception:  # CosmosResourceNotFoundError and friends
            return None
        return self._from_item(data)

    def delete(self, tenant_id: str, item_id: str) -> None:
        try:
            self._container.delete_item(item=item_id, partition_key=tenant_id)
        except Exception:  # already gone: purge stays idempotent
            return None

    def search_vector(
        self,
        tenant_id: str,
        user_id: str,
        vector: list[float],
        limit: int = 25,
    ) -> list[MemoryItem]:
        """Vector search over the user's active items that have a stored vector.

        Uses the Cosmos DB vector index on /content_vector (VectorDistance).
        TOP is inlined as a validated int because TOP does not take a parameter.
        """
        rows = self._container.query_items(
            query=(
                f"SELECT TOP {max(1, int(limit))} * FROM c "
                "WHERE c.tenant_id = @tenant AND c.user_id = @user "
                "AND c.status = 'active' AND IS_DEFINED(c.content_vector) "
                "AND c.content_vector != null "
                "ORDER BY VectorDistance(c.content_vector, @vector)"
            ),
            parameters=[
                {"name": "@tenant", "value": tenant_id},
                {"name": "@user", "value": user_id},
                {"name": "@vector", "value": vector},
            ],
            partition_key=tenant_id,
        )
        return [self._from_item(row) for row in rows]

    def list_for_user(self, tenant_id: str, user_id: str) -> list[MemoryItem]:
        rows = self._container.query_items(
            query="SELECT * FROM c WHERE c.tenant_id = @tenant AND c.user_id = @user",
            parameters=[
                {"name": "@tenant", "value": tenant_id},
                {"name": "@user", "value": user_id},
            ],
            partition_key=tenant_id,
        )
        return [self._from_item(row) for row in rows]

    def list_all(self, tenant_id: str | None = None) -> list[MemoryItem]:
        if tenant_id is None:
            rows = self._container.query_items(
                query="SELECT * FROM c",
                enable_cross_partition_query=True,
            )
        else:
            rows = self._container.query_items(
                query="SELECT * FROM c WHERE c.tenant_id = @tenant",
                parameters=[{"name": "@tenant", "value": tenant_id}],
                partition_key=tenant_id,
            )
        return [self._from_item(row) for row in rows]
