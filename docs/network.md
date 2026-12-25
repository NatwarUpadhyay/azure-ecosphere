# 🌐 Private network (optional, stage and prod)

By default `infra/bicep/main.bicep` leaves data services open so a first demo
is fast. For stage and prod, add private endpoints:

```bicep
param deployPrivateNetwork = true
param allowPublicDataAccess = false
```

`modules/network.bicep` then deploys:

| Resource | Purpose |
| --- | --- |
| VNet `10.42.0.0/16` + subnet `private-endpoints` | Hosts the private endpoints |
| Private DNS zones | `privatelink.documents.azure.com`, `privatelink.vaultcore.azure.net`, `privatelink.blob.core.windows.net`, `privatelink.services.ai.azure.com` |
| Private endpoints | Cosmos DB (`Sql`), Key Vault (`vault`), Storage (`blob`), Foundry (`account`) |
| Zone groups | Link each endpoint to its DNS zone, so names resolve to private IPs |

## Steps to finish the path for the API

1. Deploy with `deployPrivateNetwork = true` and `allowPublicDataAccess = false`.
2. Give the Container Apps environment the same VNet. In Azure this needs a
   workload-profiles environment with `vnetConfiguration`
   (`infrastructureSubnetId` and `internal: false` so the console stays
   reachable). The current `api.bicep` uses a consumption environment, so this
   change is still open.
3. Confirm DNS from a container: the Cosmos, Key Vault, Storage, and Foundry
   host names must resolve to `10.42.1.x`.
4. Keep the API identity's data-plane roles: Cosmos DB Built-in Data
   Contributor (in `cosmos.bicep`), Key Vault Secrets User and Storage Blob
   Data Contributor (in `rbac.bicep`).

## Status

Bicep compiles with 0 errors (Bicep CLI 0.50.24, linter warning for the
`blob.core.windows.net` zone host is expected). A live deployment of the
private network has **not** been run in this build.
