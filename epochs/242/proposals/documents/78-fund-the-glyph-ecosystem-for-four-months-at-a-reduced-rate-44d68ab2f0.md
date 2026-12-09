# Fund the Glyph ecosystem for four months at a reduced rate

## Request

Glyph requests **15,378,000,000 QUBIC** for four months, **1 December 2026 through 31 March 2027**, sent to **`PJWENKHXJMPMPFNHFVJADDUWJHTADMHKMVKCIRHJXEBARJOFZXUHATGELXDJ`**.

At the seven-day average of **$292.6239 per billion QUBIC** (CoinGecko closes, 28 November to 4 December 2026), that is **$4,499.97**, or about **$4,500**.

> **Option 0:** No transfer
>
> **Option 1:** Yes, transfer 15,378,000,000 QUBIC

This request funds four months of work and covers the full scope below. It pays for 80 person-days across the desktop wallet, mobile beta, Teams, docs, maintenance, and security review. The rate is a discounted base rate, below a commercial contract, and none of it pays for work already delivered, including the beyond-scope projects below.

## What Glyph is

Glyph is a live Qubic software stack maintained by Alez. It gives people a desktop wallet and applications a documented way to request wallet actions. The wallet, Connect, Relay, API, Explorer, and Docs are live; Contracts is published. This window adds Mobile and Teams.

```mermaid
flowchart LR
    subgraph Clients
        T["Teams"]
    end
    subgraph Wallets
        W["Desktop wallet"]
        M["Mobile wallet"]
        S["Local approval and signing"]
    end
    subgraph Shared
        A["Verified data API"]
        C["Connect requests"]
        K["Contract support"]
        R["Relay results"]
    end
    T --> C
    C --> S
    W --> S
    M --> S
    S --> R
    R --> C
    A --- W
    A --- M
    A --- T
    K --- C
    K --- S
```

Applications send typed requests through Connect. The wallet approves them, Relay returns the result, and the API serves verified network data. Contracts describe the calls.

### The stack in production

The Explorer is the public view of the API. It shows ticks, transactions, identities, assets, and contracts, decodes contract inputs, shows transaction effects and counterparties, and follows live updates. It separates QU flow from balance.

The Wallet follows the full lifecycle: broadcast, pending, confirmed, failed, or expired. The notification window reports each state. Multisig requests show owners, approvals, and release state before signing.

Cloudflare measured 5 November to 4 December 2026, with Googlebot and GoogleOther excluded:

| Service | Requests | Data served |
| --- | ---: | ---: |
| API | 1,194,706 | 13.1 GB |
| Explorer | 122,172 | 1.1 GB |
| **Total** | **1,316,878** | **14.2 GB** |

