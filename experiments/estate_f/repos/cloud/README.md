# cloud

What all programs share in Azure.

- `bicep/container-app.bicep` is published to our registry as `bicep/container-app`. The parameter files in the other repositories refer to it by version.
- `apim/<program>/policy.xml` is the policy of one API in API Management. It names the address behind the API and the quota of a client.

## Quotas

A client is a subscription key. Our own programs talk to each other directly and are not counted.

| API | Requests per minute |
|---|---|
| gavel | 7,800 |
| paddleroll | 950 |
| lotbook | 6,200 |
| guideprice | 280 |
| consigndesk | 360 |
| cratework | 270 |
| hammerbill | 680 |
| frontroom | 3,400 |

sellerpay has no quota, because only the accounts department can reach it.

## Publishing a policy

Merge to `main`. The pipeline puts the policies in place, which takes about as long as making tea.
