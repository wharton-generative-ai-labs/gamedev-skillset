# prompt-linter.ps1 — rejects image-gen/native-exe prompt bodies that will break PowerShell arg escaping.
#
# Usage:
#   pwsh ~/.claude/tools/prompt-linter.ps1 "Your prompt text here"
#   exit 0 = OK, exit 1 = rejected (with reason on stderr)
#
# Background: PowerShell's native-exe arg handling escapes inconsistently for strings with internal
# double-quotes. Brick breaker session lost ~3-5 min total over multiple gens before this got
# diagnosed. The fix is structural: never let a prompt body with internal double-quotes hit the
# native exe in the first place.
#
# Pre-flight reminder: in make-game, Loop 4 Step 4 procedure requires this lint pass before any
# image_gen_tool call. Skipping the lint = anti-pattern (will eventually re-bite).

param(
    [Parameter(Mandatory = $false, Position = 0)]
    [string]$Prompt
)

# If no -Prompt was supplied (or shell-stripping ate the quotes), accept stdin.
# Robust invocation: `Get-Content prompt.txt | ./prompt-linter.ps1` or a here-string piped in.
if ([string]::IsNullOrEmpty($Prompt) -and -not [Console]::IsInputRedirected -eq $false) {
    $Prompt = [Console]::In.ReadToEnd()
}
if ([string]::IsNullOrEmpty($Prompt)) {
    Write-Error "No prompt provided. Pass via -Prompt 'text' or pipe to stdin."
    exit 2
}

$problems = @()

# 1. Internal double-quotes — the canonical failure mode.
if ($Prompt -match '"[^"]*"') {
    $problems += "Internal double-quoted substring detected (matches /`"[^`"]*`"/). PowerShell native-exe arg escaping will mangle it. Switch to single quotes, or backtick-escape (\`")."
}

# 2. Unescaped backticks at end of token (rare but breaks the tokenizer).
if ($Prompt -match '`\s') {
    $problems += "Trailing backtick before whitespace detected. PowerShell will interpret as line continuation."
}

# 3. Single-quote inside a single-quoted invocation will need a literal '' pair. Warn, don't fail.
if ($Prompt.Contains("'")) {
    Write-Warning "Single-quote in prompt body. If you're wrapping the prompt in single quotes for invocation, escape each ' as ''."
}

# 4. Length sanity check — image-gen prompts longer than 4000 chars degrade adherence per prior sessions.
if ($Prompt.Length -gt 4000) {
    $problems += "Prompt length $($Prompt.Length) > 4000 chars. Generation adherence degrades past this. Trim or split."
}

if ($problems.Count -gt 0) {
    Write-Error "Prompt linter REJECTED:`n  - $($problems -join "`n  - ")"
    exit 1
}

Write-Output "Prompt linter PASS (length=$($Prompt.Length))"
exit 0
