---
name: binary-native-sphere
description: Convert explicitly supplied files or UTF-8 content into a reversible binary envelope and verify exact recovery.
---
# Binary Native Sphere
Use scripts/binary_native.py with Python 3.10+ in an authorized file sandbox. Encode supplied content using `python scripts/binary_native.py encode SOURCE DESTINATION`; reverse with `decode`. Never execute encoded content or overwrite originals. Verify length and SHA-256 on recovery. Report actual execution status. The sphere is a conceptual forward/reverse model, not a new CPU instruction format or encryption. No network or background monitoring. Run tests with `python -B -m unittest discover -s tests -v` from this skill directory. Hashes detect accidental changes but do not authenticate origin.
