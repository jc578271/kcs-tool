---
phase: 260914-vmf-fix-antigravity-agy-does-not-run-tools-i
plan: 01
type: execute
wave: 1
depends_on: []
files_modified:
  - GEMINI.md
  - .claude/CLAUDE.md
autonomous: true
requirements: []
estimate:
  tokens: 25000
  raw_tokens: 25000
  tasks: 2
  confidence: low
must_haves:
  truths:
    - "A new agy session whose cwd is this repo loads repo-root GEMINI.md (Antigravity directory rules) that names excel-mcp, autocad-mcp, and kcs as the first tools for Excel/CAD/KCS work"
    - "GEMINI.md tells the agent that throwaway scripts, if unavoidable, live under this repo scratch/ and run via uv run python — not a home-directory conversation scratch folder as the first Excel/CAD/KCS path"
    - "GEMINI.md uses agy excel-mcp tool names (get_workbook_metadata, read_data_from_excel, write_data_to_excel, create_workbook) with absolute Windows paths, not Claude Code @negokaz names"
    - "KCS .xlsm fill stays on uv run kcs / kcs MCP (Excel COM in kcs_core); excel-mcp must not save a KCS .xlsm; source DWG is never QSAVE"
    - "Live agy CLI MCP file C:/Users/ngleh/.gemini/config/mcp_config.json still has servers kcs, excel-mcp, autocad-mcp; this plan does not add a project plugin that would double-spawn them"
  artifacts:
    - path: GEMINI.md
      provides: "Always-on agy/Antigravity routing rules discovered from repo root"
      contains: "excel-mcp"
    - path: .claude/CLAUDE.md
      provides: "One unmanaged pointer so Claude Code knows agy routing lives in GEMINI.md"
      contains: "GEMINI.md"
  key_links:
    - from: GEMINI.md
      to: C:/Users/ngleh/.gemini/config/mcp_config.json
      via: "GEMINI.md names the same three server ids the live agy CLI config already registers"
      pattern: "excel-mcp"
    - from: GEMINI.md
      to: .claude/CLAUDE.md
      via: "CLAUDE.md points at GEMINI.md without duplicating the routing table"
      pattern: "GEMINI.md"
---

<objective>
Make agy (Antigravity CLI) prefer this repo's MCP servers and `uv run kcs` over writing inspect/export Python under the conversation home scratch directory.

Purpose: Session a2d32d5b listed `templates/moi-noi` then Edit+Bash'd inspect scripts under `~/.gemini/antigravity-cli/brain/<id>/scratch/` and never called excel-mcp / kcs / autocad-mcp. Global MCP is already registered; the repo has no GEMINI.md/AGENTS.md, so the model follows agy's default scratch-Python habit.

Output: repo-root GEMINI.md (the file agy actually walks) plus a one-line CLAUDE.md pointer. No kcs_core changes, no new MCP server, no project plugin (would double-spawn the global servers).
</objective>

<execution_context>
@$HOME/.claude/gsd-core/workflows/execute-plan.md
@$HOME/.claude/gsd-core/templates/summary.md
</execution_context>

<context>
@.planning/PROJECT.md
@.claude/CLAUDE.md
@C:/Users/ngleh/.gemini/config/mcp_config.json
@C:/Users/ngleh/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/rules.md
@C:/Users/ngleh/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/mcp_servers.md
@logs.txt
</context>

<tasks>

