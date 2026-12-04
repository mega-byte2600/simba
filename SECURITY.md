# Security and Data Handling

## Hard rules

1. **Never expose secrets.** No API keys, tokens, passwords, private keys, or
   connection strings in source, logs, prompts, fixtures, screenshots, commits,
   or chat. Credentials come from the runtime environment only.
2. **Never read credential stores.** `~/.hermes/auth.json`, keychains, browser
   profiles, `.env` files, and password managers are off-limits to project code.
   If a model call needs a key, it reads `OPENAI_API_KEY` (or equivalent) from
   the environment; if absent, the run fails honestly.
3. **Never expose PII, PHI, or employee information.** Benchmark items use
   synthetic employer profiles and no real people. Any customer data used in
   testing must be de-identified before it touches this repo.
4. **No customer data in prompts to third parties** unless the endpoint is
   zero-retention and the tenant has agreed. Redact before logging.
5. **Audit before commit.** `make audit` scans the worktree for credential
   patterns and flags anything that looks like a key.

## What is in this repo

- `bench/` — synthetic employer profiles (headcount, state, industry) and legal
  questions. No names, no employee records, no customer documents.
- `research/` — public web pages and extracted text. Raw HTML is excluded from
  version control because third-party pages can embed their own keys.

## Incident response

If a secret is ever committed:

1. Revoke and rotate it first — assume it is public the moment it is pushed.
2. Remove it from the worktree and from history (`git filter-repo` or BFG).
3. Force-push and tell anyone with a clone.
4. Write down what happened and which control failed.

Rotation before cleanup is not optional; history rewriting does not un-leak a
key that was already fetched.
