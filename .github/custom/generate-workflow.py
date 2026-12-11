"""Regenerates .github/workflows/systemtechnics-build.yml from the upstream flutter-build.yml.

Run from the repository root after merging a new RustDesk release:
    python3 .github/custom/generate-workflow.py
Fails loudly (assert / exit) if the upstream workflow structure changed.
"""
import re
import sys

SRC = ".github/workflows/flutter-build.yml"
DST = ".github/workflows/systemtechnics-build.yml"

lines = open(SRC, encoding="utf-8").read().split("\n")

jobs_idx = lines.index("jobs:")
head = lines[:jobs_idx]
env_start = head.index("env:")
env_block = head[env_start:]

# top-level job boundaries: "  name:" at exactly two spaces
starts = []
for i in range(jobs_idx + 1, len(lines)):
    m = re.match(r"^  ([A-Za-z][\w-]*):\s*$", lines[i])
    if m:
        starts.append((i, m.group(1)))
jobs = {}
for n, (i, name) in enumerate(starts):
    end = starts[n + 1][0] if n + 1 < len(starts) else len(lines)
    jobs[name] = lines[i:end]


def drop_matrix_entries(block, markers):
    """Remove '          - {' ... '          }' entries containing any marker."""
    out = []
    i = 0
    while i < len(block):
        if block[i].startswith("          - {"):
            j = i
            while not block[j].startswith("            }") and not block[j].strip() == "}," and not (
                block[j].startswith("          }") and j > i
            ):
                j += 1
                if j >= len(block):
                    sys.exit("unterminated matrix entry")
            entry = block[i : j + 1]
            if any(m in "\n".join(entry) for m in markers):
                i = j + 1
                continue
            out.extend(entry)
            i = j + 1
            continue
        out.append(block[i])
        i += 1
    return out


def drop_step(block, name):
    out = []
    i = 0
    found = 0
    while i < len(block):
        if block[i] == f"      - name: {name}":
            found += 1
            i += 1
            while i < len(block) and not block[i].startswith("      - "):
                i += 1
            continue
        out.append(block[i])
        i += 1
    if found != 1:
        sys.exit(f"step not found exactly once: {name} ({found})")
    return out


keep = [
    "validate-update-metadata-keys",
    "generate-bridge",
    "build-RustDeskTempTopMostWindow",
    "build-for-windows-flutter",
    "build-for-macOS",
    "build-rustdesk-linux",
]
for k in keep:
    if k not in jobs:
        sys.exit(f"missing job {k}")

tmw = drop_matrix_entries(jobs["build-RustDeskTempTopMostWindow"], ["ARM64", "windows-11-arm"])
win = drop_matrix_entries(jobs["build-for-windows-flutter"], ["aarch64-pc-windows-msvc"])

win_text = "\n".join(win)
tmw_text = "\n".join(tmw)
assert "aarch64-pc-windows-msvc" not in win_text.split("    steps:")[0]
assert "windows-11-arm" not in tmw_text

marker = "          persist-credentials: false\n          submodules: recursive\n"
assert win_text.count(marker) == 1
win_text = win_text.replace(
    marker,
    marker
    + "\n      - name: Apply SystemTechnics customization\n"
    + "        shell: bash\n"
    + "        run: bash .github/custom/apply-customization.sh\n",
)

win = win_text.split("\n")
for s in [
    "Add MSBuild to PATH",
    "Build msi",
    "Build pre-built MSI template",
    "Upload unsigned msi template",
]:
    win = drop_step(win, s)
win_text = "\n".join(win)

# The current Windows runner image has no `unzip`, which subosito/flutter-action's setup.sh needs.
unzip_anchor = "      - name: Install flutter\n        id: flutter\n"
assert win_text.count(unzip_anchor) == 1
unzip_step = (
    "      - name: Install unzip for the Flutter setup action\n"
    "        shell: pwsh\n"
    "        run: |\n"
    "          choco install unzip -y --no-progress\n"
    "          if ($LASTEXITCODE -ne 0) { exit 1 }\n"
    "          & 'C:\\Program Files\\Git\\bin\\bash.exe' --noprofile --norc -c 'command -v unzip && unzip -v | head -n 1'\n"
    "          if ($LASTEXITCODE -ne 0) { throw 'unzip is still not found by Git Bash' }\n"
    "\n"
)
win_text = win_text.replace(unzip_anchor, unzip_step + unzip_anchor)

old_pub = "            ./SignOutput/rustdesk-*.msi\n            ./SignOutput/rustdesk-*.exe"
assert win_text.count(old_pub) == 1
win_text = win_text.replace(old_pub, "            ./SignOutput/SystemTechnics-IT-Remote-*.exe")

ren = (
    "      - name: Rename self-extracted executable\n"
    "        if: env.UPLOAD_ARTIFACT == 'true'\n"
    "        shell: bash\n"
    "        run: |\n"
    "          mv ./SignOutput/rustdesk-${{ env.VERSION }}-${{ matrix.job.arch }}.exe ./SignOutput/SystemTechnics-IT-Remote-${{ env.VERSION }}-${{ matrix.job.arch }}.exe\n"
    "\n"
)
anchor = "      - name: Publish Release\n"
assert win_text.count(anchor) == 1
win_text = win_text.replace(anchor, ren + anchor)