<task type="tracer">
  <name>End-to-end agy routing — GEMINI.md at the path agy walks</name>
  <files>GEMINI.md</files>
  <read_first>
    C:/Users/ngleh/.gemini/antigravity-cli/builtin/skills/agy-customizations/docs/rules.md (loads GEMINI.md / AGENTS.md walking cwd to repo root)
    C:/Users/ngleh/.gemini/config/mcp_config.json (live agy CLI servers: kcs, excel-mcp, autocad-mcp, plus unused word/civil3d)
    C:/Users/ngleh/.gemini/antigravity/mcp_config.json (IDE-only; gitnexus; do not treat as the agy CLI file)
    .claude/CLAUDE.md Host vs core table (xlsm = Excel COM; excel-mcp is xlsx read / new xlsx; never nest MCP; never QSAVE source DWG)
    D:/projects/excel-mcp-server/TOOLS.md (agy excel-mcp names: get_workbook_metadata, read_data_from_excel, write_data_to_excel, create_workbook — stdio needs absolute paths when EXCEL_FILES_PATH is unset)
  </read_first>
  <action>
    Create repo-root GEMINI.md only (do not also add AGENTS.md; agy loads either name and one file is enough). Keep it short enough to stay always-on: routing, not a second CLAUDE.md.

    Open with: this workspace is D:\cty566\kcs-tool; keep cwd here.

    First-choice table, in this order:
    1. Inspect or export .xlsx under this repo: MCP server id excel-mcp, tools get_workbook_metadata, read_data_from_excel, write_data_to_excel, create_workbook. Pass absolute Windows paths. Do not copy Claude Code @negokaz excel tool names (different server than haris-musa excel-mcp).
    2. KCS runs, quantities, approvals, dossier: MCP server id kcs (command already in the live config: this repo .venv python -m kcs_mcp) or uv run kcs from this repo. Same kcs_core. Do not reimplement quantities in a side script.
    3. DWG: MCP server id autocad-mcp. Open source drawings read-only; writes only SaveAs copies under out/ or runs/. Never QSAVE the source DWG.
    4. Fill a KCS .xlsm: uv run kcs / kcs MCP dossier path (Excel COM in kcs_core). excel-mcp must not save a KCS .xlsm. openpyxl Workbook.save on a KCS .xlsm is forbidden.

    Missing-tools rule: if excel-mcp, kcs, or autocad-mcp tools are not in the tool list, tell the user to run /mcp and inspect C:\Users\ngleh\.gemini\config\mcp_config.json for those three server ids. Do not silently fall back to ad-hoc Python.

    Elsewhere rule: do not use a home-directory conversation scratch folder as the first Excel/CAD/KCS inspect or export path. If a throwaway script is unavoidable, write it under this repo scratch/ and run it with uv run python, then delete it.

    Do not nest MCP (kcs must not call AutoCAD or Excel MCP). Antigravity orchestrates.

    Name both MCP files so they are not confused: agy CLI loads C:\Users\ngleh\.gemini\config\mcp_config.json; the Antigravity IDE file C:\Users\ngleh\.gemini\antigravity\mcp_config.json is separate and currently gitnexus-only. This task does not merge the IDE file.

    Embed an Expected mcpServers subsection that copies command and args for only kcs, excel-mcp, and autocad-mcp from the live agy CLI config (read it; do not invent paths). Do not list civil3d-mcp or word-mcp as this workspace's default path.

    Do not change kcs_core, do not add .agents/plugins, do not commit logs.txt, do not write files under the conversation home scratch directory.
  </action>
  <verify>
    <automated>uv run python -c "from pathlib import Path; p=Path('GEMINI.md'); t=p.read_text(encoding='utf-8'); assert p.is_file(); assert 'excel-mcp' in t and 'autocad-mcp' in t; assert 'get_workbook_metadata' in t and 'read_data_from_excel' in t and 'write_data_to_excel' in t and 'create_workbook' in t; assert 'excel_describe_sheets' not in t; assert 'uv run kcs' in t; assert 'mcp_config.json' in t; assert 'scratch/' in t; assert '-m' in t and 'kcs_mcp' in t"</automated>
  </verify>
  <done>
    GEMINI.md exists at repo root, names the three agy server ids and the real excel-mcp tool names, points at the agy CLI mcp_config.json, and routes throwaway scripts to repo scratch/ via uv run python.
  </done>
</task>

