# API runner (`type: api`)

Runs a script against the TEST environment's HTTP API with [Hurl](https://hurl.dev), and brings back the requests as
written and Hurl's verdict. The shared script fields, the row states and the contract are in [`README.md`](README.md).

An API answer can be checked exactly, so this runner judges nothing: the script's Hurl asserts *are* its `expect`,
made exact, and Hurl decides pass or fail. The `expect` lines say the same thing in plain language, for the report.

## Script fields

| Field | Meaning |
| --- | --- |
| `hurl` | the Hurl file, as a YAML block scalar (`hurl: \|`): one or more requests, each with its `HTTP <status>` and, where the criterion needs them, `[Asserts]` and `[Captures]` |

The variables a script may use, and the only ones it gets:

| Variable | Value |
| --- | --- |
| `{{base_url}}` | `qa.api.base_url`. Every URL starts with it: a script naming a host itself is never run |
| `{{token_<account>}}` | the token of the account `<account>` in `qa.api.accounts`, from its login. Only the accounts a script names are logged in |
| `{{run_id}}` | unique per run and per attempt (`<UTC yyyymmddThhmmss>-<4 random hex>`), for names a re-run must not collide with |
| `{{<name>}}` | each entry of `qa.api.variables` |

```yaml
- ac: AC2
  type: api
  title: An agent cannot read another tenant's mandate
  expect:
    - agent_a reading agent_b's new mandate gets 404, with none of its fields
  hurl: |
    POST {{base_url}}/v1/mandates
    Authorization: Bearer {{token_agent_b}}
    Content-Type: application/json
    { "title": "QA {{run_id}}" }
    HTTP 201
    [Captures]
    mandate: jsonpath "$.id"

    GET {{base_url}}/v1/mandates/{{mandate}}
    Authorization: Bearer {{token_agent_a}}
    HTTP 404
    [Asserts]
    jsonpath "$.title" not exists
```

The analyst writes it so that:

- **every request asserts its status** (`HTTP 201`, never `HTTP *`): a set-up request that fails is the product
  failing, and the report says where;
- **the asserts say exactly what `expect` says**, no more: a status, a field's value or absence, a header, a count
  (`jsonpath "$.items" count == 0`). Never an implementation detail the criterion does not name;
- **a re-run cannot collide** with an earlier one: what it creates is named from `{{run_id}}`. Requests that delete it
  at the end are welcome, but a failed run stops before them, so no script may rely on their having run;
- **values a later request needs are captured**, never hard-coded: no id, date or token copied from a manual run.

## Profile block

| Key | Meaning |
| --- | --- |
| `qa.api.base_url` | the TEST API's root URL, without a trailing slash; empty means API QA is off |
| `qa.api.accounts` | `<key>: { user_env, password_env }`, the names of the environment variables holding each account's credentials, never the values; or `<key>: { token_env }` for an account whose token is issued ahead (an API key) and needs no login. `{}` when every script calls public endpoints: only the accounts a script names are checked and logged in |
| `qa.api.login` | `{ request, token }`: `request` is a Hurl request with `{{base_url}}`, `{{user}}` and `{{password}}`, and its `HTTP` status; `token` is the dotted path of the token in its JSON response body (`accessToken`, `data.token`; a number picks a list item) |
| `qa.api.variables` | optional `<name>: <value>`: the values every script gets as variables (a tenant id, an API version), never a secret |

```yaml
qa:
  api:
    base_url: https://api.test.example.com
    accounts:
      agent_a: { user_env: QA_AGENT_A_USER, password_env: QA_AGENT_A_PASSWORD }
      agent_b: { user_env: QA_AGENT_B_USER, password_env: QA_AGENT_B_PASSWORD }
    login:
      request: |
        POST {{base_url}}/v1/auth/login
        Content-Type: application/json
        { "email": "{{user}}", "password": "{{password}}" }
        HTTP 200
      token: accessToken
    variables:
      tenant_id: "1"
```

## Prerequisites

1. `hurl --version` prints Hurl 5 or later. If not, report: `bir skills`, which runs `brew install hurl`; without
   Homebrew, the package for the platform from <https://hurl.dev/docs/installation.html>.
2. Every account the scripts name (`{{token_<account>}}`) is in `qa.api.accounts`, and its variables are set and
   non-empty. If not, report the missing account or variable names, never their values.
