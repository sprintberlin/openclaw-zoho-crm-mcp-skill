# Zoho CRM MCP

Connect your agent to Zoho CRM through the Model Context Protocol (MCP). This skill provides everything you need to search, read, and manage CRM data using `mcporter`.

This repository contains the public source for the ClawHub skill [`@sprintcx/zoho-crm-mcp`](https://clawhub.ai/sprintcx/skills/zoho-crm-mcp).

## What This Skill Includes

- Agent Skill instructions in `SKILL.md` (portable SKILL.md format)
- ClawHub release card metadata in `skill-card.md`
- Ready-to-use Python helpers for contacts, accounts, generic module search, and COQL
- Security-conscious `mcporter` calls through `subprocess.run([...])` without shell expansion

## Requirements

| Requirement | Details |
|---|---|
| Zoho CRM MCP Server | A configured endpoint from [mcp.zoho.eu](https://mcp.zoho.eu) |
| mcporter | MCP client CLI (bundled with OpenClaw; elsewhere `npm i -g mcporter`) |
| Endpoint selection | `ZOHO_CRM_MCP_URL` (legacy `ZOHO_MCP_URL` also works) for one account; named profiles or `--mcp-url` for multiple accounts |

### Single-account setup

For the common single-account case, set `ZOHO_CRM_MCP_URL` (legacy `ZOHO_MCP_URL` also works). The helper scripts also support named profiles and one-off URL overrides.

Add this to your shell profile, for example `~/.bashrc` or `~/.zshrc`:

```bash
export ZOHO_CRM_MCP_URL="https://your-org-zoho-crm-xxxxx.zohomcp.eu/mcp/YOUR_TOKEN/message"
```

Or set it per session:

```bash
ZOHO_CRM_MCP_URL="https://your-org-zoho-crm-xxxxx.zohomcp.eu/mcp/YOUR_TOKEN/message" python3 scripts/list_contacts.py
```

To verify that it is set without printing the credential:

```bash
if [ -n "$ZOHO_CRM_MCP_URL" ]; then echo "ZOHO_CRM_MCP_URL is set"; else echo "ZOHO_CRM_MCP_URL is not set"; fi
```

Treat `ZOHO_CRM_MCP_URL` like a password. It contains CRM access credentials.

## How to Get Your MCP URL

1. Go to [mcp.zoho.eu](https://mcp.zoho.eu) and sign in with your Zoho account.
2. Click **Add Connection** or **New Connection**.
3. Select **Zoho CRM** from the list of available apps.
4. Choose the data center matching your Zoho account: EU, US, IN, AU, JP, or CN.
5. Grant the requested OAuth scopes. Start with read-only access unless write actions are explicitly needed.
6. After authorization, copy the generated MCP endpoint URL. It looks like:

   ```text
   https://your-org-zoho-crm-xxxxx.zohomcp.eu/mcp/abc123def456/message
   ```

7. Set it as `ZOHO_CRM_MCP_URL`.

### Multiple organizations and customer accounts

Use one shared profile file instead of changing global environment variables:

```json
{
  "version": 1,
  "profiles": {
    "acme": {
      "services": {
        "crm": {"env": "ACME_CRM_MCP_URL"}
      }
    }
  }
}
```

```bash
python3 scripts/list_contacts.py --profile acme
```

The default file is `~/.config/zoho-mcp/profiles.json`. Endpoint resolution is `--mcp-url`, selected profile, then the app environment variable. Prefer profile entries using `env` or `url_file`; direct URLs in JSON are supported but make the file credential-bearing. Full format: [`references/MULTI_ACCOUNT.md`](references/MULTI_ACCOUNT.md).

## Quick Start

### List available tools on your MCP server

```bash
mcporter list "$ZOHO_CRM_MCP_URL"
```

### Search for a contact by name

```bash
cat << 'EOF' > /tmp/zoho_search.json
{
  "path_variables": {"module": "Contacts"},
  "query_params": {"criteria": "(Last_Name:equals:Smith)"}
}
EOF
mcporter call "$ZOHO_CRM_MCP_URL.ZohoCRM_searchRecords" --args "$(< /tmp/zoho_search.json)"
```

### Get a single record by ID

```bash
cat << 'EOF' > /tmp/zoho_record.json
{
  "path_variables": {"module": "Accounts", "recordID": "1234567890"}
}
EOF
mcporter call "$ZOHO_CRM_MCP_URL.ZohoCRM_getRecord" --args "$(< /tmp/zoho_record.json)"
```

### Run a COQL query

```bash
cat << 'EOF' > /tmp/zoho_coql.json
{
  "body": {"select_query": "SELECT Id, Account_Name, Website FROM Accounts WHERE Website != '' ORDER BY Account_Name LIMIT 50"}
}
EOF
mcporter call "$ZOHO_CRM_MCP_URL.ZohoCRM_executeCOQLQuery" --args "$(< /tmp/zoho_coql.json)"
```

## Python Scripts

Ready-to-use scripts for common CRM operations. They accept `--profile`, `--profiles-file`, and `--mcp-url`, with `ZOHO_CRM_MCP_URL` as the single-account fallback.

The bundled Python scripts call `mcporter` directly through `subprocess.run([...])` and do not invoke a shell. This avoids shell expansion of the credential-bearing CRM endpoint.

### `list_contacts.py`

```bash
# All contacts as table
python3 scripts/list_contacts.py

# Search by last name
python3 scripts/list_contacts.py --search "Smith"

# Raw JSON output
python3 scripts/list_contacts.py --json

# Full record data
python3 scripts/list_contacts.py --search "Smith" --json --full
```

### `list_accounts.py`

```bash
# All accounts with website
python3 scripts/list_accounts.py

# Search by company name
python3 scripts/list_accounts.py --search "Acme"

# All accounts, including those without website
python3 scripts/list_accounts.py --all

# JSON output
python3 scripts/list_accounts.py --json

# Custom fields and a custom WHERE filter (use generic custom field placeholder)
python3 scripts/list_accounts.py \
  --where "Billing_City = 'Berlin'" \
  --fields Account_Name,Website,Phone,Billing_City
```

Both `list_contacts.py` and `list_accounts.py` paginate automatically and accept
`--fields F1,F2,...` to request any Zoho field API names, including custom fields (e.g. `<CUSTOM_FIELD_API_NAME>`).

### `search_records.py`

The default limit is 100 records. Use `--limit N` for a different total and
`--page-size N` to adjust request size (default 100, capped at 200).
Use `--all` to follow every page. It fails if the service omits pagination
metadata, repeats a page or stops advancing.

`--json` keeps the array format. Add `--with-info` for an object containing
`data`, `info.count` and `info.more_records` (null when unknown). Without
that metadata, the helper warns on stderr if results may be incomplete.

```bash
# Search any module by name
python3 scripts/search_records.py Contacts "Smith"
python3 scripts/search_records.py Accounts "Acme Corp"
python3 scripts/search_records.py Deals "Project X"

# COQL query with explicit fields
python3 scripts/search_records.py Leads --fields id,Last_Name,Company,Email --coql "Last_Name != ''" --json

# COQL query on any module
python3 scripts/search_records.py Contacts --coql "Email != ''" --json
```

### `record_url.py`

Builds a correct record permalink for any module; resolves `zgid` via `getOrganization` and the module tab name via `getModules` (parameter-free), so callers never assemble URLs by hand. The data center is derived from the MCP endpoint host (`*.zohomcp.<dc>`); use `--dc` only to override.

```bash
python3 scripts/record_url.py Leads 407625000068467001
python3 scripts/record_url.py Deals 407625000012345678 --json
python3 scripts/record_url.py Events 407625000012345678 --json   # -> tab/Meetings/<id>
```

## mcporter Usage Patterns

### Use temp files for shell-based JSON arguments

When calling `mcporter` directly from a shell, escaping can break inline JSON. Write arguments to a temp file:

```bash
cat << 'EOF' > /tmp/args.json
{
  "path_variables": {"module": "Contacts"},
  "query_params": {"criteria": "(Email:equals:test@example.com)"}
}
EOF
mcporter call "$ZOHO_CRM_MCP_URL.ZohoCRM_searchRecords" --args "$(< /tmp/args.json)"
```

### Pagination

For large result sets, use `page` and `per_page`:

```json
{
  "path_variables": {"module": "Contacts"},
  "query_params": {"page": 2, "per_page": 200}
}
```

### Field metadata

Get all field names for a module. This is useful before writing scripts, Deluge code, or COQL queries:

```bash
cat << 'EOF' > /tmp/args.json
{
  "query_params": {"module": "Contacts", "include": "allowed_permissions_to_update"}
}
EOF
mcporter call "$ZOHO_CRM_MCP_URL.ZohoCRM_getFields" --args "$(< /tmp/args.json)"
```

## CRM Action Catalog and Profiles

Zoho CRM exposes roughly 1,300 MCP Actions. Enabling all of them gives a normal
agent unnecessary access to destructive operations, automation, functions and
CRM administration.

This repository is the canonical home for these documents:

- [`references/ACTION_PROFILES.md`](references/ACTION_PROFILES.md) contains
  copy-ready least-privilege profiles for a read-only analyst, a normal CRM
  employee with create/update but no delete access, and a deliberately
  unbundled developer/administrator role.
- [`references/ZOHO_CRM_MCP_ACTIONS.md`](references/ZOHO_CRM_MCP_ACTIONS.md)
  contains the complete catalog of 1,291 known CRM Actions and descriptions.
- [`references/FUNCTIONS_API.md`](references/FUNCTIONS_API.md) documents how to
  create and update Deluge functions through MCP, including naming rules,
  the metadata wrapper, and Button-category functions.

For a normal CRM employee, start with the **CRM Employee, read/write without
delete** profile. It includes record reads, searches, `executeCOQLQuery`, record
creation and updates, notes and tags, CRM email sending, lead conversion, owner
changes and Events. It deliberately excludes every delete Action, functions,
workflows, layouts, fields, modules, mass changes and other administrative
operations.

After configuring the connection at [mcp.zoho.eu](https://mcp.zoho.eu), verify
the actual result rather than trusting the profile document:

```bash
mcporter list "$ZOHO_CRM_MCP_URL"
```

The profile and catalog use the Action names shown in the Zoho MCP setup UI.
Runtime tool names normally add the `ZohoCRM_` prefix.

## Token Optimization (Large MCP Catalogs)

Connecting large MCP servers (like Zoho CRM or Zoho Desk) to OpenClaw can cost 300k+ input tokens per session if all tool schemas are loaded eagerly up front.

To avoid loading schemas on session start:

### 1. Tool Search (Recommended for OpenClaw)
Enable OpenClaw's built-in Tool Search in `~/.openclaw/openclaw.json`:

```json5
{
  tools: {
    toolSearch: {
      mode: "directory" // or "tools"
    }
  }
}
```
- **How it works:** Starts sessions with a compact capability directory (<18k chars). Full tool schemas are loaded on demand via `tool_search` / `tool_describe` only when CRM operations are executed.
- **MCP servers stay enabled:** `mcp.servers.zoho-crm` remains globally enabled without manual per-session toggling.

### 2. Multi-Agent Delegation (Fallback)
Keep the main chat agent light with `tools.deny: ["bundle-mcp"]` and delegate CRM operations to a dedicated sub-agent that has full tool access.

## COQL Reference

COQL, Zoho's SQL-like query language, differs from standard SQL in several ways:

- No JOINs. Query one module at a time.
- Use single quotes for strings: `WHERE Last_Name = 'Smith'`
- DateTime format: `2026-01-01T00:00:00+01:00`
- LIMIT format: `LIMIT 20 OFFSET 0`
- Boolean values are lowercase: `true` / `false`

### Common COQL examples

```sql
-- All contacts with email
SELECT Id, Full_Name, Email FROM Contacts WHERE Email != '' LIMIT 100

-- Deals from last 3 months
SELECT Id, Deal_Name, Amount, Stage FROM Deals WHERE Created_Time >= '2026-04-01T00:00:00+01:00'

-- Accounts by city
SELECT Id, Account_Name, Billing_City FROM Accounts WHERE Billing_City = 'Berlin'
```

## Troubleshooting

### No endpoint configured

Set `ZOHO_CRM_MCP_URL`, use `--profile`, or pass `--mcp-url`. For profile errors, verify the selected name, `--profiles-file`, and the `services.crm` entry. See [Multi-account profiles](references/MULTI_ACCOUNT.md).

### `Mandatory query param module is not present`

Use the temp-file approach with `--args "$(< /tmp/args.json)"` instead of inline JSON.

### `Invalid oauth scope to access this URL`

The MCP connection token may have expired or may not include the required scope. Go to [mcp.zoho.eu](https://mcp.zoho.eu), revoke and reconnect the affected app to get a fresh token.

### Field API name vs UI label

Zoho CRM shows display labels in the UI, but the API uses `api_name` values, for example `Account_Name` rather than `Account Name`. Always check field names with `getFields` before writing scripts, Deluge code, or COQL queries.

## Repository Files

- `SKILL.md`: Agent Skill instructions.
- `CONTRIBUTING.md`: Issue and pull request workflows for humans and agents.
- `references/ACTION_PROFILES.md`: Least-privilege Action profiles for new CRM MCP connections.
- `references/ZOHO_CRM_MCP_ACTIONS.md`: Complete catalog of 1,291 known CRM Actions.
- `references/FUNCTIONS_API.md`: Create, update, and verify Deluge functions through MCP.
- `references/MULTI_ACCOUNT.md`: Portable single-account and multi-account endpoint profiles.
- `skill-card.md`: ClawHub release card metadata.
- `scripts/list_contacts.py`: List or search Zoho CRM contacts.
- `scripts/list_accounts.py`: List or search Zoho CRM accounts.
- `scripts/search_records.py`: Generic Zoho CRM module search and COQL helper.
- `scripts/mcp_endpoint.py`: Shared endpoint and profile resolver.
- `tests/test_endpoint_resolution.py`: Credential-free resolver tests.

## Security Notes

Earlier ClawHub releases called `mcporter` through `bash -c`, which made the credential-bearing CRM endpoint unsafe if a malicious value was injected into the environment.

The repository version calls `mcporter` directly through `subprocess.run([...])` without shell expansion.

## Publish

Publish under the SprintCX ClawHub organization:

```bash
clawhub skill publish . \
  --slug zoho-crm-mcp \
  --name "Zoho CRM MCP" \
  --owner sprintcx \
  --version 1.6.0 \
  --source-repo sprintberlin/openclaw-zoho-crm-mcp-skill \
  --source-ref main \
  --source-path . \
  --changelog "Update release notes"
```