CUSTOM_STEP = (
    "\n      - name: Apply SystemTechnics customization\n"
    "        shell: bash\n"
    "        run: bash .github/custom/apply-customization.sh\n"
)
# Intel is left out: Homebrew has no Intel bottles anymore, so `brew install llvm` compiles for hours.
mac_text = "\n".join(drop_matrix_entries(jobs["build-for-macOS"], ["x86_64-apple-darwin"]))
assert "x86_64-apple-darwin" not in mac_text.split("    steps:")[0]
assert mac_text.count(marker) == 1
mac_text = mac_text.replace(marker, marker + CUSTOM_STEP)

old_mac_pub = "            rustdesk*-${{ matrix.job.arch }}.dmg"
assert mac_text.count(old_mac_pub) == 1
mac_text = mac_text.replace(old_mac_pub, "            SystemTechnics-IT-Remote-*-${{ matrix.job.arch }}.dmg")

mac_ren = (
    "      - name: Rename dmg\n"
    "        if: env.UPLOAD_ARTIFACT == 'true'\n"
    "        shell: bash\n"
    "        run: |\n"
    "          mv rustdesk-${{ env.VERSION }}-${{ matrix.job.arch }}.dmg SystemTechnics-IT-Remote-${{ env.VERSION }}-${{ matrix.job.arch }}.dmg\n"
    "\n"
)
mac_anchor = "      - name: Upload signed macOS DMG\n"
assert mac_text.count(mac_anchor) == 1
mac_text = mac_text.replace(mac_anchor, mac_ren + mac_anchor)


lin_text = "\n".join(jobs["build-rustdesk-linux"])
assert lin_text.count(marker) == 1
lin_text = lin_text.replace(marker, marker + CUSTOM_STEP)

lin = lin_text.split("\n")
for s in [
    "Patch archlinux PKGBUILD",
    "Build archlinux package",
    "Check the archlinux package carries libdrmtap",
    "Publish archlinux package",
]:
    lin = drop_step(lin, s)
lin_text = "\n".join(lin)

old_lin_pub = "            rustdesk-*.deb\n            rustdesk-*.rpm"
assert lin_text.count(old_lin_pub) == 1
lin_text = lin_text.replace(old_lin_pub, "            SystemTechnics-IT-Remote-*.deb")

lin_copy = (
    "      - name: Copy deb packages to SystemTechnics names\n"
    "        if: env.UPLOAD_ARTIFACT == 'true'\n"
    "        shell: bash\n"
    "        run: |\n"
    "          shopt -s nullglob\n"
    "          for f in rustdesk-*.deb; do cp \"$f\" \"SystemTechnics-IT-Remote-${f#rustdesk-}\"; done\n"
    "          ls -l SystemTechnics-IT-Remote-*.deb\n"
    "\n"
)
lin_anchor = "      - name: Publish debian/rpm package\n"
assert lin_text.count(lin_anchor) == 1
lin_text = lin_text.replace(lin_anchor, lin_copy + lin_anchor)


def gate(text, job, flag):
    head = f"  {job}:\n"
    assert text.count(head) == 1, job
    return text.replace(head, head + f"    if: ${{{{ inputs.{flag} }}}}\n")


tmw_text = gate(tmw_text, "build-RustDeskTempTopMostWindow", "build-windows")
win_text = gate(win_text, "build-for-windows-flutter", "build-windows")
mac_text = gate(mac_text, "build-for-macOS", "build-macos")
mac_text = mac_text.replace("    if: ${{ inputs.build-macos }}\n", "    if: ${{ inputs.build-macos }}\n    timeout-minutes: 180\n", 1)
assert "timeout-minutes: 180" in mac_text
lin_text = gate(lin_text, "build-rustdesk-linux", "build-linux")

header = """name: SystemTechnics Build

# Builds the Windows, macOS and Linux clients with the SystemTechnics server and public key preset.
# Derived from flutter-build.yml; the preset is applied by .github/custom/apply-customization.sh.
# Result: a prerelease named after upload-tag with SystemTechnics-IT-Remote-<version>-<arch>.exe / .dmg / .deb.

on:
  workflow_dispatch:
    inputs:
      upload-artifact:
        type: boolean
        default: true
      upload-tag:
        type: string
        default: "systemtechnics"
      build-windows:
        type: boolean
        default: true
      build-macos:
        type: boolean
        default: true
      build-linux:
        type: boolean
        default: true
      publish-update-metadata:
        type: boolean
        default: false

permissions:
  contents: write

"""

parts = [
    "\n".join(jobs["validate-update-metadata-keys"]).rstrip("\n"),
    "\n".join(jobs["generate-bridge"]).rstrip("\n"),
    tmw_text.rstrip("\n"),
    win_text.rstrip("\n"),
    mac_text.rstrip("\n"),
    lin_text.rstrip("\n"),
]
out = header + "\n".join(env_block).rstrip("\n") + "\n\njobs:\n" + "\n\n".join(parts) + "\n"
open(DST, "w", encoding="utf-8").write(out)
print(len(out.split("\n")), "lines written")