3. `qa.api.base_url` answers an HTTP request (any status below 500).

## How to run

- Work in a scratch folder outside the repository (`/tmp/qa-<owner>-<repo>-<id>/`). Never write a script into the
  project, and never commit it. **Never print, `cat` or echo a credential or a token**, nor a file holding one: write
  them with the shell from the environment, so their values never reach your output.
- **Log in once per account** the scripts name, unless it has a `token_env`. Write its credentials to a variables file
  and run the login request, saving its response body; the token is read at `token`, straight into the run's
  variables file, never shown:

  ```bash
  printf 'base_url=%s\nuser=%s\npassword=%s\n' "<base_url>" "$<user_env>" "$<password_env>" > login-<account>.env
  hurl --variables-file login-<account>.env --output login-<account>.json login.hurl   # login.hurl: qa.api.login.request
  token=$(python3 -c 'import json,sys
  v=json.load(open(sys.argv[1]))
  for k in sys.argv[2].split("."): v=v[int(k)] if isinstance(v,list) else v[k]
  print(v)' login-<account>.json '<token>')
  printf 'token_<account>=%s\n' "$token" >> vars.env
  printf '%s\n%s\n%s\n' "$<user_env>" "$<password_env>" "$token" >> secrets.txt
  ```

  For a `token_env` account, append `token_<account>=$<token_env>` to `vars.env` and the token to `secrets.txt` the
  same way. A failed login (a non-zero exit, or an empty token) turns every script of that account into `?`, with
  `could not check: login of <account> failed`.
- For each script, write its `hurl` to `<ac>.hurl` as it is, and a variables file `vars-<ac>.env`: `vars.env`, plus
  `base_url`, a fresh `run_id`, and `qa.api.variables`. A script with a URL not starting with `{{base_url}}` is `?`,
  never run. Run it:

  ```bash
  hurl --test --error-format long --variables-file vars-<ac>.env <ac>.hurl > <ac>.out 2>&1; echo "exit $?"
  ```

- **Hurl's exit status decides**, never your reading of the output:

  | Exit | Meaning | Row |
  | --- | --- | --- |
  | `0` | every request answered and every assert held | ✓ |
  | `4` | an assert failed: the product does not do what the criterion says | ✗ |
  | `3` | a runtime error: the API did not answer, timed out, or a capture found nothing | `?` |
  | `1`, `2` | the script or its variables do not parse | `?`, a script problem for the analyst |

- **You never edit the Hurl.** Not an assert, not a status, not a request. A script you could only make pass by changing
  it is `?`: `could not check: <the request> · <why the script is wrong>`, and the plan is the analyst's to fix.
- A `4` or a `3` is retried once, the whole script, with a new `run_id`. If it passes on the retry, it is ✓ marked
  *flaky*. If it fails twice, it is the second attempt's row.
- Redact every output before you read it or keep it: drop the lines that carry an `Authorization`, `Cookie` or
  `Set-Cookie` header, and replace every value in `secrets.txt` with `***`. Read only the redacted copy:

  ```bash
  python3 -c 'import re,sys
  s=[l.rstrip("\n") for l in open(sys.argv[1]) if l.strip()]
  t="".join(l for l in open(sys.argv[2]) if not re.search(r"(?i)\b(authorization|cookie|set-cookie)\s*:", l))
  for v in s: t=t.replace(v,"***")
  print(t,end="")' secrets.txt <ac>.out > <ac>.txt
  ```

## Evidence

Per script, in the run's evidence folder (`<id>/<UTC yyyymmddThhmmssZ>/`), `<ac>` lower-cased. These are the only
files that go on `qa.branch`. Never a variables file, `secrets.txt`, a login response or an unredacted `<ac>.out`.

| File | When |
| --- | --- |
| `<ac>.hurl` | always: the script as written, its variables unexpanded, so it holds no secret |
| `<ac>.txt` | always: Hurl's redacted output. On ✗, its error names the request, the assert, and what the API answered |

The report row's caption: on ✓, the `title`; on ✗, `expected: <the failing assert> · got: <the actual value Hurl
reports>`, in one line, e.g. `expected: HTTP 404 · got: 200`; on `?`, `could not check: <the request> · <why>`.