<task type="auto">
  <name>Point CLAUDE.md at GEMINI.md and confirm live agy MCP ids</name>
  <files>.claude/CLAUDE.md</files>
  <read_first>
    GEMINI.md (just written)
    .claude/CLAUDE.md (insert only after the GSD:workflow-end marker; do not edit inside GSD:*-start/end blocks)
    C:/Users/ngleh/.gemini/config/mcp_config.json
  </read_first>
  <action>
    After the GSD:workflow-end HTML comment in .claude/CLAUDE.md, insert a short unmanaged section titled Antigravity / agy: one paragraph stating that agy loads repo-root GEMINI.md for tool routing (Claude Code still uses this CLAUDE.md), and that the routing table must not be duplicated here. Do not rewrite Host vs core. Do not touch GSD:profile or other GSD-managed regions.

    Read the live agy CLI mcp_config.json. Confirm mcpServers contains kcs, excel-mcp, and autocad-mcp and that GEMINI.md's Expected mcpServers command/args match those three entries. If a required server is missing, add only the missing server using the command/args already written in GEMINI.md. If all three are present, do not edit the live config. Do not add a .agents plugin (double-spawn). Do not add mcp permission grants. Do not copy servers into C:\Users\ngleh\.gemini\antigravity\mcp_config.json in this task (agy CLI is the reported surface).
  </action>
  <verify>
    <automated>uv run python -c "import json; from pathlib import Path; g=Path('GEMINI.md').read_text(encoding='utf-8'); c=Path('.claude/CLAUDE.md').read_text(encoding='utf-8'); cfg=json.loads(Path.home().joinpath('.gemini/config/mcp_config.json').read_text(encoding='utf-8'))['mcpServers']; names=('kcs','excel-mcp','autocad-mcp'); assert 'GEMINI.md' in c; assert 'Antigravity / agy' in c.split('GSD:workflow-end',1)[-1]; missing=[n for n in names if n not in cfg or n not in g]; assert not missing, missing; assert Path(cfg['kcs']['command']).name.lower() in ('python.exe','python'); assert '-m' in cfg['kcs']['args'] and 'kcs_mcp' in cfg['kcs']['args']; assert 'excel_mcp' in ' '.join(cfg['excel-mcp']['args'])"</automated>
  </verify>
  <done>
    CLAUDE.md has an unmanaged Antigravity / agy pointer after GSD:workflow-end. Live agy CLI config still (or now) has kcs, excel-mcp, autocad-mcp; GEMINI.md names the same ids. No project plugin added.
  </done>
</task>

</tasks>

<threat_model>
## Trust Boundaries

| Boundary | Description |
|----------|-------------|
| agy agent → MCP servers (excel-mcp, autocad-mcp, kcs) | Untrusted natural-language intent becomes tool calls that read/write local Office/CAD/run files |
| agy agent → source DWG / KCS .xlsm | Source artifacts must stay read-only; outputs are new copies |
| GEMINI.md (always-on rules) → agent tool choice | Instruction text steers whether the agent hits project MCP or an out-of-repo script |

## STRIDE Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation Plan |
|-----------|----------|-----------|----------|-------------|-----------------|
| T-agy-01 | Tampering | source DWG / KCS .xlsm via excel-mcp or AutoCAD save | high | mitigate | GEMINI.md forbids QSAVE of source DWG and excel-mcp/openpyxl save of KCS .xlsm; xlsm fill stays on kcs Excel COM copies |
| T-agy-02 | Tampering | ad-hoc Python in a home conversation scratch folder | medium | mitigate | GEMINI.md first-choice is named MCP / uv run kcs; throwaway scripts only under repo scratch/ via uv run python |
| T-agy-03 | Elevation | blanket mcp(*) permission grants or a project plugin double-spawning CAD/Excel | medium | mitigate | Do not edit permission grants; do not add .agents/plugins mcp_config.json |
| T-agy-04 | Information Disclosure | GEMINI.md listing local absolute MCP command paths | low | accept | Paths are already on this machine in mcp_config.json and CLAUDE.md; no secrets |
| T-agy-SC | Tampering | npm/pip/cargo installs | low | accept | This plan installs no packages |
</threat_model>

<verification>
- GEMINI.md at repo root contains excel-mcp, autocad-mcp, kcs, get_workbook_metadata, read_data_from_excel, uv run kcs, mcp_config.json, scratch/
- GEMINI.md does not contain excel_describe_sheets
- .claude/CLAUDE.md mentions GEMINI.md after GSD:workflow-end
- C:/Users/ngleh/.gemini/config/mcp_config.json has kcs, excel-mcp, autocad-mcp
- No .agents/plugins directory created; kcs_core untouched
</verification>

<success_criteria>
- agy walking cwd→repo root finds GEMINI.md
- First-choice for templates xlsx inspect/export is excel-mcp with absolute paths
- First-choice for KCS compute is kcs MCP or uv run kcs
- Home conversation scratch is not the documented first path
- Live agy CLI MCP registration still includes the three servers without a second plugin copy
</success_criteria>

<output>
Create `.planning/quick/260914-vmf-fix-antigravity-agy-does-not-run-tools-i/260914-vmf-SUMMARY.md` when done
</output>
