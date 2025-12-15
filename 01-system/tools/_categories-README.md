# Tool Categories

Place tool wrappers under `01-system/tools/<category>/<tool-name>/` and register them in
`01-system/configs/tools/registry.yaml`.

Categories:
- `ops/` — operational helpers (filesystem, QA, transforms)
- `llms/` — LLM-powered tools (must reference prompts by id/version)

