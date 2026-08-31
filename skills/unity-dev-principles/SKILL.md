---
name: unity-dev-principles
description: Core principles and best practices for Unity development. Auto-loads for Unity projects. Covers coding rules, Unity Bridge CLI usage, common pitfalls, and project structure conventions.
globs:
  - "**/*.unity"
  - "**/Assets/**"
  - "**/ProjectSettings/**"
---

# Unity Development Principles

High-level principles, coding rules, and best practices for Unity development.

---

## When to use

- Auto-loads for Unity projects (see globs above); consult before writing or editing C# scripts, driving the Unity CLI, or structuring a new Unity project.
- Reference for coding rules, common Unity pitfalls, and project structure conventions the make-game pipeline assumes.
## Core Principles

### 1. Verify Before Acting
Always check current state before making changes:
- Use `unity-bridge screenshot --view scene` to see what exists
- Use `unity-bridge query logs --count 30` to check for errors
- Use `unity-bridge query hierarchy` to understand scene structure

### 2. Prefer Existing Over New
- Check the asset registry BEFORE searching for any asset
- Grep codebase for existing utilities before writing new ones
- Edit existing scripts rather than creating new files when possible

### 3. Test Incrementally
After each significant change:
- `unity-bridge exec "EditorApplication.isPlaying = true;"` to enter play mode
- `unity-bridge screenshot --view game` to verify visuals (includes UI in play mode)
- `unity-bridge query logs --count 20` to check for runtime errors
- `unity-bridge exec "EditorApplication.isPlaying = false;"` to exit play mode

### 4. Use the Right Tool
`unity-bridge exec` for scene manipulation and editor scripting, C# scripts (via `write-file`) for runtime behavior. Everything is programmable via exec — all 16 Unity Editor domains work.

### 5. Parallelize with Background Agents
When a task has multiple independent subtasks, use background agents:

**Good candidates for background agents:**
- Searching for assets
- Exploring codebase for patterns
- Writing independent scripts
- Generating textures or images

**NOT suitable for background agents:**
- Tasks requiring user input or confirmation
- Tasks that depend on results from other tasks
- Scene manipulation that needs sequential ordering

---

## Unity Bridge CLI Reference

You interact with Unity via the `unity-bridge` CLI (invoked through Bash).

### Core Commands
```bash
unity-bridge status                        # Check Unity is running
unity-bridge info                          # Project config (render pipeline, packages, etc.)
unity-bridge exec "<C# code>"              # Execute C# in editor (most powerful tool)
unity-bridge exec --timeout 30000 "<code>" # With custom timeout
unity-bridge query hierarchy               # Scene tree
unity-bridge query hierarchy --depth 2     # Limited depth
unity-bridge query components --name "X"   # Components on GameObject
unity-bridge query logs --count 20         # Console logs
unity-bridge query canvas                  # UI Canvas structure
unity-bridge query assets --search "name"  # Find assets
unity-bridge screenshot --view game        # Game view screenshot (includes UI in play mode)
unity-bridge screenshot --view scene       # Scene view screenshot
unity-bridge write-file <path> --file <f>  # Write file + AssetDatabase.Refresh
unity-bridge read-file <path>              # Read project file
```

### Common exec Patterns
```bash
unity-bridge exec "EditorApplication.isPlaying = true; return \"playing\";"    # Enter play mode
unity-bridge exec "EditorApplication.isPlaying = false; return \"stopped\";"   # Exit play mode
unity-bridge exec "EditorSceneManager.SaveOpenScenes(); return \"saved\";"     # Save scene
unity-bridge exec "EditorSceneManager.OpenScene(\"Assets/Scenes/X.unity\"); return \"opened\";"
```

### CRITICAL: Always Check Compilation First
Before debugging ANY behavioral issue, check for compile errors:
```bash
unity-bridge query logs --count 30
```
Look for CS#### errors. If present, fix those FIRST — Unity runs on stale code when compilation fails.
After writing any .cs file via write-file, wait ~8 seconds for recompilation, then check logs.

---

## Code Rules

