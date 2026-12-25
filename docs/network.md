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
| VNet `10.42.0.0/16` | Holds both subnets |
| Subnet `private-endpoints` (`10.42.1.0/24`) | Hosts the private endpoints |
| Subnet `container-apps` (`10.42.2.0/23`) | Delegated to `Microsoft.App/environments`; the Container Apps environment joins the VNet through it |
| Private DNS zones | `privatelink.documents.azure.com`, `privatelink.vaultcore.azure.net`, `privatelink.blob.core.windows.net`, `privatelink.services.ai.azure.com`, `privatelink.search.windows.net` |
| Private endpoints | Cosmos DB (`Sql`), Key Vault (`vault`), Storage (`blob`), Foundry (`account`), and Azure AI Search (`searchService`, when Search is deployed) |
| Zone groups | Link each endpoint to its DNS zone, so names resolve to private IPs |

## How the API reaches the services

`main.bicep` passes `network.outputs.acaSubnetId` to `api.bicep`. When that
subnet is set, the Container Apps environment is created as a workload-profiles
environment with `vnetConfiguration.infrastructureSubnetId`, and the API
container runs in the `Consumption` profile. Ingress stays external
(`internal: false`) so the console is reachable; put API Management in front and
switch ingress to internal when your gateway is VNet-injected.

## Steps to verify in your subscription

1. Deploy with `deployPrivateNetwork = true` and `allowPublicDataAccess = false`.
   Use `searchSku = 'basic'` or higher: the Search free tier does not support
   private endpoints. The stage and prod parameter files already do this.
2. Confirm the deployment output `apiVnetIntegrated` is `true`.
3. Confirm DNS from a container or a VM in the VNet: the Cosmos, Key Vault,
   Storage, Foundry, and Search host names must resolve to `10.42.1.x`.
4. Keep the API identity's data-plane roles: Cosmos DB Built-in Data
   Contributor (in `cosmos.bicep`), Key Vault Secrets User and Storage Blob
   Data Contributor (in `rbac.bicep`), and Search Index Data Reader (in
   `search.bicep`).

## Status

Bicep compiles with 0 errors (Bicep CLI 0.50.24; the linter warning for the
`blob.core.windows.net` zone host is expected). A live deployment of the
private network and the VNet-integrated Container Apps environment has **not**
been run in this build.