Two integrations are live: [useqpay.com](https://useqpay.com) and [qubicswap.com](https://qubicswap.com). The targets below use that traffic and integration base, with installer downloads tracked separately.

The index behind both services, as of 5 December 2026:

| Indexed data | Count |
| --- | ---: |
| Transactions | 25,725,588 |
| Ticks | 886,403 |
| Events | 46,119,319 |
| Event participants | 48,112,584 |
| Identities | 13,901 |
| Computors | 2,028 |

The index spans epochs 240 to 242 and ticks 91,910,000 to 92,911,146, with timestamps from April 2022 to 5 December 2026. ClickHouse uses 44.05 GiB and SeaweedFS 22.3 GB. The last indexed tick was at 14:17 UTC.

## What the last window delivered

The previous scope covered the Wallet, Connect, Relay, Docs, Explorer, and Starter. API, Contracts, Explorer v2, analytics, and the developer scaffolding were not in that scope. They were delivered anyway and are not billed in this request.

From 1 September to 5 December, 603 changes reached main across ten repositories. Another 285 landed on a separate branch as the 1.0 release.

| Area | Delivered | Scope |
| --- | --- | --- |
| **Wallet** | 1.0.0 and 1.0.1 shipped on 26 November; 1.1.0 through 1.1.2 followed on 28 November with encrypted lifecycle streams, notification polish, and Wayland fixes. The 1.0 overhaul merged +48,046/-23,952 across 468 files. Five installer formats, published checksums, and automated release checks. | In scope. |
| **dApp path** | Starter rebuilt around three wallet paths. Connect 4.1.0 is current. Relay is stable; no changes were needed. Request recovery ships next. | In scope. |
| **Docs** | Developer docs live at docs.glyphq.org. | In scope. |
| **Explorer v2 and API** | Explorer v2 live at explorer.glyphq.org. Glyph API live. | Beyond the previous scope. |
| **Contracts** | Glyph Contracts published: contract metadata, ABI descriptors, and binary codecs. | Beyond the previous scope. |
| **Operations** | Hosting for the site, API, Explorer, and analytics; release tooling; create-glyph-app, landing, and service. | Beyond the previous scope. |

The last window produced more than its scope. This request funds the next four months with the same delivery standard: ship the committed mobile and Teams work, and add what makes the stack more useful.

## The API

The API is an indexed read layer over verified Qubic history. A node RPC is the direct interface to a node. It typically answers point queries against current state. The API keeps normalized history, so applications can ask for ticks, transactions, events, identities, assets, and contracts without building their own indexer. It does not replace RPC; it is the shared read layer beside it.

The API verifies quorum evidence before it writes a tick. `/v1/ticks/{tick}/votes` and `/v1/ticks/{tick}/evidence` expose that evidence. `POST /v1/transactions` submits signed bytes and tracks the transaction; signed webhooks report terminal state, because a broadcast is not confirmation.

| Resource | Endpoints | What it answers |
| --- | --- | --- |
| Ticks | `/v1/ticks`, `/v1/ticks/{tick}`, `/v1/ticks/{tick}/transactions`, `/v1/ticks/{tick}/events`, `/v1/ticks/{tick}/votes`, `/v1/ticks/{tick}/evidence` | Tick history and quorum evidence. |
| Transactions | `/v1/transactions`, `/v1/events` | Transfers, contract calls, and events. |
| Identities | `/v1/identities/{identity}/overview`, `/activity`, `/flow`, `/counterparties`, `/balance-history`, `/graph` | Balance, flow, counterparties, and relationships. |
| Assets | `/v1/assets/{issuer}/{name}/overview`, `/holders`, `/transfers` | Issuance, holders, and transfers. |
| Contracts | `/v1/contracts`, `/v1/contracts/{contract_index}/events`, `/dividends` | Registry, events, and dividends. |
| Epochs | `/v1/epochs`, `/v1/epochs/{epoch}/computors` | Epoch history and computor sets. |
| Analytics | `/v1/analytics/activity`, `/top-identities`, `/whales`, `/active-identities`, `/event-types`, `/network` | Network and entity analytics. |
| Market | `/v1/prices`, `/v1/prices/history`, `/v1/market` | Prices and market snapshots. |
| Search | `/v1/search` | One query across resources. |
| Streams | `/v1/stream/ticks`, `/v1/stream/transactions`, `/v1/stream/events`, `/v1/stream/market`, `/v1/stream/prices`, `/v1/lifecycle/stream` | SSE updates as they happen. |
| Network | `/v1/network`, `/v1/network/peers`, `/v1/network/system`, `/v1/network/oracles`, `/v1/network/revenue` | Live peer and oracle state. |
| Submission | `POST /v1/transactions`, signed webhooks | Signed bytes, tracked state, terminal webhooks. |
| Bulk | `/v1/batch`, `/v1/export/{resource}` | Batched reads and exports. |
| Status | `/status`, `/v1/status` | Ingest lag, epoch coverage, and data freshness. |

The API is live; the [OpenAPI document](https://api.glyphq.org/openapi.json) is public. JSON responses use `data` and `meta`; errors use RFC 9457 problem documents. Reads use cursor pagination and typed errors. The [status dashboard](https://api.glyphq.org/status) shows ingest lag, epoch coverage, and data freshness.

## What this window funds

| Product | What ships by 31 March 2027 | Gate |
| --- | --- | --- |
| **Desktop wallet** | Continuous maintenance and improvements from user feedback: release fixes, dependency updates, smoke-tested builds, and triaged feedback. | Smoke suite green; no open P1; feedback triaged within 7 days. |
| **Mobile wallet** | Published beta: setup, balances, send, receive, history. | Apple and Google accounts; secure storage on both platforms; device testing. |
| **Teams** | Published beta: a public HTTPS URL with create, deposit, release, and two-owner approval working end to end, plus an owner list and activity log. | Multisig vault support in Glyph Contracts; API reads for vault activity. |

Connect, Contracts, Relay, API, Explorer, Starter, Docs, and create-glyph-app maintenance is in the budget, outside the product gates.

Out of scope: app store production releases, mobile dApp request approval, a general Qubic CLI beyond create-glyph-app, and a hosted API SLA. Managed services are optional; the public API and Explorer stay free, and no Glyph service holds user keys.

### Priority

Desktop wallet maintenance, mobile beta, and docs are the core. Teams follows the mobile beta. Security work runs across all tracks and is never deferred.

## Milestones

| Month | Work | Exit check |
| --- | --- | --- |
| **December 2026** | Desktop wallet: continuous improvements from feedback. Mobile shell and secure storage. Teams create and deposit. Docs refresh for Wallet and Connect. Contract support for multisig vaults. | Desktop smoke suite green; no open P1. Mobile builds on both platforms. A Teams vault is created and funded in staging. |
| **January 2027** | Mobile beta build. Teams owners, release, and approvals. Docs for Mobile and Teams. API retention beyond the current epoch. | Beta builds distributed. A Teams vault runs end to end. |
| **February 2027** | Security review completed. Mobile beta published after the review passes. Teams beta. Docs for Contracts and API. Contracts 1.0 with multisig vault coverage. Starter deployment and create-glyph-app 0.1.0. | Mobile beta is public. Teams beta is public. Review report and remediation status are published. |
| **March 2027** | Teams published. Desktop wallet continuous improvements. Docs final. Handover package. Final report. | The targets table is reported. Every gate is marked open, passed, or failed. Handover package is published. |

Each milestone closes when its exit check passes and the artifact is linked in the monthly report.

## Targets

| Metric | Target by 31 March 2027 | Source |
| --- | ---: | --- |
| Desktop installer downloads | At least 1,500 all-time cumulative, from 1,036 | Release download counts |
| Mobile beta installs | At least 150 | Apple and Google beta counts |
| Desktop maintenance | No open P1 at release; feedback triaged within 7 days | Monthly report |
| Active integrations, any request in last 30 days | 5 (2 live today) | Published integration list |
| Production integrations, active after 30 days | 3 (2 live today) | Published integration list |
| Monthly active Relay identities | At least 50; baseline in first report | Relay counts, no telemetry |
| Successful request rate | 90% | Relay session outcomes |
| Relay-approved transactions | At least 75 per month; baseline in first report | Relay counts |
| API uptime | 99.0% monthly | Monthly report |
| API response time | 95% under 500 ms | Monthly report |
| API data lag | 2 ticks or fewer | Monthly report |
| Docs coverage | By 31 March, every shipped product has a section; no stale version references remain | Docs checks |
| Security | 0 open Critical or High issues in shipped features at release | Advisories page |

Downloads are installer counts, not unique users; they measure reach. Adoption is active integrations, distinct Relay identities, and completed requests. Relay counts cover Connect-approved requests; direct wallet sends are outside that number. No user telemetry is collected. Relay targets freeze after the first monthly baseline. The monthly report shows actuals.

## Security

| Area | Commitment |
| --- | --- |
| **Threat model** | Review seed storage, signing, links, the updater, internal app channels, and each new contract call before its mainnet release. |
| **Testing** | Unit and integration tests for signing, request matching, and approval display. Contract-call tests on the local Qubic testnet. Fuzz parsing and contract decoding. Dependency audit and published checksums. |
| **External review** | An independent focused review of mobile secure storage, signing, transaction-request parsing, approval display, the desktop updater, and deep-link paths before the mobile and Teams betas. The reviewer is engaged by 31 January 2027; the report and remediation status are published. |
| **Reviewed scope** | External: mobile secure storage, signing, request parsing, approval display, desktop updater, deep-link paths. Internal: contract calls. |
| **Findings** | The review records commit hashes and release versions. Publish severity and fix status before the mobile beta. Release notes list reviewed areas. |
| **Release gate** | No desktop release, mobile beta, or Teams beta ships with an open Critical or High finding in the reviewed paths. Critical fixes ship before the release that contains the affected feature. |
| **Release cadence** | After this window, the desktop wallet moves to weekly automatic releases. Each release carries published checksums and a short change note. |
| **Vulnerability handling** | Private contact, 72-hour triage, critical fix within 7 days, advisory within 7 days of a fix. A mitigation note goes out within 72 hours when needed. |
| **Disclosure** | A security policy page, an advisories page, and no silent fixes. |

## Security model

The seed list is encrypted with AES-256-GCM. The key is derived from the user's password with PBKDF2-HMAC-SHA256 at 600,000 iterations, a 32-byte salt, and a 12-byte nonce per encryption. Decryption rejects iteration counts outside 100,000 to 2,000,000; the default follows [OWASP's PBKDF2-HMAC-SHA256 guidance](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).

Local app state uses a separate 256-bit AES-256-GCM key in the OS credential store: macOS Keychain, Windows Credential Manager, or Linux Secret Service. Linux keeps a 0600 copy because Secret Service is not guaranteed. The seed key is independent, so a metadata-key compromise does not expose the seed list.

A direct AES-256 key search is impractical. Password guessing is made expensive: 600,000 PBKDF2 iterations per guess. A high-end GPU tests thousands of candidates per second at that cost. A five-word diceware passphrase has about 64 bits of entropy, which puts offline search out of reach.

GCM authenticates the ciphertext, so a modified envelope fails decryption. Fresh salt and nonce are generated for every encryption. Seeds sit in zeroizing native buffers and clear on lock; signing runs in the native process. The release does not write the password to disk.

The implementation is public: [wallet envelope](https://github.com/glyphq/wallet/blob/main/src-tauri/src/wallet_crypto/crypto.rs), [local state encryption](https://github.com/glyphq/wallet/blob/main/src-tauri/src/store_crypto/encryption.rs), [key storage](https://github.com/glyphq/wallet/blob/main/src-tauri/src/store_crypto/key_storage.rs).

## Optional services

Glyph will not take custody or issue a token; the public products stay free. Paid work is optional managed service: a managed API and Explorer, a managed Teams workspace, and integration support. Existing features stay free.

Hosting costs $125 a month. The first goal is to cover that floor; the next is one paid maintainer day per week. The March report tracks run-rate, active integrations, and paying demand.

## Maintainer and handover

Glyph is maintained by [Alez](https://github.com/alez04). Alez has delivered work in the official Qubic repositories:

| Work | Delivered |
| --- | --- |
| Official wallet extension | Onboarding, security hardening, dApp provider, pending transaction lifecycle, and UI fixes. 207 commits. [source](https://github.com/qubic/wallet-extension/commits?author=alez04) |
| qubic-typescript | Created and maintained the TypeScript SDK, the vault package, releases, and docs. 538 commits. [source](https://github.com/qubic/qubic-typescript/commits?author=alez04) |
| Explorer frontend | Contract input decoding, historical decoding, and contract decoder updates. 10 commits. [source](https://github.com/qubic/explorer-frontend/commits?author=alez04) |

Alez maintains Glyph, and the public source keeps the stack available. By 31 March, publish a handover package with the architecture, build and release steps, release recovery, deployment runbooks, and incident contacts. Wallet, Connect, and Contracts are MIT; release artifacts and docs are public.

## Budget

| Line | USD | Person-days | Coverage |
| --- | ---: | ---: | --- |
| Desktop wallet maintenance and continuous improvements | **$1,500** | 30 | Release maintenance, feedback-driven fixes, smoke suite, checksums, dependency work. |
| Mobile wallet beta | **$600** | 16 | Mobile app shell, secure storage on both platforms, device builds, Apple and Google beta setup. |
| Teams | **$800** | 20 | Vault management, approvals, activity, and beta support. |
| Docs and developer stack | **$600** | 11 | Product docs, API reference, docs checks, Connect 4.2, Contracts 1.0 with multisig vault coverage, Starter, create-glyph-app, API and Explorer maintenance. |
| Security review | **$550** | 3 | Independent focused review and internal fixes. |
| Hosting and store accounts | **$450** | | $300 hosting ($75 a month for four months) plus $150 for Apple, Google, and renewals. |
| **Total** | **$4,500** | **80** | All lines. |

The labor envelope is $3,500 for 77 delivery days, about $45.45 per day. The security line is separate. The paid scope is 20 person-days a month.

## Reference price

Seven daily closes, 28 November to 4 December 2026, using CoinGecko's 00:00 UTC snapshots. The 4 December close is the 5 December 00:00 snapshot.

| Date (UTC) | USD per billion QUBIC |
| --- | ---: |
| 28 November 2026 | 303.0734 |
| 29 November 2026 | 296.0879 |
| 30 November 2026 | 305.8893 |
| 1 December 2026 | 306.4107 |
| 2 December 2026 | 303.7355 |
| 3 December 2026 | 273.7534 |
| 4 December 2026 | 259.4170 |
| **Seven-day average** | **292.6239** |

The seven values average $292.6239. At that price, 15,378,000,000 QUBIC is $4,499.97, about $4,500. The QUBIC amount is fixed at submission; the reference can be reconfirmed at transfer.

## Treasury policy

Sell one quarter of the grant each month, 3,844,500,000 QUBIC, in ten clips of 384,450,000. The sale is QUBIC-denominated; USD figures are illustrations. Two limits apply: 0.5% of trailing seven-day median daily volume, converted at execution, and a 100% proceeds ceiling on the reference monthly value. Never sell more than 5% below the seven-day VWAP. MDV7 and VWAP7 use CoinGecko's aggregate series, cross-checked against four venues.

```
Q = 15,378,000,000 / 4 = 3,844,500,000 QUBIC per month
q = Q / 10 = 384,450,000 QUBIC per clip
M = 4,500 / 4 = 1,125.00 USD per month
V = 0.005 x MDV7
cap_q = V / execution_price
sell_q = min(q, cap_q)
floor = 0.95 x VWAP7
```

```mermaid
flowchart TD
    A["Monthly sale: 3,844,500,000 QUBIC"] --> B["10 clips of 384,450,000 QUBIC"]
    B --> C{"Price at or above 0.95x VWAP7?"}
    C -- Yes --> D["Limit order, at most 0.5 percent of MDV7"]
    D --> E["Fill recorded across two venues"]
    C -- No --> F["Carry clip to next day, up to 5 days"]
    F --> G{"Month blocked?"}
    G -- Yes --> H["Carry the sale forward and report it"]
    G -- No --> C
    E --> I["Monthly treasury note"]
    H --> I
```

Execute a clip only when the best limit price is at or above the floor. If the market is below the floor, carry the clip up to five days, then into the next month. If `cap_q` is below `q`, sell `cap_q` and carry the rest. Route each clip across at least two of LBank, Gate, MEXC, and XT by trailing volume; no market orders.

For 28 November to 4 December, MDV7 was about **$802,253**. The seven daily volumes were $730,219, $660,224, $802,253, $1,018,851, $778,006, $964,114, and $909,947; the median is $802,253. The 0.5% cap is **$4,011**, about **13.7 billion QUBIC** at the reference price. The 384.45 million QUBIC clip is about **0.01% of MDV7**; the full monthly sale is about **0.005% of monthly volume**. The cap does not bind at current liquidity.

If the month's 3,844,500,000 QUBIC would fetch more than $1,125.00, sell only enough to raise $1,125.00 and hold the rest. If it would fetch $1,125.00 or less, sell the full 3,844,500,000 QUBIC. The retained QUBIC remains grant funds; it is reported monthly and at the end of the window is returned to the CCF or carried forward with CCF approval.

Publish a monthly treasury note with the date, QUBIC sold, USD received, average price, venues, and transaction hashes. The first sale happens no earlier than seven days after the funds arrive.

## Links

- [Glyph Wallet 1.1.2](https://github.com/glyphq/wallet/releases/tag/v1.1.2)
- [CoinGecko Qubic market data](https://www.coingecko.com/en/coins/qubic)
- [Glyph Connect 4.1.0](https://github.com/glyphq/connect/releases/tag/v4.1.0)
- [Glyph Contracts](https://github.com/glyphq/contracts)
- [Glyph API status](https://api.glyphq.org/status)
- [Glyph Explorer](https://explorer.glyphq.org)
- [Glyph Docs](https://docs.glyphq.org)