### 1. No Null Checks for Required Fields
**NEVER** write defensive null checks for inspector fields that are required:

```csharp
// BAD - Hides configuration errors
if (playerController != null)
    playerController.Initialize();

// GOOD - Unity throws clear error if not assigned
playerController.Initialize();
```

**Exception**: Only null-check for truly optional functionality that gracefully degrades.

### 2. Boolean Toggles for Optional Features
For optional inspector features, use explicit boolean toggles instead of null checks:

```csharp
// BAD - Unclear if null is intentional or a bug
[SerializeField] private AudioSource hitSound;
void OnHit() { if (hitSound != null) hitSound.Play(); }

// GOOD - Intent is explicit
[Header("Optional")]
[SerializeField] private bool enableHitSound;
[SerializeField] private AudioSource hitSound;
void OnHit() { if (enableHitSound) hitSound.Play(); }
```

### 3. Clean Up Temporary Editor Scripts
After using `unity-bridge exec` or `write-file` with editor code:
- **Delete** the script if it was single-use
- **Keep** only if it's a genuinely reusable utility

### 4. Log Access
When debugging:
1. **Primary**: Use `unity-bridge query logs --count 30` to read console output
2. **Always check compilation errors first** before investigating behavioral issues

---

## Chrome MCP Best Practices

When using Chrome MCP tools for any purpose:

1. **ALWAYS use `ref` IDs for clicking elements** — never coordinate-based clicks
   - Use `find` tool to discover elements by semantic query
   - Or use `read_page` to get the full accessibility tree with ref IDs
   - Then click via `computer(action=left_click, ref=<ref_id>)`
2. **Use `scroll_to` with `ref`** instead of scroll-by-amount when targeting specific elements
3. **Wait after actions**: Use `computer(action=wait, duration=8)` after download button clicks
4. **Background agents CANNOT use Chrome MCP tools** — only the main thread has Chrome access

---

## PowerShell Tips (Windows)

- **Download files**: `powershell -Command "Invoke-WebRequest -Uri '<URL>' -OutFile '<path>' -UseBasicParsing"`
- **Extract ZIP**: `powershell -Command "Expand-Archive -Path '<zip>' -DestinationPath '<folder>' -Force"`
- **List files**: `powershell -Command "Get-ChildItem -Path '<path>' -Filter '<pattern>' -Recurse"`
- **CRITICAL**: Never use `$_` in bash-to-PowerShell one-liners — the bash shell mangles it. For complex PowerShell logic, write a temporary `.ps1` script file, execute with `powershell -File script.ps1`, then delete it.

---

## Common Pitfalls

### Cinemachine
- **Problem**: Camera not following player
- **Check**: Which virtual camera is actually active? Use `unity-bridge query hierarchy` to see
- **Fix**: Set Priority via exec: `cam.GetComponent<CinemachineCamera>().Priority = 10;`

### Animation
Animation is fully programmable via exec: AnimationClip, AnimationCurve, AnimationUtility.SetEditorCurve, Keyframe.
Create clips, add curves, set keyframes — all via exec.

### Asset Downloads
- **Problem**: Downloads fail silently or context is lost between sessions
- **Check**: Always check `~/Downloads/` folder first — files may already be there
- **Gotcha**: itch.io Chrome automation can appear to fail but the file actually downloads
- **Gotcha**: OpenGameArt file URLs are unpredictable — never guess, always WebFetch the page first

### Audio
- Downloads often require authentication (Freesound) or manual steps
- Create placeholder references and let user import

---

## Project Structure Convention

```
Assets/
  _Project/           # All custom project assets
    Scripts/
      Core/           # GameManager, InputManager, etc.
      Player/         # Player-specific scripts
      AI/             # Enemy AI
      UI/             # UI controllers
      Camera/         # Camera scripts
    Prefabs/
    Materials/
    Audio/
      Music/
      SFX/
    Models/
    Textures/
    UI/
      Sprites/
  ThirdParty/         # Third-party assets (organized by source/name)
    <AssetPackName>/
    Supplementary/
      <SmallAsset>/
    <GitHubRepoName>/
```
