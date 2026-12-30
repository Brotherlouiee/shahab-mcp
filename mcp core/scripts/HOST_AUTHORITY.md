# Temporary test host v1 (non-production)

Use a private working directory per run. Trust the operator, installed interpreter,
reviewed packages, scripts and account ACLs. The separate approved policy digest
is an operator input, not a signature or proof of identity. Never source it from
MCP, the environment or an unreviewed download. Protect the venv, temporary
directory and inputs from other writers. Do not copy fixture overrides to live.

## Windows PowerShell 5.1 / PowerShell 7

From the repository root, after installation per the bank README, prepare a
fresh destination. This preparation only creates a draft. The direct bank CLI
has no operational authority. Use the shared runner below for hosted capture.

```powershell
$ErrorActionPreference = 'Stop'
$Root = (Get-Location).Path
$Bank = Join-Path $Root 'tourism-mcp-g05'
$Python = Join-Path $Bank '.venv\Scripts\python.exe'
$Scripts = Join-Path $Root 'mcp core\scripts'
$Harness = Join-Path $Scripts 'run_20q_acceptance.py'
$Run = & (Join-Path $Bank 'Prepare.ps1')
$Draft = Join-Path $Run 'draft.json'
$Plan = Join-Path $Run 'approved.json'
$Policy = Join-Path $Run 'policy.json'
Copy-Item -LiteralPath (Join-Path $Scripts 'host_policy.draft.json') -Destination $Policy
& $Python -I -B $Harness --preflight --plan $Draft --output (Join-Path $Run 'identity.json')
if ($LASTEXITCODE -ne 0) { throw "Identity failed ($LASTEXITCODE)" }
```

IDENTITY_ONLY verifies installation, entrypoint and pins without starting MCP.
For any bank use absolute paths for python, project_root, profile_path (under
project_root/config or project_root), bank_wheel and core_wheel.path. Include
bank_distribution, bank_version, bank_sha256, module (top-level installed bank
package), tool_prefix, mission_id and unique run_id. Keep the approved question
set, dependencies, budgets and mode. Use the verified 0.2.5 manifest. The same
provider must reach the adapter and run_stdio. Historical offline plans without
policy retain their original CLI. Use the pinned commits for historical artifacts.

1. Finalize only the private profile copy before approval. No replay for live.
   If a cold run is explicitly authorized, set cache_ttl_seconds to zero before
   approval. A cache miss and a denied cache hit have different semantics.
2. Owner reviews and saves the final approved plan with status APPROVED and
   actual approval_ref, then binds the policy to that exact plan. Fill all
   fields in the draft. Copy mission_id, run_id, module, mode, approval_ref
   and bank_sha256. Bind bank_id to the profile and core_sha256 to the approved
   Core artifact. Use lowercase SHA-256 of exact file bytes for plan, profile
   and scripts/test_host_authority.py. No policy digest inside the plan.
3. Choose positive integer dispatch count, per-response decoded bytes (at
   least profile.runtime.max_response_bytes) and cumulative decoded bytes.
   These are HTTPX iter_bytes units. Each attempt reserves its entire ceiling.
   Seconds and ISO-8601 expiry with UTC offset bound the run together with plan
   deadlines. Preserve the 600-second task ceiling. A call whose remaining
   Core timeout exceeds the run allowance is refused. MCP calls do not
   determine HTTP quotas.
4. domains must be exact official hosts. seeds are exact HTTPX canonical HTTPS
   URLs from profile routes for GET read_source. No wildcard, implicit crawling
   or automatic expansion for discovered service/document URLs. redirect rows
   are {from,to,status} for an exact seed GET hop. cache and replay rows are
   {url,sha256,request_sha256} scoped to the mode. Empty arrays deny. Local
   cache/replay cannot grant a new dispatch.
5. For ordinary registered reads outside seeds, add one catalog_reads row per
   exact approved URL. Missing or empty means deny. Example shape only:
   `{"operation":"read_source","method":"GET","url":"<canonical destination>","parent":"<exact seed>","parent_sha256":"<64 lowercase hex>","ref":"<owner evidence ref>","expires":"<UTC timestamp>","max_bytes":null}`.
   Set a positive byte ceiling covering the profile's full response limit
   within policy.response_bytes. Expiry cannot exceed policy expiry.
   Before approval, verify each required service and document against a
   trusted parent capture. Pin the decoded parent body SHA-256. Preflight
   checks declarations only. At reservation the host matches the current
   bank's public-catalog.json service/document row against that run's raw
   parent body, GET observation, timestamp, URL and hash. Changed content,
   missing evidence or a redirected parent fails closed. Never add a
   discovered link to seeds to bypass the check. Core passes a URL rather
   than a tool ID. A registered page at the same authorized service URL
   may use the grant again, consuming quota on each dispatch. This does
   not authorize arbitrary pages, selected reads, redirects or cache hits.
5a. Optional bounded catalog scopes (GET version 1, public_get_session only).
    An absent or empty catalog_scopes retains the exact catalog rules above.
    The trusted publication binds the scope to the authenticated policy before
    startup. The fields are scope_id, ref, bank, tool, bucket, id_arg, parent,
    host, path_prefix, query, operation, method, parent_evidence, expires,
    max_bytes. The initial contract permits read_source/GET, a reviewed exact
    seed parent, same_session evidence, an exact official host equal to the
    parent host, a non-root canonical slash-terminated path prefix and no query.
    The scope is not a seed, redirect authorization, selected-read grant, or
    permission to crawl. The Backend rechecks the exact parent C02 route and
    supplies only in-process context for the current tool/validated ID/generation;
    the worker IPC cannot carry this authority. The Host checks that context,
    exact canonical URL, method, path and registry entity ID/bucket; the existing
    fresh parent verifier checks the actual settled observation, raw evidence,
    bank, worker, timestamp, hash and link in the parent's HTML. An ephemeral
    exact check does not alter policy.json. All reserves, limits and settlements
    continue through the existing Host. Ambiguous, absent or invalid scope
    remains denied. Exact catalog and selected-route, POST, redirect, cache and
    replay rules are unchanged. Only the owner approves a published scope.
    This optional branch is for known-bank retrieval from an approved initial
    parent. It is not a universal discovery constraint or a mission budget;
    site exploration, multi-depth parent grants and continuity across sessions
    need their own scoped approval and revalidation. No existing discovery
    or offline profile-development contract is changed.

6. reads are single-use selected destinations observed by Core in this bank
   session. Each has operation read_selected_destination, method GET or POST,
   url, parent (approved seed), parent_sha256, ref, expires and max_bytes.
   POST also requires effect public_read_only, evidence (specific reviewed
   no-side-effect reference), body (exact UTF-8 JSON string), body_sha256,
   schema and boolean repeat_safe. The operator verifies the effect independently.
   Never approve login, unknown, transaction or state-changing operations.
   There is no POST retry. Core validates schema and dispatches the grant body.
6a. Optional selected scopes (GET version 1, public_get_session only).
    Absent or empty selected_scopes leaves prior contracts unchanged. These are
    distinct from catalog_scopes; exact reads retain their existing contract.
    A nonempty selected_scopes is bound to the reviewed policy before issue;
    no arbitrary exact reads/cache/replay are mixed with this scoped GET mode.
    An independently reviewed exact catalog redirect hop may coexist with a
    separate selected scope; the Host validates and settles each approved hop.
    Fields: scope_id, ref, bank, tool=read_page, producer=digital_systems,
    parent (exact canonical seed and configured producer route), host (same
    official host as parent), path, path_kind (exact or slash-terminated prefix),
    query=none, operation=read_selected_destination, method=GET,
    parent_evidence=same_session, expires, max_bytes. No root/wildcard,
    traversal, ambiguous encoding or out-of-scope destination is authorized.
    The Backend binds an actually returned reference of the accepted producer
    to its existing current-generation R1 source witness, checks selected tool
    arguments and both parent C02 routes at read and reserve. Only in-process
    trusted context is forwarded: the worker cannot add authority via IPC.
    Host verifies the same worker's settled parent, raw body/metadata, timestamp,
    canonical URL and actual link occurrence, and recomputes the original Core
    reference identity. Only then it issues an exact, expiring, single-use GET
    ReadAuthorization in existing pending; reserve must match trusted context.
    No policy rewrite, POST or new implicit seed. Unused selected pending grants
    are discarded on close. Discovery, SiteProfile and mission continuation
    are not governed by these optional known-profile retrieval scopes.

7. Only the owner approves the policy and supplies its final SHA-256 independently.
   A changed file or a consumed run requires new approval. Keep host.jsonl
   even after crashes. Never resume a lost host by clearing its directory.

```powershell
$Pin = Read-Host 'Owner-approved policy SHA-256'
$Inputs = @('--plan',$Plan,'--policy',$Policy,'--policy-sha256',$Pin)
& $Python -I -B $Harness @Inputs --preflight --output (Join-Path $Run 'preflight.json')
if ($LASTEXITCODE -ne 0) { throw "Preflight failed ($LASTEXITCODE)" }
& $Python -I -B $Harness @Inputs --output (Join-Path $Run 'raw.json')
if ($LASTEXITCODE -ne 0) { throw "Capture incomplete ($LASTEXITCODE)" }
```

Use a new output name for repeated preflight. Exit 2 indicates a rejected or
partial run. Any nonzero exit requires inspection. No automatic credit. Keep
raw.json (including host limits, hashes and installed origins), host.jsonl,
identity/preflight files and evidence/raw/*.body plus *.json private. Match
sources by digest and observation. Include state only in protected storage.
Transfer only through an approved private channel. Core can fail before saving
a body. The host logs reservations, decoded consumption and reported outcomes,
not wire traffic. Audit indices correlate reservations and settlements. Core
does not expose those indices in MCP results. Unsettled capacity stays charged.
A worker mailbox is private to one process. IPC uncertainty invalidates it.
The host does not survive process loss. Protect the run marker with the same
operator ACL as the approved inputs. This is not a distributed enforcement service.

## Second input example, entirely synthetic

From the same root with the installed build dependencies, use the test below.
It generates beta.example.test from the current template, builds and installs
its Wheel and Core into a disposable venv, then calls the same command with
--plan, --policy, --policy-sha256 and --output in a path containing spaces.
The fixture replaces only HTTP transport. Alpha also exercises synthetic POST.
No bank traffic, score or live authorization is involved.

```powershell
Push-Location (Join-Path $Root 'mcp core')
try {
  & $Python -B -m unittest -v tests.test_harness_host.Installed.test_beta
  if ($LASTEXITCODE -ne 0) { throw 'Synthetic capture failed' }
} finally { Pop-Location }
```
